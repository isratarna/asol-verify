"""Calibrate CONF_MIN, the OCR confidence a memo number needs before a notice is logged (src/engine/invariants.py).

    python -I src/engine/calibrate.py

Ground truth is the Gazette index title (HTML, not OCR). For every cached Gazette PDF whose title carries a
memo number, the OCR'd memo is compared with it, after every other gate except the listing check itself: that
is the position of an office with no listing, where confidence and the text layer are all we have. A floor is
chosen on the older 70% of notices (dev, by issue date) as the lowest one at which no wrong memo got through;
the newest 30% (test) is then counted once with that floor and not used to choose it (plan §6.4).

Entries whose memo key and date are shared with another index entry (same-day reprints and batches) are left
out, so a reprint pair is not counted twice.
"""
import collections
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

import pymupdf  # noqa: E402

from src.compiler import memo  # noqa: E402
from src.compiler.ir import compile_notice  # noqa: E402
from src.engine import invariants  # noqa: E402
from src.ingest import CACHE, _http, gazette_index, manifest, word_conf  # noqa: E402
from src.normalize import canon, ocr  # noqa: E402
from src.normalize.ocr_check import wilson  # noqa: E402

FLOORS = (0, 50, 60, 65, 70, 75, 80, 85, 90)
TEST_SHARE = 0.3


def cases():
    """(issued_on, ocr memo, listing memo, lowest memo-token confidence) per Gazette PDF that can be judged."""
    index, fp, seen, out = gazette_index(), ocr.fingerprint(), set(), []
    key_day = collections.Counter((m[0].key, r["date"]) for r in index.values()
                                  if (m := memo.find_memos(unicodedata.normalize("NFC", r["title"]))))
    for rec in manifest():
        row = index.get(_http(rec["url"]))
        data = (CACHE / "raw" / rec["file"]).read_bytes()
        if row is None or rec["file"] in seen or data[:5] != b"%PDF-":
            continue
        seen.add(rec["file"])
        listing = memo.find_memos(unicodedata.normalize("NFC", row["title"]))
        if not listing or key_day[(listing[0].key, row["date"])] > 1:
            continue
        pages = ocr.ocr_pdf(data, fp)["pages"]
        text = canon.display(ocr.text(pages))
        ir = compile_notice(text, {})
        conf = word_conf(text, pages)
        f = ir["fields"].get("memo_no")
        if not f or conf is None:
            continue
        layer = {m.key for m in memo.find_memos(unicodedata.normalize(
            "NFC", "".join(p.get_text() for p in pymupdf.open(stream=data, filetype="pdf"))))}
        why = [r for r in invariants.accept(ir, text, conf=conf, text_layer_memos=layer or None)
               if r not in ("MEMO_LOW_OCR_CONFIDENCE", "MEMO_DISAGREES_WITH_LISTING")]
        if why:
            continue  # refused for another reason: the floor makes no difference to it
        lo, hi = f["span"]
        out.append((row["date"], f["value"], listing[0].key, min(conf[lo:hi])))
    return out


def table(rows, floors):
    out = []
    for t in floors:
        kept = [r for r in rows if r[3] >= t]
        wrong = sum(r[1] != r[2] for r in kept)
        out.append((t, len(kept), wrong, wilson(wrong, len(kept))[1]))
    return out


def main():
    rows = sorted(cases())
    cut = len(rows) - round(len(rows) * TEST_SHARE)
    dev, test = rows[:cut], rows[cut:]
    print(f"{len(rows)} Gazette PDFs with a listing memo that pass every other gate: dev {len(dev)}, test {len(test)}")
    print("dev:  floor  logged  wrong memo  wrong-rate upper 95%")
    for t, n, w, up in table(dev, FLOORS):
        print(f"      {t:>5}  {n:>6}  {w:>10}  {up:.3f}")
    safe = [t for t, n, w, _ in table(dev, FLOORS) if w == 0]
    if not safe:
        print("no floor lets zero wrong memos through on dev")
        return
    floor = min(safe)
    t, n, w, up = table(test, [floor])[0]
    print(f"chosen on dev: {floor}.  test, counted once: {n} of {len(test)} logged, {w} wrong memo "
          f"(upper 95% {up:.3f})")
    wrong_conf = collections.Counter(round(r[3]) for r in rows if r[1] != r[2])
    print("confidence of every wrong memo (all rows):", dict(sorted(wrong_conf.items())))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
