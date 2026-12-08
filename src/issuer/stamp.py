"""QR stamp (plan §4 component 13, issuer console, first step): a logged notice's PDF with its receipt under page 1.

    python -I src/issuer/stamp.py <version id> <out.pdf>     # portable receipt; needs a cosigned checkpoint

Page 1 is redrawn on a taller page and the QR goes in the new strip below it, so it covers nothing. A caption says
Asol added it, so a stamped copy never passes for the office's own mark. Other pages are copied as they are.
Not built: issuer keys (ISSUER-STAMPED), which need an office in a pilot.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

import pymupdf  # noqa: E402
import segno  # noqa: E402

SIZE = 130  # points, about 46 mm: QR version 17-20 at 8 px per module still scans from a printed A4 page
EMBEDDED = "asol-receipt.txt"  # the receipt as text too, so a server with no QR decoder can verify a stamped PDF
CAPTION = "Asol receipt, added by Asol, not by the office. Scan with the Asol verifier."


def stamp(pdf, payload):
    """pdf bytes + base45 receipt -> stamped pdf bytes (page 1 only)."""
    import io
    png = io.BytesIO()
    segno.make(payload, error="m", mode="alphanumeric").save(png, kind="png", scale=8, border=2)
    src = pymupdf.open(stream=pdf, filetype="pdf")
    w, h = src[0].rect.width, src[0].rect.height
    out = pymupdf.open()
    page = out.new_page(width=w, height=h + SIZE + 40)  # a strip below the notice: the stamp covers nothing
    page.show_pdf_page(pymupdf.Rect(0, 0, w, h), src, 0)
    box = pymupdf.Rect(w - SIZE - 24, h + 8, w - 24, h + 8 + SIZE)
    page.insert_image(box, stream=png.getvalue())
    page.insert_textbox(pymupdf.Rect(24, box.y0, box.x0 - 12, box.y1), CAPTION, fontsize=9)
    out.insert_pdf(src, from_page=1)
    out.embfile_add(EMBEDDED, payload.encode("ascii"))
    return out.tobytes()


def receipt_of(pdf):
    """The receipt text a stamped PDF carries, or None. Untrusted until qr.verify checks it."""
    try:
        doc = pymupdf.open(stream=pdf, filetype="pdf")
        if EMBEDDED not in doc.embfile_names():
            return None
        data = doc.embfile_get(EMBEDDED)
    except Exception:  # MuPDF raises its own types for broken files; no receipt then
        return None
    return data.decode("ascii", "replace") if len(data) <= 2000 else None


if __name__ == "__main__":
    from src.ingest import CACHE, COSIGNED, DB
    from src.ledger import qr
    from src.ledger.store import Store
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    s = Store(str(DB))
    row = s.get(sys.argv[1])
    if row is None:
        sys.exit("no such version")
    payload = qr.pack(row["leaf"], row["log_index"], s.size(), s.inclusion_proof(row["log_index"]), s.root(),
                      COSIGNED.read_text(encoding="utf-8"))
    Path(sys.argv[2]).write_bytes(stamp((CACHE / "raw" / row["raw_sha256"]).read_bytes(), payload))
    print(f"wrote {sys.argv[2]}")
