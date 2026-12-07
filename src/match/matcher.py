"""A screenshot, PDF or pasted text -> exactly one verdict, with evidence (plan §2.2, §4.5).

Fail closed: anything the rules below do not positively establish is CAN'T VERIFY. OCR noise can never produce a
green verdict, and the image path tops out at MATCHES OFFICIAL; only the exact logged bytes earn VERIFIED.
"""
import difflib
import hashlib
import json
import re
import unicodedata
from datetime import date

import pymupdf

from src.compiler import dates, memo
from src.compiler.ir import compile_notice, tokenize
from src.engine import invariants
from src.engine.diffproof import v4
from src.normalize import canon, ocr

VERIFIED, MATCHES, NOT_CURRENT, ALTERED, NOT_FOUND, CANT = (
    "VERIFIED", "MATCHES_OFFICIAL", "NOT_CURRENT", "ALTERED", "NOT_FOUND", "CANT_VERIFY")
SHINGLE = 3
CANDIDATE_MIN = 0.15  # shingle overlap to consider a notice at all
MATCH_MIN = 0.35      # overlap for "this is that notice"; below it a query has no counterpart in the log
TIE_GAP = 0.05        # V1: a runner-up this close means two notices fit, so no unique match
# Equal words needed on each side before a change can be proof. 1: a change at a crop boundary is never proof.
# AsolBench dev seeds 0+1: 1 gives 1 false red and 36 tampers caught, 3 gives 0 and 23 (docs/asolbench.md).
ANCHOR = 1
MAX_PAGES = 20
MAX_PIXELS = 40_000_000
# Letterhead names of the monitored offices, as printed (NFC). Used only to say which office a query claims.
ISSUER_NAMES = {
    "mopa": r"জনপ্রশাসন\s*মন্ত্রণালয়",
    "mohpw": r"গৃহায়ন\s*ও\s*গণপূর্ত\s*মন্ত্রণালয়",
    "nbr": r"জাতীয়\s*রাজস্ব\s*বোর্ড",
    "bisecb": r"উচ্চ\s*মাধ্যমিক\s*শিক্ষা\s*বোর্ড,?\s*কুমিল্লা",
}
ISSUER_RX = {k: re.compile(unicodedata.normalize("NFC", v)) for k, v in ISSUER_NAMES.items()}


def shingles(words):
    return {tuple(words[i:i + SHINGLE]) for i in range(max(1, len(words) - SHINGLE + 1))}


def overlap(q, c):
    """Share of the query's shingles found in the candidate: a cropped screenshot still scores high."""
    return len(q & c) / len(q) if q else 0.0


def claimed_issuer(text):
    """The office named in the letterhead: before the memo number. Not the body, which may name other offices
    (AsolBench run 5: a Cabinet Division committee list naming the public administration ministry gave a false
    NOT FOUND). No memo, no letterhead to read: no claim, so no NOT FOUND."""
    memos = memo.find_memos(text)
    head = text[:memos[0].start] if memos else ""
    found = [k for k, rx in ISSUER_RX.items() if rx.search(head)]
    return found[0] if len(found) == 1 else None


def _digits(words):
    """Dates, memo numbers, counts and amounts: the digits a change touches (already ASCII in matching form)."""
    return "".join(ch for w in words for ch in w if ch.isdigit())


def _memo_keys(text):
    keys = [m.key for m in memo.find_memos(text)]
    # The measured OCR failure: a leading Bangla ৪ read as Latin 8. Only for finding candidates, never deciding.
    return keys + [re.sub(r"^8", "4", k) for k in keys if k.startswith("8")]


def candidates(store, words, keys):
    """Notices with a memo the query shows, if one of them fits; else every current notice. The memo tells apart
    near-identical notices (Election Commission); a misread memo must never hide the right notice, and no office
    the query seems to name limits the search (run 5: two genuine copies called NOT FOUND that way)."""
    q = shingles(words)

    def score(rows):
        scored = [(overlap(q, shingles(canon.match(r["text_canon"]).split())), r) for r in rows]
        return sorted([s for s in scored if s[0] >= CANDIDATE_MIN], key=lambda s: -s[0])
    by_memo = score({r["version_id"]: r for k in keys for r in store.lookup_memo(k)}.values())
    # shortcut: the fallback scans the whole log per query; index shingles past a few thousand notices.
    return by_memo if by_memo and by_memo[0][0] >= MATCH_MIN else score(store.current())


