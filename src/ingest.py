"""Build the version store and the transparency log from the raw cache (plan §4.2, Gate G1).

    python -I src/ingest.py                    # rebuild data/cache/asol.sqlite; print counts and the checkpoint
    python -I src/ingest.py update [time]      # append to the log: new PDFs, then re-readings (plan §4.7)
    python -I src/ingest.py published          # record that the cosigned checkpoint went public: no rebuild after
    python -I src/ingest.py lookup <memo no.>  # the official notice, its fields and its source
    python -I src/ingest.py replay             # build twice, compare roots, then re-run the journal (V8)
    python -I src/ingest.py publish <witness url> ...   # collect cosignatures for the latest checkpoint
    python -I src/ingest.py pins               # write the verifier's pinned keys
    python -I src/ingest.py tiles              # write the log as static C2SP tlog-tiles (data/cache/tiles)

Replayable (V8): notices are taken in (fetched_at, raw_sha256) order, record time is the fetch time from the
manifest, and OCR output comes from the fingerprinted cache, so two runs over one cache give one root.

Once a checkpoint is published the log is never rebuilt and witness state never reset (plan §4.7): `update` only
appends. A notice read under an older OCR fingerprint, noise filter or canon.py gets a new version, a re-reading:
status, validity and relations carry over.
"""
import collections
import json
import os
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # runs under -I

import pymupdf  # noqa: E402

from src.collect.survey import OFFICES  # noqa: E402
from src.compiler import memo  # noqa: E402
from src.compiler.ir import compile_notice, tokenize  # noqa: E402
from src.engine.invariants import accept  # noqa: E402
from src.ledger import leaf, merkle, note, qr  # noqa: E402
from src.ledger.dedupe import same_notice  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.normalize import canon, ocr  # noqa: E402

CACHE = ROOT / "data" / "cache"
DB = CACHE / "asol.sqlite"
CHECKPOINT = CACHE / "checkpoint.txt"  # the latest signed checkpoint, served by the API
COSIGNED = CACHE / "checkpoint.cosigned.txt"  # the same, with witness cosignatures (src/ingest.py publish)
PUBLISHED = CACHE / "published.txt"  # the checkpoint that went public; from then on the log only grows
JOURNAL = CACHE / "updates.jsonl"  # one line per update: what to re-run, and the root it must give (V8)
PINS = ROOT / "src" / "verifier-pwa" / "src" / "pins.json"
RETIRED = ROOT / "src" / "ledger" / "retired_log_vkeys.txt"  # public keys of rotated-out log keys, one per line
TILES = CACHE / "tiles"  # served by the API at /log/
ISSUERS_FILE = ROOT / "src" / "ledger" / "issuers.json"
# shortcut: two local development witnesses; the plan's witnesses are run by other organisations (§4.7).
WITNESSES = ("witness.local/w1", "witness.local/w2")
QUORUM = 2
KEY = ROOT / "keys" / "log.skey"
ORIGIN = "asol.example/log/v1"  # shortcut: placeholder origin; set the real one when the log has a domain
# Plan §5.4: notices about private individuals are never logged. The Gazette files them under its own heading,
# and its index names their issuer "Non Government Organization".
PRIVATE_HEADING = "বেসরকারি ব্যক্তি"
PRIVATE_ISSUER = "Non Government Organization"
HEAD_CHARS = 1500


def _http(url):
    return url.replace("https://", "http://")


