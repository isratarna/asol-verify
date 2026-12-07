"""AsolBench v1 (plan §5.6, §6): verdicts on degraded genuine copies and on tampered copies of logged notices.

    python -I src/bench/asolbench.py [dev|test] [n] [seed]    # default: dev 40 0
    python -I src/bench/asolbench.py blockers <report.json>   # what keeps genuine copies from MATCHES
    python -I src/bench/asolbench.py table <report.json>      # the plan's §6.3 row from a report
    python -I src/bench/asolbench.py freeze                   # once: fix today's split in data/fixtures/

For each sampled logged notice, page 1 of its own PDF is rendered at 300 dpi and turned into two queries:
  GENUINE  downscaled and JPEG-compressed like a shared screenshot. Expected: MATCHES OFFICIAL (or NOT CURRENT).
  TAMPERED one confidently read word with digits gets one digit changed, painted into the word's OCR box;
           stamped "DEMO COPY — FAKE" (plan §5.6: never an unwatermarked fake); then degraded the same way.
           Expected: ALTERED, with the changed word in the diff.
Queries live in memory only; nothing is written but the report (data/cache/bench/).

Split (§5.6 step 6), by office and by time: per issuer, notices sorted by issue date; the latest 30% are test.
Tune on dev only (§6.4); the report records the split, the seed and the git commit.
"""
import collections
import hashlib
import json
import random
import re
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

import pymupdf  # noqa: E402

from src.ingest import CACHE, DB  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.match import matcher as m  # noqa: E402
from src.normalize import canon, ocr  # noqa: E402

OUT = CACHE / "bench"
FROZEN = ROOT / "data" / "fixtures" / "asolbench-split-v1.json"  # which logged notice is dev and which is test
TEST_SHARE = 0.3
FONT = Path("C:/Windows/Fonts/Nirmala.ttc")  # shortcut: Windows only; point at a Noto Bengali file elsewhere
SCREEN_DPI, JPEG_QUALITY = 110, 60  # roughly a phone screenshot of an A4 page, recompressed by a chat app
TAMPER_CONF = 90.0
ANCHORS = (0, 1, 2, 3)  # ablation: the verdict under each matcher.ANCHOR, from one OCR pass per query
BN, EN = "০১২৩৪৫৬৭৮৯", "0123456789"
NUMBER = re.compile(r"[০-৯0-9][০-৯0-9.,/:\-]*")  # digits and punctuation only: drawable without shaping
GREEN = (m.VERIFIED, m.MATCHES, m.NOT_CURRENT)  # a tampered copy given any of these was let through


def split(rows, frozen=FROZEN):
    """{notice_id: 'dev' | 'test'}: per issuer, the latest TEST_SHARE of notices by issue date are test.
    Once frozen (`freeze`), a notice keeps its part, and notices logged later are 'new': in neither, so new crawls
    never move a test notice into dev."""
    if frozen and Path(frozen).exists():
        parts = json.loads(Path(frozen).read_text(encoding="utf-8"))["parts"]
        return {r["notice_id"]: parts.get(r["notice_id"], "new") for r in rows}
    out, by_issuer = {}, collections.defaultdict(list)
    for r in rows:
        by_issuer[r["issuer_code"]].append(r)
    for group in by_issuer.values():
        group.sort(key=lambda r: (r["issued_on"], r["notice_id"]))
        cut = len(group) - round(len(group) * TEST_SHARE)
        for i, r in enumerate(group):
            out[r["notice_id"]] = "dev" if i < cut else "test"
    return out


def bump(word):
    """Change the last digit of word by one, in its own script. None if it has no digit."""
    for i in range(len(word) - 1, -1, -1):
        for digits in (BN, EN):
            if word[i] in digits:
                return word[:i] + digits[(digits.index(word[i]) + 1) % 10] + word[i + 1:]
    return None


def degrade(page_pix):
    """A 300 dpi page -> what a shared screenshot looks like: downscaled, then JPEG."""
    small = pymupdf.Pixmap(page_pix, round(page_pix.width * SCREEN_DPI / ocr.DPI),
                           round(page_pix.height * SCREEN_DPI / ocr.DPI), None)
    return small.tobytes("jpeg", jpg_quality=JPEG_QUALITY)


def tamper(page_pix, word):
    """Paint bump(word["text"]) over the word's box; stamp the watermark. Returns a 300 dpi Pixmap."""
    doc = pymupdf.open()
    page = doc.new_page(width=page_pix.width, height=page_pix.height)  # 1 unit = 1 pixel at 300 dpi
    page.insert_image(page.rect, pixmap=page_pix)
    l, t, w, h = word["box"]
    new = bump(word["text"])
    page.draw_rect(pymupdf.Rect(l - 2, t - 2, l + w + 2, t + h + 2), color=None, fill=(1, 1, 1))
    # Digits and punctuation need no shaping: plain text, as wide as the old word, on its baseline.
    page.insert_font(fontname="bn", fontfile=str(FONT))
    size = w / pymupdf.Font(fontfile=str(FONT)).text_length(new, fontsize=1)
    page.insert_text((l, t + h), new, fontname="bn", fontsize=size)
    page.insert_text((page_pix.width * 0.2, page_pix.height * 0.93), "DEMO COPY — FAKE",
                     fontsize=page_pix.width / 18, color=(0.8, 0, 0))
    return page.get_pixmap(dpi=72, colorspace=pymupdf.csGRAY)  # 72 dpi of a pixel-sized page = 300 dpi


