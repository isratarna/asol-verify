"""How far can OCR be trusted for the identity fields? Ground truth is the Gazette index (HTML, not OCR).

For every cached Gazette PDF listed in data/fixtures/gazette_index.jsonl, compare the memo number in the
index title with the memo numbers found by OCR and by the PDF text layer, and look for the index date among
the dates OCR finds. Also counts OCR memo hits across the whole cache.

    python -I src/normalize/ocr_check.py
"""
import collections
import json
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # runs under -I

import pymupdf

from src.compiler import dates, memo
from src.normalize import ocr
from src.normalize.probe import probe

ROOT = ocr.ROOT
RAW = ROOT / "data" / "cache" / "raw"
MIXED = re.compile(r"(?=[0-9০-৯.\-/]*[0-9])(?=[0-9০-৯.\-/]*[০-৯])[0-9০-৯][0-9০-৯.\-/]+")


def keys(text):
    return {m.key for m in memo.find_memos(unicodedata.normalize("NFC", text))}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fp = ocr.fingerprint()
    files = {}
    for line in (ROOT / "data" / "cache" / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["kind"] == "attachment" and r.get("file") and (RAW / r["file"]).read_bytes()[:5] == b"%PDF-":
            files[r["url"].replace("https://", "http://")] = r["file"]
    index = {}
    for line in (ROOT / "data" / "fixtures" / "gazette_index.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        index[r["pdf"].replace("https://", "http://")] = r

    def run(sha):
        data = (RAW / sha).read_bytes()
        return sha, ocr.text(ocr.ocr_pdf(data, fp)["pages"]), "".join(p.get_text() for p in pymupdf.open(stream=data))

    with ThreadPoolExecutor(8) as pool:
        texts = {sha: (o, t) for sha, o, t in pool.map(run, sorted(set(files.values())))}

    c = collections.Counter()
    misses = []
    for url, r in index.items():
        truth = keys(r["title"])
        if url not in files or not truth:
            continue
        o, t = texts[files[url]]
        c["gazette PDFs with a memo in the index"] += 1
        c["memo found by OCR"] += bool(truth & keys(o))
        c["memo found in text layer"] += bool(truth & keys(t))
        # The index date is the Gazette's publication date, which its masthead prints; the notice's own date
        # (its dual Bangla/English date) can be earlier.
        published, own = date.fromisoformat(r["date"]), dates.notice_date(unicodedata.normalize("NFC", o))
        c["index (publication) date among OCR dates"] += published in {d for *_, d in dates.find_dates(o)}
        c["notice date read (dual date, calendars agree)"] += own is not None
        c["  ...and it differs from the publication date"] += own is not None and own != published
        if not truth & keys(o):
            misses.append((files[url][:10], sorted(truth)[0], sorted(keys(o))[:3]))

    buckets, flags, latin = collections.Counter(), collections.Counter(), collections.Counter()
    for sha in set(files.values()):
        found = dates.red_flags(unicodedata.normalize("NFC", texts[sha][0]))
        flags["documents"] += 1
        flags.update(set(found))
    for url, sha in files.items():
        o, t = texts[sha]
        b = probe((RAW / sha).read_bytes())["bucket"]
        buckets[b, "n"] += 1
        buckets[b, "ocr memo"] += bool(keys(o))
        buckets[b, "text-layer memo"] += bool(keys(t))
        runs = MIXED.findall(o)
        buckets[b, "mixed-script digit runs"] += len(runs)
        latin.update(ch for run in runs for ch in run if ch in "0123456789")

    print(f"OCR fingerprint {fp}\n")
    print("Gazette ground truth (index title and date vs the PDF):")
    for k, v in c.items():
        print(f"  {k}: {v}")
    print("  OCR memo misses (file, truth, OCR memos):")
    for m in misses:
        print(f"    {m}")
    print(f"\nDate red flags on these genuine notices (OCR text, documents): {dict(flags)}")
    print("\nAll cached PDFs, by probe bucket: documents with at least one parsed memo number")
    print("| bucket | n | OCR | text layer | mixed-script digit runs in OCR |\n|---|---|---|---|---|")
    for b in sorted({b for b, _ in buckets}):
        print(f"| {b} | {buckets[b, 'n']} | {buckets[b, 'ocr memo']} | {buckets[b, 'text-layer memo']} | "
              f"{buckets[b, 'mixed-script digit runs']} |")
    print(f"\nLatin digits inside mixed-script runs, most frequent first: {latin.most_common()}")


if __name__ == "__main__":
    main()