def manifest(cache=CACHE):
    """PDF attachments in replay order. A half-written last line (a crawl still running) is skipped."""
    recs = []
    for line in (cache / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("kind") == "attachment" and r.get("file") and (cache / "raw" / r["file"]).exists():
            recs.append(r)
    return sorted(recs, key=lambda r: (r["fetched_at"], r["file"], r["url"]))


def gazette_index():
    path = ROOT / "data" / "fixtures" / "gazette_index.jsonl"
    return {_http(r["pdf"]): r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def _name_key(name):
    """'Ministry of Housing & Public Works' and 'Ministry of Housing and Public Works' are one office."""
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", "", name.lower().replace("&", " and "))).strip()


BY_NAME = {_name_key(cfg["name"]): code for code, cfg in OFFICES.items()}


def issuer_by_name(name):
    return BY_NAME.get(_name_key(name)) or re.sub(r"[^a-z0-9]+", "-", _name_key(name)).strip("-") or "unknown"


def ministry_codes(index=None, least=3, share=0.9):
    """First memo segment -> issuer, learnt from the Gazette index: a code counts only where at least `least`
    listings carry it and `share` of them name one ministry. Codes belong to divisions, so some ministries have
    two; a mixed code (08: Finance and NBR) is left out."""
    by = collections.defaultdict(collections.Counter)
    for row in (index or gazette_index()).values():
        found = memo.find_memos(unicodedata.normalize("NFC", row["title"]))
        if found and found[0].scheme != "slashed":
            by[found[0].key.split(".")[0]][row["ministry"]] += 1
    return {code: issuer_by_name(c.most_common(1)[0][0]) for code, c in by.items()
            if sum(c.values()) >= least and c.most_common(1)[0][1] >= share * sum(c.values())}


def issuer_of(rec, row, memo_no=None, codes=None):
    """Who issued it. A Gazette notice: the ministry its listing names. A notice from an office's own channel: the
    office its memo number belongs to, when that code is unambiguous (MoHPW's site reposts MoPA circulars);
    otherwise the channel."""
    if rec["office"] == "gazette":
        return issuer_by_name((row or {}).get("ministry", ""))
    code = memo_no.split(".")[0] if memo_no and re.fullmatch(r"\d+(\.\d+)+(/\d+)?", memo_no) else None
    return (codes or {}).get(code, rec["office"])


def word_conf(text, pages):
    """OCR confidence per display-text token, or None when the two cannot be paired one to one."""
    words = [w for page in pages for w in page]
    return [w["conf"] for w in words] if len(words) == len(tokenize(text)) else None


def signer():
    if not KEY.exists():
        seed = os.urandom(32)
        s = note.Signer(ORIGIN, seed)
        KEY.parent.mkdir(exist_ok=True)
        import base64
        KEY.write_text(f"PRIVATE+KEY+{ORIGIN}+{s.hash.hex()}+{base64.b64encode(note.ED25519 + seed).decode()}\n")
    return note.Signer.from_skey(KEY.read_text().strip())


def gates(ir, text, pages, data, row):
    """Every reason not to log this reading (engine invariants and OCR cross-checks); [] means log it."""
    listing = memo.find_memos(unicodedata.normalize("NFC", row["title"])) if row else []
    layer = {m.key for m in memo.find_memos(unicodedata.normalize(
        "NFC", "".join(p.get_text() for p in pymupdf.open(stream=data, filetype="pdf"))))} if data else set()
    return accept(ir, text, conf=word_conf(text, pages), listing_memo=listing[0].key if listing else None,
                  text_layer_memos=layer or None)


def build(db=":memory:", cache=CACHE, workers=8, store=None, at=None):
    """From scratch, or (store given) appending what the store has not handled yet. With a store, files held for
    review are tried again under today's rules: one that now passes is logged with record time `at`, the time it
    was accepted, and leaves the review queue; one that still fails stays held."""
    fp = ocr.fingerprint()
    recs = [r for r in manifest(cache) if at is None or r["fetched_at"] <= at]  # an update knows what was fetched by then
    index = gazette_index()
    codes = ministry_codes(index)
    pdfs = sorted({r["file"] for r in recs if (cache / "raw" / r["file"]).read_bytes()[:5] == b"%PDF-"})
    with ThreadPoolExecutor(workers) as pool:  # fill the OCR cache in parallel; order does not matter here
        list(pool.map(lambda sha: ocr.ocr_pdf((cache / "raw" / sha).read_bytes(), fp), pdfs))

    counts, reasons, captured = collections.Counter(), collections.Counter(), collections.defaultdict(list)
    held = {r["raw_sha256"] for r in store.reviews()} if store else set()
    handled, by_url = (store.raws() - held, store.urls()) if store else (set(), {})
    store, seen_raw = store or Store(db), set()
    for rec in recs:
        data = (cache / "raw" / rec["file"]).read_bytes()
        if data[:5] != b"%PDF-":
            counts["skipped: not a PDF"] += 1
            continue
        if rec["file"] in handled:
            counts["skipped: handled by an earlier run"] += 1
            continue
        if rec["file"] in seen_raw:
            counts["skipped: same file at another URL"] += 1
            continue
        seen_raw.add(rec["file"])
        retry = rec["file"] in held
        known_at = at if retry else rec["fetched_at"]
        row = index.get(_http(rec["url"]))
        res = ocr.ocr_pdf(data, fp)
        pages = res["pages"]
        text = canon.display(ocr.text(pages))
        if PRIVATE_HEADING in text[:HEAD_CHARS] or (row or {}).get("ministry") == PRIVATE_ISSUER:
            counts["skipped: private-person notice (§5.4)"] += 1  # nothing about it is stored
            continue
        text_sha = canon.sha256(text)
        ir = compile_notice(text, {"url": rec["url"], "raw_sha256": rec["file"], "fetched_at": rec["fetched_at"],
                                   "encoding": "ocr", "ocr_fingerprint": fp, "text_sha256": text_sha})
        why = gates(ir, text, pages, data, row)
        f = ir["fields"]
        memo_no, issued = f.get("memo_no", {}).get("value"), f.get("issued_on", {}).get("value")
        issuer = issuer_of(rec, row, memo_no, codes)
        if issued:
            captured[rec["office"]].append(issued)  # coverage is where we looked: the channel
        if why:
            if retry:
                counts["held before, still held"] += 1
            else:
                store.review(rec["file"], rec["url"], issuer, memo_no, issued, why, text, rec["fetched_at"])
                counts["sent to review"] += 1
                reasons.update(why)
            continue
        replaces = None
        if rec["url"] not in by_url:  # a reprint is another source of a logged version, not a leaf
            twins = store.current("issuer_code = ? AND memo_no = ? AND issued_on = ?", (issuer, memo_no, issued))
            calls = [(same_notice(canon.match(r["text_canon"]), canon.match(text)), r) for r in twins]  # logged, new
            same = [r for v, r in calls if v == "same"]
            corrects = [r for v, r in calls if v == "replaces"]
            if len(corrects) == 1 and not same:  # "একই তারিখ ও স্মারকে প্রতিস্থাপিত": a new version of that notice
                replaces = corrects[0]["notice_id"]
                counts["correction: new version of a logged notice"] += 1
            elif len(same) == 1 and not corrects:
                store.add_source(same[0], rec["url"], rec["file"], rec["fetched_at"], row["date"] if row else None)
                by_url[rec["url"]] = same[0]["notice_id"]
                counts["reprint: recorded as another source"] += 1
                if retry:
                    store.resolve_review(rec["file"])
                continue
            elif same or corrects or any(v == "review" for v, _ in calls):
                if retry:
                    counts["held before, still held"] += 1
                else:
                    store.review(rec["file"], rec["url"], issuer, memo_no, issued, ["POSSIBLE_REPRINT"], text,
                                 rec["fetched_at"])
                    counts["sent to review"] += 1
                    reasons["POSSIBLE_REPRINT"] += 1
                continue
        nid = by_url.get(rec["url"]) or replaces or leaf.notice_id(issuer, memo_no, date.fromisoformat(issued), text_sha)
        if any(r["text_sha256"] == text_sha for r in store.current("notice_id = ?", (nid,))):
            counts["skipped: same text already logged"] += 1
            continue
        by_url[rec["url"]] = nid
        if issuer not in qr.ISSUERS:  # append-only: an issuer's QR number never changes
            qr.ISSUERS.append(issuer)
            ISSUERS_FILE.write_text(json.dumps(qr.ISSUERS, indent=0) + "\n", encoding="utf-8")
        store.append({"notice_id": nid, "issuer_code": issuer, "memo_no": memo_no, "issued_on": issued,
                      "notice_type": ir["type"], "text_canon": text, "text_sha256": text_sha,
                      "match_sha256": canon.sha256(canon.match(text)), "nums": ir["nums"], "valid_from": issued,
                      "valid_to": None, "recorded_from": known_at, "label": "OFFICIAL",
                      "source_url": rec["url"], "raw_sha256": rec["file"],
                      "published_on": row["date"] if row else None, "ocr_fingerprint": fp,
                      "noise_filter": res["noise_filter"], "relations": ir["relations"],
                      "word_conf": word_conf(text, pages)})
        counts["logged"] += 1
        if retry:
            store.resolve_review(rec["file"])
            counts["held before, now logged"] += 1

    apply_relations(store, counts)

    for code in OFFICES:
        if code != "gazette" and captured[code]:
            # shortcut: the window is inferred from the notices captured, newest first, and the crawl stopped
            # at 40 files mid-listing; record listing rows in the collector to make it exact.
            to = max(r["fetched_at"][:10] for r in recs if r["office"] == code)
            old = store.coverage(code)  # an update only widens the window
            store.set_coverage(code, OFFICES[code]["pages"][0], min([*captured[code], *([old["covered_from"]] if old else [])]),
                               max([to, *([old["covered_to"]] if old else [])]),
                               "inferred from captured notices; Gazette-only issuers are not covered")
    return store, counts, reasons


def reread(store, at, read=None, counts=None):
    """Plan §4.7: each current notice not read by today's pipeline (OCR fingerprint, noise filter, canon.py) gets a
    new version from today's reading of its own logged bytes. Status, validity and relations carry over: it is a
    re-reading, not an amendment. A reading that fails the gates, or names another memo, date or issuer, is not
    logged: the older reading stays current, and the case is printed for review.
    read(row) -> (text, pages, fingerprint, noise_filter, raw bytes); by default from the fingerprinted OCR cache."""
    counts = counts if counts is not None else collections.Counter()
    index = gazette_index()

    def read_cache(row):
        data = (CACHE / "raw" / row["raw_sha256"]).read_bytes()
        res = ocr.ocr_pdf(data, ocr.fingerprint())
        return canon.display(ocr.text(res["pages"])), res["pages"], ocr.fingerprint(), res["noise_filter"], data
    for row in store.current():
        text, pages, fp, nf, data = (read or read_cache)(row)
        text_sha = canon.sha256(text)
        if (row["ocr_fingerprint"], row["noise_filter"], row["text_sha256"]) == (fp, nf, text_sha):
            continue
        ir = compile_notice(text, {"url": row["source_url"], "raw_sha256": row["raw_sha256"], "fetched_at": at,
                                   "encoding": "ocr", "ocr_fingerprint": fp, "text_sha256": text_sha})
        why = gates(ir, text, pages, data, index.get(_http(row["source_url"])))
        f = ir["fields"]
        if (f.get("memo_no", {}).get("value"), f.get("issued_on", {}).get("value")) != (row["memo_no"],
                                                                                          row["issued_on"]):
            why = [*why, "REREAD_CHANGES_IDENTITY"]
        if why:
            counts["re-read: held, older reading stays current"] += 1
            print(f"  re-read held ({', '.join(why)}): {row['notice_id']}")
            continue
        store.append({**{k: row[k] for k in row.keys()}, "text_canon": text, "text_sha256": text_sha,
                      "match_sha256": canon.sha256(canon.match(text)), "nums": ir["nums"],
                      "relations": json.loads(row["relations"]), "recorded_from": at, "ocr_fingerprint": fp,
                      "noise_filter": nf, "word_conf": word_conf(text, pages)})
        counts["re-read: new version"] += 1
    return counts


def apply_relations(store, counts):
    """Relations -> new versions of their targets (plan §4.3, V5). CANCELS: valid until the cancelling notice's
    date. AMENDS: still in force, but its text is no longer the current one (a copy of it is NOT CURRENT).

    In log order, so a replay applies them identically. A target must be one logged notice issued earlier than
    the notice that relates to it (V5: no ambiguity, no cycles); a target not in the log is counted, not guessed.
    Each relation is recorded once; a cancelled notice takes no further relations."""
    for row in store.current():
        for rel in json.loads(row["relations"]):
            targets = [t for t in store.lookup_memo(rel["target"]["value"]) if t["notice_id"] != row["notice_id"]]
            if rel.get("target_date"):  # the wording names the target's date: only that notice can be meant
                targets = [t for t in targets if t["issued_on"] == rel["target_date"]["value"]]
            if not targets:
                counts[f"{rel['op']}: target not in the log"] += 1
            elif len(targets) > 1:  # never guessed: a wrong CANCELS voids a valid notice
                counts[f"{rel['op']}: target ambiguous (V5)"] += 1
                print(f"  ambiguous {rel['op']} in {row['notice_id']}: {[t['notice_id'] for t in targets]}")
            elif targets[0]["issued_on"] >= row["issued_on"]:
                counts[f"{rel['op']}: target not earlier (V5)"] += 1
            else:
                t = targets[0]
                reason = f"{'CANCELLED' if rel['op'] == 'CANCELS' else 'AMENDED'}_BY:{row['notice_id']}"
                if (t["status_reason"] or "").startswith("CANCELLED_BY:") or any(h["status_reason"] == reason for h in store.history(t["notice_id"])):
                    continue
                store.close(t["notice_id"], row["issued_on"] if rel["op"] == "CANCELS" else None, reason,
                            max(row["recorded_from"], t["recorded_from"]))
                counts[f"{rel['op']}: applied"] += 1


def publish(urls):
    """Send the latest checkpoint to each witness (C2SP tlog-witness); save it with their cosignatures."""
    import base64
    import urllib.error
    import urllib.request

    store, cp, lines = Store(str(DB)), CHECKPOINT.read_text(encoding="utf-8"), []
    hashes = store.leaf_hashes()
    for url in urls:
        old = 0
        for _ in range(2):  # the first try may learn the witness's size from a 409
            proof = merkle.consistency_proof(old, hashes) if 0 < old < len(hashes) else []
            body = f"old {old}\n" + "".join(base64.b64encode(p).decode() + "\n" for p in proof) + "\n" + cp
            req = urllib.request.Request(url.rstrip("/") + "/add-checkpoint", data=body.encode(), method="POST")
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    lines.append(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                answer = e.read().decode("utf-8", "replace").strip()
                if e.code == 409 and answer.isdigit() and int(answer) != old:
                    old = int(answer)
                    continue
                print(f"{url}: {e.code} {answer}")
                break
    if len(lines) < QUORUM:  # the verifier would refuse it; keep the last cosigned checkpoint instead
        sys.exit(f"{len(lines)} of {len(urls)} witnesses cosigned, quorum is {QUORUM}: nothing saved")
    COSIGNED.write_text(cp + "".join(lines), encoding="utf-8", newline="")
    print(f"{len(lines)} of {len(urls)} witnesses cosigned; saved {COSIGNED.relative_to(ROOT)}")


def pins():
    """Public keys the offline verifier trusts, built into it (plan §4.7: keys pinned in the installed app)."""
    from src.ledger import qr
    from src.witness.witness import load_or_create

    # Retired log keys stay pinned so old receipts still verify; a checkpoint a stolen retired key signs now gets
    # no witness cosignatures (they trust only the new key), so it fails at step 5 (SECURITY.md).
    retired = RETIRED.read_text(encoding="utf-8").split() if RETIRED.exists() else []
    PINS.write_text(json.dumps({"log_vkeys": [signer().vkey, *retired],
                                "witness_vkeys": [load_or_create(w).vkey for w in WITNESSES],
                                "quorum": QUORUM, "issuers": qr.ISSUERS}, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    print(f"wrote {PINS.relative_to(ROOT)}")


def write_tiles():
    """The log as static tiles, with the newest checkpoint that covers the whole log (cosigned if it does)."""
    from src.ledger import tiles

    store = Store(str(DB))
    for path in (COSIGNED, CHECKPOINT):
        if path.exists():
            cp = path.read_text(encoding="utf-8")
            if note.parse_checkpoint(note.open_note(cp, [])[0])[1] == store.size():
                break
    else:
        sys.exit("no checkpoint for the current log size: run src/ingest.py (and publish) first")
    leaves = [r[0] for r in store.db.execute("SELECT leaf FROM notice_version ORDER BY log_index")]
    print(f"wrote {tiles.write(TILES, leaves, cp)} files for {len(leaves)} leaves to {TILES.relative_to(ROOT)}"
          f" with {path.name}")


def lookup(store, query):
    keys = [m.key for m in memo.find_memos("স্মারক নং: " + unicodedata.normalize("NFC", query))]
    return [r for k in keys for r in store.lookup_memo(k)], [r for k in keys for r in store.reviews(
        "memo_no = ?", (k,))]


def now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def git(*args):
    import subprocess
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT)


def journal_line(at, before, store, base=False):
    """What an update (or, base=True, a rebuild) ran on and what it gave: the V8 record of it."""
    return {"at": at, "base": base, "commit": git("rev-parse", "HEAD").stdout.strip(),
            "dirty": bool(git("status", "--porcelain", "--untracked-files=no").stdout.strip()),
            "ocr_fingerprint": ocr.fingerprint(), "noise_filter": ocr.NOISE_FILTER, "size_before": before[0],
            "root_before": before[1], "size_after": store.size(), "root_after": store.root().hex()}


def update(store, at):
    """New cached PDFs fetched by `at`, held files that now pass, then re-readings: one append-only update."""
    store, counts, reasons = build(store=store, at=at)  # before re-readings: fetch times are older
    reread(store, at, counts=counts)
    return store, counts, reasons


def replay_journal(entries, build_base=lambda at: build(at=at)[0], apply=update, same_code=lambda commit: git(
        "diff", "--quiet", commit, "--", "src", "data/fixtures").returncode == 0, fingerprint=None):  # vs the files
    """V8 for an updated log: rebuild the base as of its journalled time, re-run each update, and compare every
    size and root with the journal. Returns None, or why it cannot reproduce. Code, fixtures (the Gazette index)
    and OCR models are used as they are now, so a line made with others is refused, never replayed with today's."""
    fingerprint = fingerprint or ocr.fingerprint()
    if not entries or not entries[0].get("base"):
        return "the journal does not start with its base build: rebuild with src/ingest.py first"
    store = None
    for n, e in enumerate(entries):
        what = "base" if n == 0 else f"update {n} ({e['at']})"
        if e["dirty"]:
            return f"{what} ran on uncommitted code: it cannot be reproduced"
        if not same_code(e["commit"]):
            return f"{what} ran at {e['commit'][:12]}, whose src/ or fixtures differ: check it out and replay there"
        if e["ocr_fingerprint"] != fingerprint:
            return f"{what} read with OCR models {e['ocr_fingerprint']}, these are {fingerprint}: fetch those first"
        if n and (store.size(), store.root().hex()) != (e["size_before"], e["root_before"]):
            return f"{what}: the log before it does not match the journal"
        store = build_base(e["at"]) if n == 0 else apply(store, e["at"])[0]
        if (store.size(), store.root().hex()) != (e["size_after"], e["root_after"]):
            return f"{what}: gave root {store.root().hex()[:16]}…, the journal says {e['root_after'][:16]}…"
        print(f"{what}: {store.size()} leaves, root {e['root_after'][:16]}… OK")
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["lookup"]:
        store = Store(str(DB))
        found, held = lookup(store, " ".join(sys.argv[2:]))
        for r in found:
            print(f"{r['notice_id']}\n  issuer {r['issuer_code']} · memo {r['memo_no']} · issued {r['issued_on']}"
                  f" · type {r['notice_type']} · log index {r['log_index']}\n  source {r['source_url']}\n"
                  f"  fetched {r['recorded_from']} · raw {r['raw_sha256'][:16]}…\n  {r['text_canon'][:300]}\n")
        for r in held:
            print(f"held for review ({', '.join(json.loads(r['reasons']))}): {r['source_url']}")
        if not found and not held:
            print("no logged notice with that memo number")
        return
    if sys.argv[1:2] == ["publish"]:
        return publish(sys.argv[2:])
    if sys.argv[1:2] == ["pins"]:
        return pins()
    if sys.argv[1:2] == ["tiles"]:
        return write_tiles()
    if sys.argv[1:2] == ["replay"]:  # V8: two builds from one cache must give one root, and the journal its roots
        entries = [json.loads(x) for x in JOURNAL.read_text(encoding="utf-8").splitlines()] if JOURNAL.exists() else []
        at = entries[0]["at"] if entries else None
        roots = [build(at=at)[0].root().hex() for _ in range(2)]
        print("replay roots:", roots, "OK" if roots[0] == roots[1] else "MISMATCH")
        if roots[0] != roots[1]:
            sys.exit(1)
        sys.exit(replay_journal(entries) if entries else None)
    if sys.argv[1:2] == ["published"]:
        if not COSIGNED.exists():
            sys.exit("no cosigned checkpoint: run src/ingest.py publish first")
        PUBLISHED.write_text(COSIGNED.read_text(encoding="utf-8"), encoding="utf-8", newline="")
        return print(f"recorded {PUBLISHED.relative_to(ROOT)}: from now on, src/ingest.py update only")
    if sys.argv[1:2] == ["update"]:
        if not DB.exists():
            sys.exit("no log to update: run src/ingest.py first")
        at = sys.argv[2] if len(sys.argv) > 2 else now()
        store = Store(str(DB))
        before = (store.size(), store.root().hex())
        store, counts, reasons = update(store, at)
        with JOURNAL.open("a", encoding="utf-8") as j:  # `src/ingest.py replay` re-runs it (V8)
            j.write(json.dumps(journal_line(at, before, store)) + "\n")
    else:
        if PUBLISHED.exists():  # plan §4.7: a published log is never rebuilt
            sys.exit(f"{PUBLISHED.relative_to(ROOT)} exists: the log is published; use src/ingest.py update")
        for path in (DB, JOURNAL):  # a rebuild is a new base: the journal of updates to the old one goes too
            if path.exists():
                path.unlink()
        at = now()
        store, counts, reasons = build(str(DB), at=at)
        JOURNAL.write_text(json.dumps(journal_line(at, (0, merkle.root([]).hex()), store, base=True)) + "\n",
                           encoding="utf-8")
    for k, v in sorted(counts.items()):
        print(f"{k}: {v}")
    print("review reasons:", dict(reasons.most_common()))
    cp = store.checkpoint(ORIGIN, signer())
    CHECKPOINT.write_text(cp, encoding="utf-8", newline="")  # signed notes are LF; Windows would write CRLF
    print("\n" + cp)


if __name__ == "__main__":
    main()