def align(official, query, conf, oconf=None):
    """difflib alignment -> changed regions [(official words, query words, query confidences, at_edge,
    official confidences or None, [equal words right before, right after], (i1, i2, j1, j2))]."""
    out = []
    ops = difflib.SequenceMatcher(None, official, query, autojunk=False).get_opcodes()
    run = [i2 - i1 if op == "equal" else 0 for op, i1, i2, _, _ in ops]
    for n, (op, i1, i2, j1, j2) in enumerate(ops):
        if op != "equal":
            edge = op == "delete" and (n == 0 or n == len(ops) - 1)  # cropped off the top or bottom
            around = [run[n - 1] if n > 0 else 0, run[n + 1] if n < len(ops) - 1 else 0]
            out.append((official[i1:i2], query[j1:j2], conf[j1:j2], edge, oconf and oconf[i1:i2], around,
                        (i1, i2, j1, j2)))
    return out


def _scripts(words):
    """The script of each digit, as printed (display form): b for Bangla, e for Latin."""
    return "".join("b" if "০" <= ch <= "৯" else "e" for w in words for ch in w if ch.isdigit())


def _sure(c):
    return bool(c) and min(c) >= invariants.CONF_MIN


def _gate(verdict, row, result):
    """The one place a green verdict leaves the matcher: the logged notice must still pass V2, V3 and V6."""
    if verdict in (VERIFIED, MATCHES, NOT_CURRENT) and row is not None:
        ir = compile_notice(row["text_canon"], {})
        failed = invariants.v2_structure(ir) + invariants.v3_grounded(ir, row["text_canon"]) + \
            invariants.v6_temporal(ir, row["text_canon"])
        if failed:
            return {**result, "verdict": CANT, "reason": "LOGGED_NOTICE_FAILS_INVARIANTS", "invariants": failed}
    return {**result, "verdict": verdict}


def _notice(row):
    return {k: row[k] for k in ("notice_id", "issuer_code", "memo_no", "issued_on", "notice_type", "source_url",
                                "raw_sha256", "recorded_from", "log_index", "valid_from", "valid_to",
                                "status_reason", "text_canon")}


def _status(store, row, today):
    _, in_force = store.status_as_of(row["notice_id"], today.isoformat())
    return in_force is not False and not row["status_reason"]


def check_pdf(store, data, today=None):
    rows = store.by_raw(hashlib.sha256(data).hexdigest())
    if len(rows) == 1:
        row, today = rows[0], today or date.today()
        verdict = VERIFIED if _status(store, row, today) else NOT_CURRENT
        return _gate(verdict, row, {"reason": "EXACT_LOGGED_BYTES", "notice": _notice(row), "diff": [],
                                    "red_flags": [], "proof": store.inclusion_proof(row["log_index"])})
    pages = ocr.ocr_pdf(data, cache=False, max_pages=MAX_PAGES)["pages"]  # a query is never stored
    words = [w for p in pages for w in p]
    return check_text(store, ocr.text(pages), [w["conf"] for w in words], today=today)


def check_image(store, image_bytes, today=None):
    return check_text(store, *read_image(image_bytes), today=today)


class UnsupportedFile(Exception):
    pass


def check_file(store, data, today=None):
    """A PDF, PNG or JPEG, told apart by its first bytes (never by a name or a claimed type)."""
    if data[:5] == b"%PDF-":
        return check_pdf(store, data, today)
    if data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n":
        return check_image(store, data, today)
    raise UnsupportedFile("send a PDF, PNG or JPEG")


def read_image(image_bytes):
    """-> (text, confidence per word). Decode with MuPDF and re-encode as greyscale PNG: Tesseract never parses
    the uploaded bytes directly, and a huge image is refused before OCR."""
    try:
        pix = pymupdf.Pixmap(image_bytes)
    except Exception as e:  # MuPDF raises its own error types for undecodable input
        raise ValueError("unreadable image") from e
    if pix.width * pix.height > MAX_PIXELS:
        raise ValueError("image too large")
    if pix.n - pix.alpha != 1:
        pix = pymupdf.Pixmap(pymupdf.csGRAY, pix)
    words = ocr.clean([ocr.ocr_png(pix.tobytes("png"))])[0]  # same corrections as the logged text
    return ocr.text([words]), [w["conf"] for w in words]