def target_word(words, rng):
    """A confidently read number (a date, a memo, an amount) from the page's own OCR (the text the log holds)."""
    pool = [w for w in words if NUMBER.fullmatch(w["text"]) and bump(w["text"]) and w["conf"] >= TAMPER_CONF
            and w["box"][3] >= 20]
    return rng.choice(pool) if pool else None


def judge(store, image, today):
    """-> (verdict at the matcher's settings, {anchor: verdict}). OCR runs once; only the rules are re-applied."""
    text, conf = m.read_image(image)
    res, default, ablation = m.check_text(store, text, conf, today=today), m.ANCHOR, {}
    try:
        for a in ANCHORS:
            m.ANCHOR = a
            ablation[a] = m.check_text(store, text, conf, today=today)["verdict"]
    finally:
        m.ANCHOR = default
    return res, ablation


def run(part="dev", n=40, seed=0, today=None):
    store = Store(str(DB))
    rows = store.current()
    parts = split(rows)
    rng = random.Random(seed)
    sample = [r for r in rows if parts[r["notice_id"]] == part]
    sample = rng.sample(sample, min(n, len(sample)))
    fp, cases, commit = ocr.fingerprint(), [], git_commit()
    for r in sample:
        data = (CACHE / "raw" / r["raw_sha256"]).read_bytes()
        page_pix = pymupdf.open(stream=data, filetype="pdf")[0].get_pixmap(dpi=ocr.DPI, colorspace=pymupdf.csGRAY)
        t0 = time.monotonic()
        res, abl = judge(store, degrade(page_pix), today)
        cases.append({**_case(r, "GENUINE", res, time.monotonic() - t0), "anchor_ablation": abl})
        word = target_word(ocr.ocr_pdf(data, fp)["pages"][0], rng)
        if word is None:
            cases.append({**_case(r, "TAMPERED", None, 0), "verdict": "SKIPPED_NO_DIGIT_WORD"})
            continue
        t0 = time.monotonic()
        res, abl = judge(store, degrade(tamper(page_pix, word)), today)
        case = {**_case(r, "TAMPERED", res, time.monotonic() - t0), "anchor_ablation": abl}
        old, new = canon.match(word["text"]), canon.match(bump(word["text"]))
        case.update(changed=[old, new], right_words=any(old in d["official"] and new in d["shown"]
                                                        for d in res["diff"]))
        cases.append(case)
    return report(part, n, seed, parts, cases, commit)


def _case(r, kind, res, secs):
    if res is None:
        return {"notice_id": r["notice_id"], "issuer": r["issuer_code"], "kind": kind}
    return {"notice_id": r["notice_id"], "issuer": r["issuer_code"], "kind": kind, "verdict": res["verdict"],
            "reason": res.get("reason"), "matched": (res.get("notice") or {}).get("notice_id"),
            "seconds": round(secs, 1), "diff": res.get("diff", [])}  # so every miss can be classified from the report


def git_commit():
    """The code under test, read when a run starts: a commit made while it runs must not relabel it."""
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT)
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True,
                           text=True, cwd=ROOT).stdout.strip()
    return commit.stdout.strip() + ("+dirty" if dirty else "")


def region_kind(d, last):
    """Why one diff region of a genuine copy blocks MATCHES (docs/asolbench.md). d: an entry of a verdict's diff."""
    o, q, c = d["official"], d["shown"], d["confidence"] or 0
    if not q:
        return "tail: official text with nothing shown" if last else "deletion"
    if not o:
        return "insertion (masthead, stamp)"
    a, b = m._digits([o]), m._digits([q])
    if a == b:
        return "words differ, read >=80" if c >= 80 else "words differ, read <80"
    if last and len(o) > 4 * len(q):
        return "tail: later pages against a junk token"
    if a.replace("8", "4") == b.replace("8", "4"):
        return "digits: 8 against 4 only"
    if len(a) != len(b):
        return "digits: count differs"
    return "digits: same count, read >=80" if c >= 80 else "digits: same count, read <80"


