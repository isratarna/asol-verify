"""OCR of rendered PDF pages: the source of canonical notice text (plan §4.7).

Text layers in the Phase 0 corpus never yield correct Bangla (docs/phase0-survey.md), so every page is
rendered and read by Tesseract with pinned models. Output depends on the exact renderer, engine and model
bytes, so all of them go into a fingerprint; the cached OCR output, stamped with that fingerprint, is the
evidence a leaf is built from (V8: a rebuild reuses the cache rather than re-running OCR elsewhere).

    python -I src/normalize/ocr.py fetch-models     # download the pinned models into models/tessdata
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "cache" / "ocr"
MODELS = ROOT / "models" / "tessdata"
TESSERACT = (os.environ.get("ASOL_TESSERACT") or shutil.which("tesseract")
             or r"C:\Program Files\Tesseract-OCR\tesseract.exe")

# tessdata_best tag 4.1.0: the LSTM models; hashes pin the exact bytes.
MODEL_URL = "https://github.com/tesseract-ocr/tessdata_best/raw/4.1.0/{}.traineddata"
MODEL_SHA256 = {
    "ben": "1cd0129288d1f74f6661c35e638e487bd146a66bb732ecd9e011e48dcb0df623",
    "eng": "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba",
}
LANG = "ben+eng"
DPI = 300
PSM = "3"
ENV = {**os.environ, "OMP_THREAD_LIMIT": "1"}  # multithreaded LSTM can reorder float sums
# Version of clean() (drop_noise, then fix_digits). Bump on any change: it changes canonical text, and the
# cache (raw OCR) does not record it. 1: drop_noise. 2: adds fix_digits.
NOISE_FILTER = 2
# A run of digits and memo punctuation holding at least one Latin and one Bangla digit.
_MIXED = re.compile(r"(?=[0-9০-৯.\-/]*[0-9])(?=[0-9০-৯.\-/]*[০-৯])[0-9০-৯][0-9০-৯.\-/]+")
# A Bangla letter, a digit in either script, or two Latin letters in a row. Not confidence: Tesseract scores
# real one-word headings such as "প্রজ্ঞাপন" at 0. Not 3 Latin letters: "OF" on its own line is real English.
_CONTENT = re.compile("[অ-হৎড়-ৡ]|[0-9০-৯]|[A-Za-z]{2}")


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch_models():
    MODELS.mkdir(parents=True, exist_ok=True)
    for lang, want in MODEL_SHA256.items():
        path = MODELS / f"{lang}.traineddata"
        if path.exists() and _sha256(path) == want:
            continue
        data = urllib.request.urlopen(MODEL_URL.format(lang), timeout=120).read()
        if hashlib.sha256(data).hexdigest() != want:
            raise RuntimeError(f"{lang}.traineddata: hash mismatch, not saved")
        path.write_bytes(data)


def fingerprint():
    """Everything that can change OCR output, hashed. Cached results are keyed by it."""
    for lang, want in MODEL_SHA256.items():
        if _sha256(MODELS / f"{lang}.traineddata") != want:
            raise RuntimeError(f"{lang}.traineddata missing or changed: run fetch-models")
    version = subprocess.run([TESSERACT, "--version"], capture_output=True, text=True, check=True).stdout
    parts = {"tesseract": version.splitlines()[:2], "mupdf": list(pymupdf.version[:2]),
             "models": MODEL_SHA256, "lang": LANG, "dpi": DPI, "psm": PSM}
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def ocr_png(png):
    """One page image -> words: {"text", "conf", "line": [block, par, line], "box": [l, t, w, h]}."""
    out = subprocess.run([TESSERACT, "stdin", "stdout", "--tessdata-dir", str(MODELS), "-l", LANG,
                          "--psm", PSM, "-c", "tessedit_create_tsv=1"],  # the "tsv" config file lives in the
                         input=png, capture_output=True, env=ENV, check=True)  # system tessdata, not ours
    rows = out.stdout.decode("utf-8").splitlines()
    if not rows or not rows[0].startswith("level	"):  # plain text instead of TSV would read as an empty page
        raise RuntimeError(f"Tesseract did not return TSV: {out.stderr[:200]!r}")
    words = []
    for row in rows[1:]:
        f = row.split("\t", 11)
        if len(f) == 12 and f[0] == "5" and f[11].strip():
            words.append({"text": f[11], "conf": round(float(f[10]), 1),
                          "line": [int(f[2]), int(f[3]), int(f[4])], "box": [int(v) for v in f[6:10]]})
    return words


def ocr_pdf(data, fp=None, cache=True, max_pages=None):
    """PDF bytes -> {"fingerprint", "pages": [[word, ...], ...]}, cached by content hash and fingerprint.

    Uploads pass cache=False (a user's file is never stored) and a max_pages limit."""
    fp = fp or fingerprint()
    path = CACHE / f"{hashlib.sha256(data).hexdigest()}.{fp}.json"
    if cache and path.exists():
        result = json.loads(path.read_text(encoding="utf-8"))
    else:
        doc = pymupdf.open(stream=data, filetype="pdf")
        if max_pages is not None and doc.page_count > max_pages:
            raise ValueError(f"more than {max_pages} pages")
        pages = [ocr_png(p.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY).tobytes("png")) for p in doc]
        result = {"fingerprint": fp, "pages": pages}
        if cache:  # the cache keeps raw OCR: it is the evidence, and the filter can change without re-running OCR
            CACHE.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return {**result, "noise_filter": NOISE_FILTER, "pages": clean(result["pages"])}


def clean(pages):
    """Every correction applied to raw OCR words, in order. Callers that OCR an image themselves use this too."""
    return fix_digits(drop_noise(pages))


def fix_digits(pages):
    """Tesseract reads the Bangla digit ৪ as a Latin "8" ("৪৮.০০" -> "8৮.০০"): 52 of 68 memo misses on the
    Gazette sample. Inside a run that also holds a Bangla digit, a Latin 8 becomes ৪; runs without one (English
    numbers) are left alone. Words are edited in place, so their count and confidences do not change."""
    fix = lambda m: m.group().replace("8", "৪")  # noqa: E731
    return [[{**w, "text": _MIXED.sub(fix, w["text"])} for w in words] for words in pages]


def drop_noise(pages):
    """Drop whole OCR lines with no content character (_CONTENT): specks from seals, stamps, signatures and
    scanner watermarks, read as "(J)", "@", "|", "®". A line is kept or dropped whole, so a real word is never
    cut from its line, and words and their confidences stay paired.
    shortcut: seal and signature marks that OCR reads as Bangla letters or digits, or that share a line with
    real words, stay; removing those needs image-level detection of the marks."""
    out = []
    for words in pages:
        keep = {tuple(w["line"]) for w in words if _CONTENT.search(w["text"])}
        out.append([w for w in words if tuple(w["line"]) in keep])
    return out


def text(pages):
    """Words -> plain text: words of a line joined by spaces, one Tesseract paragraph per line."""
    out = []
    for words in pages:
        para, prev = [], None
        for w in words:
            if prev is not None and w["line"][:2] != prev:
                out.append(" ".join(para))
                para = []
            para.append(w["text"])
            prev = w["line"][:2]
        if para:
            out.append(" ".join(para))
    return "\n".join(out)


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch-models"]:
        fetch_models()
        print(fingerprint())
    else:
        sys.exit(__doc__)
