"""Demo rehearsal (plan §9.1 script, §9.4 fail-safe): make every demo input from the dev log and check its verdict.

    python -I src/demo/rehearse.py      # writes data/cache/demo/ (gitignored); exit status 1 if a beat fails

  not-found.png    a recreated fake from a monitored office: MoPA letterhead, an invented memo, a date inside
                   MoPA's coverage                                            -> NOT FOUND
  altered.png      a real notice with one number changed in place            -> ALTERED, naming the words
  not-current.pdf  a real notice that a later notice amended or cancelled    -> NOT CURRENT, naming the later one
  receipt.png/.txt a portable QR receipt to print                             -> all six steps offline with no
                   cached checkpoint; the same receipt with one byte changed  -> refused

No network. Every image made here is stamped "DEMO COPY — FAKE" (plan §5.6). Only dev-split notices are used, so
the test split stays unseen (§6.4).
"""
import json
import random
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

import pymupdf  # noqa: E402
import segno  # noqa: E402

from src.bench import asolbench  # noqa: E402
from src.compiler import dates  # noqa: E402
from src.ingest import CACHE, COSIGNED, DB, PINS  # noqa: E402
from src.issuer.stamp import stamp  # noqa: E402
from src.ledger import qr  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.match import matcher as m  # noqa: E402
from src.normalize import canon, ocr  # noqa: E402

OUT = CACHE / "demo"
FONTS = Path("C:/Windows/Fonts")  # shortcut: Nirmala UI on Windows; point at a Noto Bengali file elsewhere
WATERMARK = "DEMO COPY — FAKE"
FAKE_BODY = "সপ্তাহে দুই দিন বাসা থেকে অফিস করার সুযোগ থাকবে বলে জানানো যাচ্ছে।"
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
TRIES = 12  # tampered notices to try for the ALTERED beat (AsolBench dev: about half are caught)


def render(text):
    """A synthetic notice as a PNG, stamped with the watermark."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    html = "<div style='font-family: bn; font-size: 14pt; line-height: 1.6'>" + "<br>".join(text.split("\n")) + "</div>"
    page.insert_htmlbox(pymupdf.Rect(60, 80, 540, 500), html, archive=pymupdf.Archive(str(FONTS)),
                        css="@font-face {font-family: bn; src: url(Nirmala.ttc);}")
    page.insert_text((150, 700), WATERMARK, fontsize=36, color=(0.8, 0, 0))
    return page.get_pixmap(dpi=200).tobytes("png")


def fake_text(store):
    """The work-from-home circular kind of fake (plan G1), dated three days before MoPA's coverage ends."""
    d = date.fromisoformat(store.coverage("mopa")["covered_to"]) - timedelta(days=3)
    bd, bm, by = dates.gregorian_to_bangla(d)
    dual = f"{bd} {dates.BN_MONTHS[bm][0]} {by}/{d.day:02d} {dates.EN_MONTHS[d.month][0]} {d.year}".translate(BN)
    return "\n".join(["গণপ্রজাতন্ত্রী বাংলাদেশ সরকার", "জনপ্রশাসন মন্ত্রণালয়", "পরিপত্র",
                      f"নম্বর: ০৫.০০.০০০০.১৪৭.১১.০৯৯.২৬.৯৯ তারিখ: {dual}", FAKE_BODY])


def scan(pix):
    """What the offline verifier's QR reader (jsQR, run by Node) reads from an RGBA pixmap; None if nothing."""
    import subprocess
    import tempfile
    jsqr = ROOT / "src" / "verifier-pwa" / "node_modules" / "jsqr"
    with tempfile.TemporaryDirectory() as d:
        raw = Path(d) / "page.rgba"
        raw.write_bytes(pix.samples)
        js = (f"const q=require({json.dumps(str(jsqr))});const b=require('fs').readFileSync({json.dumps(str(raw))});"
              f"const c=q(new Uint8ClampedArray(b),{pix.width},{pix.height});process.stdout.write(c?c.data:'')")
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120).stdout
    return out or None