def check_text(store, text, conf=None, today=None, issuer=None):
    """conf: OCR confidence per word of text (None for typed or pasted text: every word is as read)."""
    today = today or date.today()
    display = canon.display(text)
    words = canon.match(display).split()
    if conf is None or len(conf) != len(words):
        conf = [100.0] * len(words) if conf is None else None
    if conf is None:
        return {"verdict": CANT, "reason": "OCR_WORDS_UNALIGNED", "notice": None, "diff": [], "red_flags": []}
    flags = dates.red_flags(display)
    issuer = issuer or claimed_issuer(display)
    base = {"notice": None, "diff": [], "red_flags": flags, "claimed_issuer": issuer}

    scored = candidates(store, words, _memo_keys(display))
    if scored and scored[0][0] >= MATCH_MIN:
        if len(scored) > 1 and scored[1][0] >= scored[0][0] - TIE_GAP and \
                scored[1][1]["notice_id"] != scored[0][1]["notice_id"]:
            return {**base, "verdict": CANT, "reason": "V1_NO_UNIQUE_MATCH",
                    "candidates": [_notice(r) for _, r in scored[:3]]}
        score, row = scored[0]
        official = canon.match(row["text_canon"]).split()
        oconf = json.loads(row["word_conf"]) if row["word_conf"] else None
        changes = align(official, words, conf, oconf if oconf and len(oconf) == len(official) else None)
        diff = [{"official": " ".join(o), "shown": " ".join(q), "confidence": min(c, default=None), "around": a}
                for o, q, c, edge, _, a, _ in changes if not edge]
        result = {**base, "notice": _notice(row), "similarity": round(score, 3), "diff": diff}
        oraw, qraw = row["text_canon"].split(), display.split()  # same words, digits not yet unified
        paired = len(oraw) == len(official) and len(qraw) == len(words)
        real = [(o, q, c, oc, min(a) >= ANCHOR,
                 paired and _scripts(oraw[i1:i2]) == _scripts(qraw[j1:j2]))
                for o, q, c, edge, oc, a, (i1, i2, j1, j2) in changes if not edge]
        # A change is critical when the digits differ; a dot read as a comma or a misread letter beside a number is
        # not. A change that is only 8 against 4 is OCR's ৪/8 confusion until shown otherwise (AsolBench: two of
        # three false reds), so it blocks a match but never proves an alteration.
        crit = [r for r in real if _digits(r[0]) != _digits(r[1])]
        # ALTERED needs a substitution read surely on both sides: the logged words, as OCR read them at ingest, and
        # the shown words. An insertion or deletion, or a logged word read badly (a masthead, a smudge), is never
        # proof (AsolBench run 2: all nine false reds). Without the logged side's confidence nothing is sure.
        # And a number is replaced by a number of the same length: in run 3 every false red had digits gained or
        # lost (letters read as digits, ")" as "1", a page cut off). A change of length is shown, never proven.
        # And both sides agree on the words around it (ANCHOR). And each digit is in the same script on both sides:
        # a Bangla number read in Latin digits is OCR's English model at work, not an edit (৪১ read "83": AsolBench
        # runs 4, 7 and 10). A forger editing a Bangla notice types Bangla digits.
        sure = [r for r in crit if r[0] and r[1] and _sure(r[3]) and r[4] and r[5] and
                len(_digits(r[0])) == len(_digits(r[1])) and
                _digits(r[0]).replace("8", "4") != _digits(r[1]).replace("8", "4")]
        # Only the sure changes need a sure read: an unsure seal or watermark elsewhere does not unsee them.
        confident = bool(sure) and all(_sure(r[2]) for r in sure)
        if crit:
            if confident and not v4(official, words, [w for o, *_ in changes for w in o],
                                    [w for _, q, *_ in changes for w in q]):
                return {**result, "verdict": ALTERED, "reason": "CRITICAL_WORDS_DIFFER"}
            return {**result, "verdict": CANT, "reason": "POSSIBLE_DIFFERENCE_COMPARE_YOURSELF"}
        if any(_sure(r[2]) for r in real) or any(not r[1] for r in real):
            return {**result, "verdict": CANT, "reason": "WORDS_DIFFER_COMPARE_YOURSELF"}
        verdict = MATCHES if _status(store, row, today) else NOT_CURRENT
        return _gate(verdict, row, {**result, "reason": "ALL_CRITICAL_FIELDS_IDENTICAL"})

    held = [r for k in _memo_keys(display) for r in store.reviews("memo_no = ?", (k,))]
    q = shingles(words)
    held += [r for r in store.reviews("text_canon IS NOT NULL")
             if overlap(q, shingles(canon.match(r["text_canon"]).split())) >= MATCH_MIN]
    if held:
        return {**base, "verdict": CANT, "reason": "MATCHES_A_NOTICE_HELD_FOR_REVIEW",
                "held": [r["source_url"] for r in held]}
    cov = store.coverage(issuer) if issuer else None
    if cov is None:
        return {**base, "verdict": CANT, "reason": "ISSUER_NOT_MONITORED" if issuer else "ISSUER_UNKNOWN"}
    claimed = dates.dual_date(display)
    claimed = claimed[2] if claimed else next((d for *_, d in dates.find_dates(display)), None)
    if claimed is None:
        return {**base, "verdict": CANT, "reason": "NO_DATE_TO_CHECK_COVERAGE"}
    if not cov["covered_from"] <= claimed.isoformat() <= cov["covered_to"]:
        return {**base, "verdict": CANT, "reason": "DATE_OUTSIDE_COVERAGE", "coverage": dict(cov)}
    return {**base, "verdict": NOT_FOUND, "reason": "MONITORED_ISSUER_HAS_NO_SUCH_NOTICE", "coverage": dict(cov),
            "log_size": store.size(), "log_root": store.root().hex()}
