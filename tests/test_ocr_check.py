"""python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from normalize.ocr_check import wilson  # noqa: E402


class WilsonTest(unittest.TestCase):
    def test_twelve_of_sixteen(self):  # the Phase 1 memo figure: anywhere from about half to nine in ten
        lo, hi = wilson(12, 16)
        self.assertAlmostEqual(lo, 0.505, places=3)
        self.assertAlmostEqual(hi, 0.898, places=3)

    def test_edges(self):
        self.assertEqual(wilson(0, 0), (0.0, 1.0))
        self.assertEqual(wilson(5, 5)[1], 1.0)
        self.assertEqual(wilson(0, 5)[0], 0.0)


if __name__ == "__main__":
    unittest.main()