def beat(name, ok, detail):
    print(f"{'✓' if ok else '✗'} {name}: {detail}")
    return ok


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    store = Store(str(DB))
    OUT.mkdir(exist_ok=True)
    rows = store.current()
    parts = asolbench.split(rows)
    dev = [r for r in rows if parts.get(r["notice_id"]) == "dev"]
    results = []

    png = render(fake_text(store))
    (OUT / "not-found.png").write_bytes(png)
    r = m.check_image(store, png)
    results.append(beat("NOT FOUND", r["verdict"] == m.NOT_FOUND, f"{r['verdict']} ({r['reason']}) not-found.png"))

    rng, got = random.Random(0), None
    for row in sorted(dev, key=lambda r: (r["issuer_code"] != "mopa", rng.random()))[:TRIES]:
        data = (CACHE / "raw" / row["raw_sha256"]).read_bytes()
        words = [w for w in ocr.ocr_pdf(data, ocr.fingerprint())["pages"][0]  # a date or an amount, not "১১."
                 if sum(c.isdigit() for c in w["text"]) >= 2 and not w["text"].endswith((".", "।"))]
        word = asolbench.target_word(words, rng)
        if word is None:
            continue
        pix = pymupdf.open(stream=data, filetype="pdf")[0].get_pixmap(dpi=ocr.DPI, colorspace=pymupdf.csGRAY)
        image = asolbench.tamper(pix, word).tobytes("png")
        r = m.check_image(store, image)
        old, new = canon.match(word["text"]), canon.match(asolbench.bump(word["text"]))
        if r["verdict"] == m.ALTERED and any(old in d["official"] and new in d["shown"] for d in r["diff"]):
            (OUT / "altered.png").write_bytes(image)
            got = f"{old} → {new} in {row['memo_no']} ({row['issuer_code']}) altered.png"
            break
    results.append(beat("ALTERED", got is not None, got or f"none of {TRIES} tampered notices gave ALTERED"))

    old = next((r for r in dev if r["status_reason"]), None)
    if old is None:
        results.append(beat("NOT CURRENT", False, "no amended or cancelled notice in dev"))
    else:
        shutil.copyfile(CACHE / "raw" / old["raw_sha256"], OUT / "not-current.pdf")
        r = m.check_pdf(store, (OUT / "not-current.pdf").read_bytes())
        results.append(beat("NOT CURRENT", r["verdict"] == m.NOT_CURRENT,
                            f"{r['verdict']}, {old['status_reason'].split('/')[0]}… not-current.pdf"))

    pins = json.loads(PINS.read_text(encoding="utf-8"))
    cosigned = COSIGNED.read_text(encoding="utf-8") if COSIGNED.exists() else ""
    current = next(r for r in dev if not r["status_reason"])
    try:
        payload = qr.pack(current["leaf"], current["log_index"], store.size(),
                          store.inclusion_proof(current["log_index"]), store.root(), cosigned)
    except (ValueError, IndexError) as e:
        results.append(beat("QR", False, f"no portable receipt ({e}): run src/ingest.py publish"))
    else:
        (OUT / "receipt.txt").write_text(payload, encoding="utf-8")
        segno.make(payload, error="m", mode="alphanumeric").save(OUT / "receipt.png", scale=8, border=4)
        fields, trace = qr.verify(payload, [], pins["log_vkeys"], pins["witness_vkeys"], pins["quorum"])
        raw = bytearray(qr.b45decode(payload))
        raw[len(raw) // 2] ^= 1
        refused, _ = qr.verify(qr.b45encode(bytes(raw)), [], pins["log_vkeys"], pins["witness_vkeys"], pins["quorum"])
        results.append(beat("QR", fields is not None and refused is None,
                            f"{len(trace)} steps, '{trace[-1][2]}'; one byte changed: "
                            f"{'refused' if refused is None else 'ACCEPTED'}; receipt.png"))
        stamped = stamp((CACHE / "raw" / current["raw_sha256"]).read_bytes(), payload)
        (OUT / "stamped.pdf").write_bytes(stamped)
        read = scan(pymupdf.open(stream=stamped, filetype="pdf")[0].get_pixmap(dpi=150, alpha=True))
        results.append(beat("STAMPED PDF", read == payload, "page 1 at 150 dpi scans back to the receipt (jsQR); "
                            "stamped.pdf" if read == payload else f"jsQR read {read[:20] if read else 'nothing'}"))

    print(f"\n{sum(results)} of {len(results)} beats ready in {OUT.relative_to(ROOT)}")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
