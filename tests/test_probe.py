"""python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pymupdf  # noqa: E402

from normalize.probe import bucket, probe  # noqa: E402


class BucketTest(unittest.TestCase):
    def test_unicode_bangla(self):
        self.assertEqual(bucket("গণপ্রজাতন্ত্রী বাংলাদেশ সরকার জনপ্রশাসন মন্ত্রণালয় প্রজ্ঞাপন স্মারক নং ০৫.০০.০০০০"), "unicode")

    def test_legacy_bijoy(self):
        # "গণপ্রজাতন্ত্রী বাংলাদেশ সরকার জনপ্রশাসন মন্ত্রণালয়" as typed in a Bijoy font
        self.assertEqual(bucket("MYcÖRvZš¿x evsjv‡`k miKvi RbcÖkvmb gš¿Yvjq cÖÁvcb ¯§viK bs"), "legacy")

    def test_english(self):
        self.assertEqual(bucket("Government of the People's Republic of Bangladesh, National Board of Revenue"), "english")

    def test_unreadable(self):
        self.assertEqual(bucket("" * 20), "unreadable")

    def test_scanned_when_too_little_text(self):
        self.assertEqual(bucket("Page 1", pages=1), "scanned")


class ProbeTest(unittest.TestCase):
    def test_text_pdf_and_image_only_pdf(self):
        doc = pymupdf.open()
        doc.new_page().insert_text((72, 72), "Public notice from the National Board of Revenue " * 3)
        self.assertEqual(probe(doc.tobytes())["bucket"], "english")

        pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 50, 50), False)
        scan = pymupdf.open()
        scan.new_page().insert_image(pymupdf.Rect(0, 0, 200, 200), pixmap=pix)
        self.assertEqual(probe(scan.tobytes())["bucket"], "scanned")

        scan.new_page().insert_text((72, 72), "q(rfitr{ s <trr[FFrI qlfuE " * 3, render_mode=3)
        self.assertEqual(probe(scan.tobytes())["bucket"], "ocr-layer")

    def test_non_pdf(self):
        self.assertEqual(probe(b"<!DOCTYPE html><html>")["bucket"], "not-a-file")
        self.assertEqual(probe(b"\xff\xd8\xff\xe0rest")["bucket"], "image")


if __name__ == "__main__":
    unittest.main()
