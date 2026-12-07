"""python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pymupdf  # noqa: E402

from src.issuer.stamp import CAPTION, SIZE, stamp  # noqa: E402


class StampTest(unittest.TestCase):
    def test_stamp_goes_below_page_one_and_covers_nothing(self):
        doc = pymupdf.open()
        for n in range(2):
            doc.new_page(width=595, height=842).insert_text((72, 830), f"page {n + 1} bottom line")
        out = pymupdf.open(stream=stamp(doc.tobytes(), "ABC123"), filetype="pdf")
        self.assertEqual(len(out), 2)
        self.assertEqual((out[0].rect.height, out[1].rect.height), (842 + SIZE + 40, 842))
        text = out[0].get_text()
        self.assertIn("page 1 bottom line", text)  # the notice's own last line is still there, uncovered
        self.assertIn(CAPTION.split(",")[0], text)
        self.assertEqual(out[1].get_text().strip(), "page 2 bottom line")


if __name__ == "__main__":
    unittest.main()
