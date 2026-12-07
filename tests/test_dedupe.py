"""python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ledger.dedupe import _body, same_notice  # noqa: E402

# Shaped like the cached Gazette reprints of 17.00.0000.090.44.056.25/54 (match form, digits ASCII).
BODY = ("নং-17.00.0000.090.44.056.25-54।--সংশোধিত বিজ্ঞপ্তি।\n"
        "নির্বাচনি এলাকার নম্বর ও নাম 57 রাজশাহী-6 এলাকার চূড়ান্ত ভোটকেন্দ্রের তালিকার 12 নং ক্রমিকের "
        "4(খ) নং কলামে উল্লিখিত ভোটকক্ষের সংখ্যা 8 এর পরিবর্তে 9 প্রতিস্থাপিত হইবে।\n"
        "নির্বাচন কমিশনের আদেশক্রমে\nমোঃ আখতার আহমেদ\nসিনিয়র সচিব\n"
        "মোহাম্মদ আবু ইউসুফ, উপপরিচালক, বাংলাদেশ সরকারী মুদ্রণালয়, তেজগাঁও, ঢাকা কর্তৃক মুদ্রিত")


class DedupeTest(unittest.TestCase):
    def test_reprint_differs_only_in_page_furniture(self):
        a = "রেজিস্টার্ড নং ডি এ-1\n" + BODY + " (11569) মূল্য : টাকা 8-00"  # footer joined to the last line
        b = BODY + "\n(11691) মূল্য : টাকা 8-00\n11692 বাংলাদেশ গেজেট , অতিরিক্ত, ফেব্রুয়ারি 3, 2026"
        self.assertEqual(_body(a).strip(), _body(b).strip())
        self.assertEqual(same_notice(a, b), "same")

    def test_ocr_noise_is_still_same(self):
        self.assertEqual(same_notice(BODY, BODY.replace("ক্রমিকের", "FIAT").replace("4(খ)", "8(F")), "same")

    def test_corrected_notice_replaces(self):
        new = BODY.replace("বিজ্ঞপ্তি।", "বিজ্ঞপ্তি। [একই তারিখ ও স্মারকে প্রতিস্থাপিত]")
        self.assertEqual(same_notice(BODY, new), "replaces")
        self.assertEqual(same_notice(new, BODY), "review")  # the replaced notice arrived second

    def test_different_notice(self):
        other = ("নং-17.00.0000.090.44.056.25-54।--নির্বাচনি এলাকার নম্বর ও নাম 74 মেহেরপুর-2 এলাকার চূড়ান্ত "
                 "ভোটকেন্দ্রের তালিকা।\n1 | গাংনী সরকারি প্রাথমিক বিদ্যালয় | পুরুষ 1200 মহিলা 1180\n"
                 "2 | কাজীপুর উচ্চ বিদ্যালয় | পুরুষ 980 মহিলা 1010")
        self.assertEqual(same_notice(BODY, other), "different")

    def test_partial_overlap_goes_to_review(self):
        half = BODY[: len(BODY) * 7 // 10]
        self.assertEqual(same_notice(BODY, half), "review")


if __name__ == "__main__":
    unittest.main()
