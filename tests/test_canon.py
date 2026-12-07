"""python -m unittest discover -s tests"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pymupdf  # noqa: E402

from normalize import canon, ocr  # noqa: E402

GOLDEN = json.loads((Path(__file__).parent / "golden" / "canon.json").read_text(encoding="utf-8"))


class CanonTest(unittest.TestCase):
    def test_golden_vectors(self):
        self.assertGreaterEqual(len(GOLDEN), 30)
        for v in GOLDEN:
            with self.subTest(v["name"]):
                self.assertEqual(canon.display(v["input"]), v["display"])
                self.assertEqual(canon.match(v["input"]), v["match"])
                self.assertEqual(canon.sha256(v["display"]), v["display_sha256"])
                self.assertEqual(canon.sha256(v["match"]), v["match_sha256"])

    def test_idempotent(self):
        for v in GOLDEN:
            with self.subTest(v["name"]):
                self.assertEqual(canon.display(v["display"]), v["display"])
                self.assertEqual(canon.match(v["match"]), v["match"])


class OcrTextTest(unittest.TestCase):
    def test_one_paragraph_per_line(self):
        w = lambda t, b, p, ln: {"text": t, "conf": 90.0, "line": [b, p, ln], "box": [0, 0, 1, 1]}  # noqa: E731
        pages = [[w("a", 1, 1, 1), w("b", 1, 1, 1), w("c", 1, 1, 2), w("d", 1, 2, 1), w("e", 2, 1, 1)], [w("f", 1, 1, 1)]]
        self.assertEqual(ocr.text(pages), "a b c\nd\ne\nf")

    def test_drop_noise(self):
        # Lines seen in the cached corpus. Kept: one-word headings Tesseract scores 0, real English, digits,
        # a signatory line. Dropped: watermark and seal specks.
        lines = [("প্রজ্ঞাপন", 0.0), ("OF", 41.0), ("৫-১১-২০২৪", 30.0), ("মো. শফিকুল ইসলাম", 96.0),
                 ("(J)", 14.0), ("@", 84.2), ("| ®", 61.0), ("A.", 47.0), ("(©)", 58.0)]
        words = [{"text": t, "conf": c, "line": [1, 1, n], "box": [0, 0, 1, 1]}
                 for n, (line, c) in enumerate(lines) for t in line.split()]
        kept = ocr.drop_noise([words])[0]
        self.assertEqual(ocr.text([kept]).split("\n"), ["প্রজ্ঞাপন OF ৫-১১-২০২৪ মো. শফিকুল ইসলাম"])
        self.assertEqual({w["line"][2] for w in kept}, {0, 1, 2, 3})
        self.assertTrue(all(w in words for w in kept))  # whole words with their confidences, never re-built
        # A speck sharing a line with real words stays: the filter never cuts a line.
        mixed = [{"text": t, "conf": 50.0, "line": [1, 1, 1], "box": [0, 0, 1, 1]} for t in ("(J)", "সচিব")]
        self.assertEqual(ocr.drop_noise([mixed]), [mixed])

    def test_fix_digits(self):
        w = lambda t: {"text": t, "conf": 70.0, "line": [1, 1, 1], "box": [0, 0, 1, 1]}  # noqa: E731
        cases = {"8৮.০০.০০০০.০০০.০০৪.৩৭.০০০৯.২৫.৩২": "৪৮.০০.০০০০.০০০.০০৪.৩৭.০০০৯.২৫.৩২",  # cached OCR
                 "8৬.০০.০০০০.০৬৪.৩২.২৩৬.১৮-৪৯১-": "৪৬.০০.০০০০.০৬৪.৩২.২৩৬.১৮-৪৯১-",
                 "(8৫)": "(৪৫)", "1980": "1980", "8-00": "8-00", "RAB-8": "RAB-8", "৮৮": "৮৮"}
        out = ocr.fix_digits([[w(t) for t in cases]])[0]
        self.assertEqual([x["text"] for x in out], list(cases.values()))
        self.assertTrue(all(x["conf"] == 70.0 for x in out))
        speck, memo = {**w("@"), "line": [1, 1, 2]}, w("8০")
        self.assertEqual(ocr.clean([[memo, speck]]), [[{**memo, "text": "৪০"}]])  # both corrections, in order


@unittest.skipUnless(Path(ocr.TESSERACT).exists() and all(
    (ocr.MODELS / f"{lang}.traineddata").exists() for lang in ocr.MODEL_SHA256), "Tesseract or pinned models missing")
class OcrEngineTest(unittest.TestCase):
    def test_reads_and_repeats(self):
        doc = pymupdf.open()
        doc.new_page().insert_text((72, 100), "Memo No. 05.00.0000.147.11.014.25-06 dated 06 January 2026", fontsize=14)
        png = doc[0].get_pixmap(dpi=ocr.DPI, colorspace=pymupdf.csGRAY).tobytes("png")
        first = ocr.ocr_png(png)
        self.assertIn("05.00.0000.147.11.014.25-06", [w["text"] for w in first])
        self.assertEqual(ocr.ocr_png(png), first)
        self.assertEqual(len(ocr.fingerprint()), 16)


if __name__ == "__main__":
    unittest.main()
