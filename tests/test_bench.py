"""python -m unittest discover -s tests"""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pymupdf  # noqa: E402
from test_engine import NOTICE  # noqa: E402
from test_golden_images import FONTS  # noqa: E402
from test_matcher import store  # noqa: E402

from src.bench import asolbench as b  # noqa: E402
from src.match import matcher as m  # noqa: E402
from src.normalize import ocr  # noqa: E402


class BenchTest(unittest.TestCase):
    def test_bump_changes_one_digit_in_its_own_script(self):
        self.assertEqual(b.bump("১৪৩৩/০৯"), "১৪৩৩/০০")
        self.assertEqual(b.bump("2026"), "2027")
        self.assertIsNone(b.bump("তারিখ"))

    def test_region_kinds(self):
        d = lambda o, q, c=90.0: {"official": o, "shown": q, "confidence": c}  # noqa: E731
        self.assertEqual([b.region_kind(x, False) for x in (d("10", "12"), d("10", "12", 50.0), d("8),", "41 ,"),
                                                             d("48", "44"), d("নং", ""), d("", "এ-1"), d("ঢাকা", "ঢাকা।"))],
                         ["digits: same count, read >=80", "digits: same count, read <80", "digits: count differs",
                          "digits: 8 against 4 only", "deletion", "insertion (masthead, stamp)",
                          "words differ, read >=80"])

    def test_table_is_the_plan_row_with_counts(self):
        share = {"n": 1, "of": 4, "pct": 25.0}
        rep = {"part": "dev", "n": 4, "seed": 0, "commit": "abc", "summary": {
            k: share for k in ("false_verified", "false_red", "altered_recall", "abstention")}}
        self.assertEqual(b.table(rep).splitlines()[-1],
                         "| B3 Asol (dev, n = 4, seed 0, `abc`) | " + " | ".join(["1 / 4 (25.0%)"] * 4) + " |")

    def test_split_is_by_office_and_time(self):
        rows = [{"notice_id": f"{i}/{k}", "issuer_code": i, "issued_on": f"2026-{k:02d}-01"}
                for i in ("a", "b") for k in range(1, 11)]
        parts = b.split(rows, frozen=None)
        for i in ("a", "b"):
            self.assertEqual([parts[f"{i}/{k}"] for k in range(1, 11)], ["dev"] * 7 + ["test"] * 3)

    def test_frozen_split_keeps_parts_and_leaves_new_notices_out(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "split.json"
            f.write_text('{"parts": {"a/1": "test", "a/2": "dev"}}', encoding="utf-8")
            rows = [{"notice_id": n, "issuer_code": "a", "issued_on": "2026-01-01"} for n in ("a/1", "a/2", "a/3")]
            self.assertEqual(b.split(rows, frozen=f), {"a/1": "test", "a/2": "dev", "a/3": "new"})

    @unittest.skipUnless((FONTS / "Nirmala.ttc").exists() and Path(ocr.TESSERACT).exists(), "needs OCR and a font")
    def test_painted_tamper_reads_as_altered(self):
        doc = pymupdf.open()
        page = doc.new_page(width=595, height=842)
        page.insert_htmlbox(pymupdf.Rect(60, 80, 540, 500), "<div style='font-family: bn; font-size: 14pt'>"
                            + "<br>".join(NOTICE.split("\n")) + "</div>", archive=pymupdf.Archive(str(FONTS)),
                            css="@font-face {font-family: bn; src: url(Nirmala.ttc);}")
        pix = page.get_pixmap(dpi=ocr.DPI, colorspace=pymupdf.csGRAY)
        word = next(w for w in ocr.ocr_png(pix.tobytes("png")) if w["text"] == "২০২৬")
        r = m.check_image(store(NOTICE), b.degrade(b.tamper(pix, word)), today=date(2026, 12, 7))
        self.assertEqual(r["verdict"], m.ALTERED)


if __name__ == "__main__":
    unittest.main()
