"""Golden path through OCR (plan §8.2 gate G2, §8.7 tests 2, 3 and 5) on rendered synthetic notices.

Every image is a synthetic notice stamped "DEMO COPY — FAKE" (plan §5.6: never an unwatermarked fake). Images
are made in memory and never written. Needs Tesseract and a Bangla font; about 10 s.

python -m unittest discover -s tests
"""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_engine import NOTICE  # noqa: E402
from test_matcher import OTHER, store  # noqa: E402

from src.demo.rehearse import FONTS, render  # noqa: E402
from src.match import matcher as m  # noqa: E402
from src.normalize import ocr  # noqa: E402

TODAY = date(2026, 12, 7)
FAKE_BODY = "সপ্তাহে দুই দিন বাসা থেকে অফিস করার সুযোগ থাকবে বলে জানানো যাচ্ছে।"


@unittest.skipUnless((FONTS / "Nirmala.ttc").exists() and Path(ocr.TESSERACT).exists(),
                     "needs Tesseract and a Bangla font")
class GoldenImageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = store(NOTICE, OTHER)

    def check(self, text):
        return m.check_image(self.s, render(text), today=TODAY)

    def test_genuine_copy_matches(self):
        self.assertEqual(self.check(NOTICE)["verdict"], m.MATCHES)

    def test_changed_date_is_altered_with_the_right_words(self):
        r = self.check(NOTICE.replace("১০ অক্টোবর", "১২ অক্টোবর"))
        self.assertEqual(r["verdict"], m.ALTERED)
        self.assertIn(("10", "12"), [(d["official"], d["shown"]) for d in r["diff"]])

    def test_changed_memo_is_altered(self):
        self.assertEqual(self.check(NOTICE.replace("২৫.০৬", "২৫.০৯"))["verdict"], m.ALTERED)

    def test_invented_notice_from_a_monitored_office_is_not_found(self):
        fake = NOTICE.replace("পরীক্ষামূলক বিজ্ঞপ্তি: ১০ অক্টোবর ২০২৬ তারিখে অফিস খোলা থাকবে।", FAKE_BODY) \
            .replace("০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬", "০৫.০০.০০০০.১৪৭.১১.০৯৯.২৫.৯৯")
        self.assertEqual(self.check(fake)["verdict"], m.NOT_FOUND)


if __name__ == "__main__":
    unittest.main()
