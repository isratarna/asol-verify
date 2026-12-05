"""Classify cached notice attachments by text format: the Phase 0 format-mix survey (plan §1.4, §14).

    python -I src/normalize/probe.py            # markdown report on data/cache/manifest.jsonl

Buckets: unicode (Bangla Unicode text layer), legacy (Bangla typed in an ASCII-mapped font such as
Bijoy: extracts as Latin gibberish), english, scanned (no usable text layer), unreadable (text layer
present but neither Bangla nor Latin), ocr-layer (scan with an invisible OCR text layer), image (JPEG/PNG attachment), not-a-file (HTML or error page).
"""
import collections
import json
import re
import sys
from pathlib import Path

import pymupdf

CACHE = Path(__file__).resolve().parents[2] / "data" / "cache"

BANGLA = re.compile(r"[ঀ-৿]")
LATIN = re.compile(r"[A-Za-z]")
# ASCII-mapped Bangla fonts put glyphs in Latin-1 / cp1252 symbol slots (‡ for ে, ˆ for ৈ, ...), so their
# extracted text is Latin peppered with these. Real English text has almost none.
LEGACY_MARK = re.compile(r"[\u0080-˿†-‰]")
NEUTRAL = re.compile(r"[0-9\x21-\x2F\x3A-\x40\x5B-\x60\x7B-\x7E‐-‟।॥]")
# A pre-base vowel sign (ি ে ৈ) must follow a consonant in logical order; one that doesn't means the PDF
# text came out in visual order, which breaks matching unless the normaliser reorders it.
MISORDERED = re.compile(r"(?<![ক-হ়ৎড়-য়])[িেৈ]")
PREBASE = re.compile(r"[িেৈ]")
MIN_CHARS_PER_PAGE = 30


def bucket(text, pages=1):
    chars = re.sub(r"\s", "", text)
    if len(chars) < MIN_CHARS_PER_PAGE * pages:
        return "scanned"
    bn, la, mark = (len(r.findall(chars)) for r in (BANGLA, LATIN, LEGACY_MARK))
    other = len(chars) - bn - la - mark - len(NEUTRAL.findall(chars))
    if other > bn + la + mark:
        return "unreadable"
    if bn >= la:
        return "unicode"
    return "legacy" if mark > 0.05 * (la + mark) else "english"


def probe_pdf(data):
    doc = pymupdf.open(stream=data, filetype="pdf")
    text = "".join(p.get_text() for p in doc)
    fonts = sorted({re.sub(r"^[A-Z]{6}\+", "", f[3]) for p in doc for f in p.get_fonts()})
    pre = len(PREBASE.findall(text))
    # Text drawn invisibly (render mode 3) is a scanner's OCR layer over a page image: often English OCR
    # run on Bangla, so it is a scan with untrusted text, not a born-digital document.
    spans = [s for p in doc for s in p.get_texttrace()]
    invisible = sum(len(s["chars"]) for s in spans if s["type"] == 3)
    ocr_layer = invisible > sum(len(s["chars"]) for s in spans) - invisible
    return {"bucket": "ocr-layer" if ocr_layer else bucket(text, doc.page_count),
            "pages": doc.page_count, "fonts": fonts,
            "misordered": round(len(MISORDERED.findall(text)) / pre, 2) if pre else None,
            "sample": " ".join(text.split())[:120]}


def probe(data):
    if data.startswith(b"%PDF"):
        try:
            return probe_pdf(data)
        except Exception as e:
            return {"bucket": "not-a-file", "error": f"{type(e).__name__}: {e}"}
    if data.startswith((b"\xff\xd8", b"\x89PNG")):
        return {"bucket": "image"}
    return {"bucket": "not-a-file"}


def report(cache=CACHE):
    recs = {}
    for line in (cache / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["kind"] == "attachment" and r.get("file"):
            recs[r["url"]] = r
    order = ["unicode", "legacy", "english", "scanned", "ocr-layer", "unreadable", "image", "not-a-file"]
    table = collections.defaultdict(collections.Counter)
    fonts = collections.defaultdict(collections.Counter)
    misordered, samples = [], []
    for r in recs.values():
        p = probe((cache / "raw" / r["file"]).read_bytes())
        table[r["office"]][p["bucket"]] += 1
        for name in p.get("fonts", []):
            fonts[p["bucket"]][name] += 1
        if p.get("misordered") is not None:
            misordered.append(p["misordered"])
        if p["bucket"] in ("legacy", "unreadable", "english"):
            samples.append((r["office"], p["bucket"], r["url"], p.get("sample", "")))

    out = ["| Office | n | " + " | ".join(order) + " |", "|---|---|" + "---|" * len(order)]
    total = collections.Counter()
    for office, c in sorted(table.items()):
        total += c
        out.append(f"| {office} | {sum(c.values())} | " + " | ".join(str(c[b]) for b in order) + " |")
    out.append(f"| **all** | {sum(total.values())} | " + " | ".join(str(total[b]) for b in order) + " |")
    out.append("\n**Fonts by bucket** (documents using each font)\n")
    for b in order:
        if fonts[b]:
            out.append(f"- {b}: " + ", ".join(f"{n} ({k})" for n, k in fonts[b].most_common(15)))
    if misordered:
        bad = sum(m > 0.2 for m in misordered)
        out.append(f"\n**Visual-order extraction:** {bad} of {len(misordered)} documents with Bangla vowel signs "
                   "have > 20% pre-base signs out of logical order.")
    out.append("\n**Samples needing a human look**\n")
    out += [f"- {o} / {b}: {u}\n  `{s}`" for o, b, u, s in samples[:25]]
    return "\n".join(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(report())