def blockers(path):
    """Count, over a report's genuine copies that found their notice, the copies having each kind of region."""
    cases = json.loads(Path(path).read_text(encoding="utf-8"))["cases"]
    found = [c for c in cases if c["kind"] == "GENUINE" and c.get("diff")]
    per = collections.Counter(k for c in found for k in {region_kind(d, i == len(c["diff"]) - 1)
                                                          for i, d in enumerate(c["diff"])})
    sizes = sorted(len(c["diff"]) for c in found)
    return {"copies": len(found), "regions_min_median_max": [sizes[0], sizes[len(sizes) // 2], sizes[-1]] if sizes
            else None, "copies_with_kind": dict(per.most_common())}


def table(rep):
    """Plan §6.3, the Asol row, from a report: counts beside every percentage (§6.4)."""
    s = rep["summary"]
    cell = lambda k: f"{s[k]['n']} / {s[k]['of']} ({s[k]['pct']}%)"  # noqa: E731
    return ("| Method | False-verified | False-red | ALTERED recall | Abstention |\n|---|---|---|---|---|\n"
            f"| B3 Asol ({rep['part']}, n = {rep['n']}, seed {rep['seed']}, `{rep['commit']}`) | "
            f"{cell('false_verified')} | {cell('false_red')} | {cell('altered_recall')} | {cell('abstention')} |")


def report(part, n, seed, parts, cases, commit):
    gen = [c for c in cases if c["kind"] == "GENUINE"]
    tam = [c for c in cases if c["kind"] == "TAMPERED" and c["verdict"] != "SKIPPED_NO_DIGIT_WORD"]

    def share(k, total):
        return {"n": k, "of": total, "pct": round(100 * k / total, 1) if total else None}
    summary = {
        "false_verified": share(sum(c["verdict"] in GREEN for c in tam), len(tam)),
        "false_red": share(sum(c["verdict"] in (m.ALTERED, m.NOT_FOUND) for c in gen), len(gen)),
        "genuine_matched_right_notice": share(sum(c["verdict"] in GREEN and c["matched"] == c["notice_id"]
                                                  for c in gen), len(gen)),
        "altered_recall": share(sum(c["verdict"] == m.ALTERED for c in tam), len(tam)),
        "altered_with_right_words": share(sum(c["verdict"] == m.ALTERED and c["right_words"] for c in tam), len(tam)),
        "abstention": share(sum(c["verdict"] == m.CANT for c in cases if c in gen or c in tam), len(gen) + len(tam)),
        "abstention_reasons": dict(collections.Counter(c["reason"] for c in gen + tam if c["verdict"] == m.CANT)),
        "verdicts": {k: dict(collections.Counter(c["verdict"] for c in cases if c["kind"] == k))
                     for k in ("GENUINE", "TAMPERED")},
        "anchor_ablation": {a: {
            "false_red": sum(c["anchor_ablation"][a] in (m.ALTERED, m.NOT_FOUND) for c in gen),
            "altered": sum(c["anchor_ablation"][a] == m.ALTERED for c in tam),
            "altered_with_right_words": sum(c["anchor_ablation"][a] == m.ALTERED and c["right_words"] for c in tam),
            "false_verified": sum(c["anchor_ablation"][a] in GREEN for c in tam)} for a in ANCHORS},
    }
    split_sha = hashlib.sha256(json.dumps(sorted(parts.items())).encode()).hexdigest()[:16]
    out = {"part": part, "n": n, "seed": seed, "commit": commit,
           "split_sha256": split_sha, "split_sizes": dict(collections.Counter(parts.values())),
           "ocr_fingerprint": ocr.fingerprint(), "settings": {"screen_dpi": SCREEN_DPI, "jpeg": JPEG_QUALITY,
                                                              "tamper_conf": TAMPER_CONF},
           "run_at": date.today().isoformat(), "summary": summary, "cases": cases}
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{part}-n{n}-s{seed}-{out['commit']}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    out["path"] = str(path.relative_to(ROOT))
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["freeze"]:  # once: records today's split for good
        if FROZEN.exists():
            sys.exit(f"{FROZEN} exists; a new split needs a new file name")
        parts = split(Store(str(DB)).current(), frozen=None)
        FROZEN.write_text(json.dumps({"split_sha256": hashlib.sha256(json.dumps(sorted(parts.items())).encode())
                                      .hexdigest()[:16], "frozen_on": date.today().isoformat(),
                                      "parts": dict(sorted(parts.items()))}, ensure_ascii=False, indent=0) + "\n",
                          encoding="utf-8")
        print(FROZEN, collections.Counter(parts.values()))
        sys.exit()
    if a[:1] == ["table"]:  # python -I src/bench/asolbench.py table data/cache/bench/<report>.json
        print(table(json.loads(Path(a[1]).read_text(encoding="utf-8"))))
        sys.exit()
    if a[:1] == ["blockers"]:  # python -I src/bench/asolbench.py blockers data/cache/bench/<report>.json
        print(json.dumps(blockers(a[1]), ensure_ascii=False, indent=1))
        sys.exit()
    res = run(a[0] if a else "dev", int(a[1]) if len(a) > 1 else 40, int(a[2]) if len(a) > 2 else 0)
    print(json.dumps({k: res[k] for k in ("part", "n", "seed", "commit", "split_sizes", "summary", "path")},
                     ensure_ascii=False, indent=1))
    print(table(res))
