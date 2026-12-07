"""How far can OCR be trusted for the identity fields? Ground truth is the Gazette index (HTML, not OCR).

For every cached Gazette PDF listed in data/fixtures/gazette_index.jsonl (except entries sharing memo and
publication date with another, which are reprints and batches), compare the memo number in the
index title with the memo numbers found by OCR and by the PDF text layer, and look for the index date among
the dates OCR finds. Also counts OCR memo hits across the whole cache.

    python -I src/normalize/ocr_check.py
"""
import collections
import json
import math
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


def wilson(k, n, z=1.96):
    """95% interval for a rate k/n: a point rate from a few dozen files is not quotable alone."""
    if not n:
        return 0.0, 1.0
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def keys(text):
    return {m.key for m in memo.find_memos(unicodedata.normalize("NFC", text))}


def scan_labels(path=ROOT / "data" / "fixtures" / "scan_labels.jsonl"):
    """Labels for scans (by hand, or by Claude where "by" says so), the last answer per file: {"file", "status", "memo", "date"}."""
    if not path.exists():
        return []
    last = {r["sha"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}
    return [{"file": sha, "status": r["status"], "memo": r["memo"], "date": r["date"], **({"by": r["by"]} if "by" in r else {})}
            for sha, r in last.items()]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fp = ocr.fingerprint()
    files = {}
    for line in (ROOT / "data" / "cache" / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["kind"] == "attachment" and r.get("file") and (RAW / r["file"]).read_bytes()[:5] == b"%PDF-":
            files[r["url"].replace("https://", "http://")] = r["file"]
    index, shared = {}, collections.Counter()
    for line in (ROOT / "data" / "fixtures" / "gazette_index.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        index[r["pdf"].replace("https://", "http://")] = r
        shared.update((k, r["date"]) for k in keys(r["title"]))
    # Entries whose memo and date are shared are reprint and batch pairs (fetched in full by gazette_index.py
    # shared); counting them would weight one notice twice. Defined by the index, so the figure reproduces.
    index = {u: r for u, r in index.items() if all(shared[k, r["date"]] == 1 for k in keys(r["title"]))}

    def run(sha):
        data = (RAW / sha).read_bytes()
        return sha, ocr.text(ocr.ocr_pdf(data, fp)["pages"]), "".join(p.get_text() for p in pymupdf.open(stream=data))

    with ThreadPoolExecutor(8) as pool:
        texts = {sha: (o, t) for sha, o, t in pool.map(run, sorted(set(files.values())))}
    bucket_of = {sha: probe((RAW / sha).read_bytes())["bucket"] for sha in texts}

    c, per_bucket = collections.Counter(), collections.Counter()
    misses = []
    for url, r in index.items():
        truth = keys(r["title"])
        if url not in files or not truth:
            continue
        o, t = texts[files[url]]
        c["gazette PDFs with a memo in the index"] += 1
        c["memo found by OCR"] += bool(truth & keys(o))
        per_bucket[bucket_of[files[url]], "n"] += 1
        per_bucket[bucket_of[files[url]], "ocr"] += bool(truth & keys(o))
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
        b = bucket_of[sha]
        buckets[b, "n"] += 1
        buckets[b, "ocr memo"] += bool(keys(o))
        buckets[b, "text-layer memo"] += bool(keys(t))
        runs = MIXED.findall(o)
        buckets[b, "mixed-script digit runs"] += len(runs)
        latin.update(ch for run in runs for ch in run if ch in "0123456789")

    print(f"OCR fingerprint {fp}\n")
    print("Gazette ground truth (index title and date vs the PDF):")
    n = c["gazette PDFs with a memo in the index"]
    for k, v in c.items():
        lo, hi = wilson(v, n)
        print(f"  {k}: {v}" + (f" of {n} ({v / n:.0%}, 95% CI {lo:.0%}-{hi:.0%})" if n and v != n else ""))
    print("  memo found by OCR, by probe bucket:")
    for b in sorted({b for b, _ in per_bucket}):
        k, m = per_bucket[b, "ocr"], per_bucket[b, "n"]
        lo, hi = wilson(k, m)
        print(f"    {b}: {k} of {m} (95% CI {lo:.0%}-{hi:.0%})")
    print("  OCR memo misses (file, truth, OCR memos):")
    for m in misses:
        print(f"    {m}")

    # Scans: no listing covers them, so the truth is labels (src/normalize/label_scans.py). Labels marked "by"
    # are Claude's reading; disagreements with OCR on handwritten serials are left for a human, so until those
    # are labelled these rates lean high.
    labelled = [r for r in scan_labels() if r["file"] in texts]
    ok = [r for r in labelled if r["status"] == "ok"]
    s = collections.Counter()
    for r in ok:
        o = unicodedata.normalize("NFC", texts[r["file"]][0])
        s["memo found by OCR"] += bool(keys(r["memo"]) & keys(o))
        if r["date"]:
            s["with a printed date"] += 1
            s["notice date read correctly"] += dates.notice_date(o) == date.fromisoformat(r["date"])
    print(f"\nScans: {len(labelled)} labelled ({sum('by' not in r for r in labelled)} by hand, the rest by Claude, "
          f"read from the page image), {len(ok)} with a memo number")
    for k, v, n in [("memo found by OCR", s["memo found by OCR"], len(ok)),
                    ("notice date read correctly", s["notice date read correctly"], s["with a printed date"])]:
        lo, hi = wilson(v, n)
        print(f"  {k}: {v} of {n}" + (f" ({v / n:.0%}, 95% CI {lo:.0%}-{hi:.0%})" if n else ""))
    print(f"\nDate red flags on these genuine notices (OCR text, documents): {dict(flags)}")
    print("\nAll cached PDFs, by probe bucket: documents with at least one parsed memo number")
    print("| bucket | n | OCR | text layer | mixed-script digit runs in OCR |\n|---|---|---|---|---|")
    for b in sorted({b for b, _ in buckets}):
        print(f"| {b} | {buckets[b, 'n']} | {buckets[b, 'ocr memo']} | {buckets[b, 'text-layer memo']} | "
              f"{buckets[b, 'mixed-script digit runs']} |")
    print(f"\nLatin digits inside mixed-script runs, most frequent first: {latin.most_common()}")


if __name__ == "__main__":
    main()
