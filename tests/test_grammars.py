"""python -m unittest discover -s tests"""
import sys
import time
import unicodedata
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from compiler import dates, memo  # noqa: E402

NFC = lambda s: unicodedata.normalize("NFC", s)  # noqa: E731


class MemoTest(unittest.TestCase):
    def one(self, text):
        found = memo.find_memos(text)
        self.assertEqual(len(found), 1, found)
        return found[0]

    def test_enothi_from_mopa_notice(self):
        text = "নম্বর: ০৫.০০.০০০০.০০০.২০১.২৫.০০০৭.২৫.২৮০ তারিখ"
        m = self.one(text)
        self.assertEqual((m.scheme, m.serial, m.file_year), ("enothi", "280", 2025))
        self.assertEqual(text[m.start:m.end], "০৫.০০.০০০০.০০০.২০১.২৫.০০০৭.২৫.২৮০")
        self.assertEqual(memo.red_flags(m, date(2026, 10, 1)), [])

    def test_legacy_with_dash_serial(self):
        m = self.one("নং ১৭.০০.০০০০.০৯০.৪৪.০১৬.২৫-৫৮।--নির্বাচনি এলাকা")
        self.assertEqual((m.scheme, m.serial, m.file_year), ("legacy", "58", 2025))

    def test_legacy_with_dotted_serial_from_s27(self):
        m = self.one("২৬.০০.০০০০.১০৩.২২.০০২.২২.১৮")
        self.assertEqual((m.scheme, m.serial, m.file_year), ("legacy", "18", 2022))

    def test_part_qualifier_kept_in_key(self):
        a = self.one("নং ৪৮.০০.০০০০.০০৪.০৩৭.০০২০(অংশ-২).২৫-০২।--পুলিশ বাহিনী গেজেট।")
        b = self.one("নং ৪৮.০০.০০০০.০০৪.০৩৭.০০২০(অংশ-১).২৫-০২।")
        self.assertEqual((a.scheme, a.serial, a.file_year), ("unknown", "02", None))
        self.assertNotEqual(a.key, b.key)

    def test_four_digit_year(self):
        m = self.one("48.00.0000.000.004.37.0004.2026-22।")
        self.assertEqual((m.scheme, m.serial, m.file_year), ("enothi", "22", 2026))

    def test_key_ignores_digits_script_and_serial_separator(self):
        keys = {self.one(t).key for t in ["০৪.০০.০০০০.০০০.৪২১.৫৬.০০১১.২৬.৫৯", "04.00.0000.000.421.56.0011.26-59",
                                          "০৪.০০.০০০০.০০০.৪২১.৫৬.০০১১.২৬/৫৯"]}
        self.assertEqual(keys, {"04.00.0000.000.421.56.0011.26/59"})

    def test_red_flags(self):
        m = self.one("০৪.০০.০০০০.০০০.৪২১.৫৬.০০১১.২৭.৫৯")
        self.assertEqual(memo.red_flags(m, date(2026, 4, 1)), ["MEMO_FILE_YEAR_AFTER_ISSUE_DATE"])
        odd = self.one("No. 53.02.0000.000.201.22.0373.20.99.272.161.")
        self.assertEqual(odd.scheme, "unknown")
        self.assertEqual(memo.red_flags(odd, date(2026, 5, 5)), ["MEMO_FORMAT_UNRECOGNISED"])

    def test_dates_are_not_memos(self):
        self.assertEqual(memo.find_memos("তারিখ: ০১.১০.২০২৬ খ্রি."), [])

    def test_slashed_after_label_from_education_board(self):
        text = "স্মারক নং: উমা/পরী/২০২৬/২১৭৬ তারিখ: ১২/১১/২০২৬"
        m = self.one(text)
        self.assertEqual((m.scheme, m.key, m.file_year), ("slashed", "উমা/পরী/2026/2176", 2026))
        self.assertEqual(text[m.start:m.end], "উমা/পরী/২০২৬/২১৭৬")
        self.assertEqual(self.one("স্মারক নং: উমা/পরী/সাধারণ/২১৬৮").key, "উমা/পরী/সাধারণ/2168")

    def test_slashed_needs_label(self):
        self.assertEqual(memo.find_memos("উমা/পরী/২০২৬/২১৭৬"), [])
        self.assertEqual(memo.find_memos("তারিখ: ১২/১১/২০২৬"), [])

    def test_linear_time_on_hostile_input(self):
        t = time.perf_counter()
        memo.find_memos("1." * 50_000 + "x" + "১" * 50_000)
        self.assertLess(time.perf_counter() - t, 1.0)


class BanglaCalendarTest(unittest.TestCase):
    def test_2019_revision_fixed_days(self):
        # The revision pins national days to fixed Bangla dates, leap year or not.
        for y in (2024, 2025, 2026):
            self.assertEqual(dates.gregorian_to_bangla(date(y, 2, 21)), (8, 11, y - 594))
            self.assertEqual(dates.gregorian_to_bangla(date(y, 3, 26)), (12, 12, y - 594))
            self.assertEqual(dates.gregorian_to_bangla(date(y, 12, 16)), (1, 9, y - 593))
            self.assertEqual(dates.gregorian_to_bangla(date(y, 4, 14)), (1, 1, y - 593))

    def test_1987_revision(self):
        self.assertEqual(dates.gregorian_to_bangla(date(2013, 2, 21)), (9, 11, 1419))
        self.assertEqual(dates.gregorian_to_bangla(date(2012, 12, 16)), (2, 9, 1419))

    def test_dual_dates_printed_on_real_notices(self):
        self.assertEqual(dates.bangla_to_gregorian(16, 6, 1433), date(2026, 10, 1))   # MoPA, 16 Ashwin
        self.assertEqual(dates.bangla_to_gregorian(10, 7, 1433), date(2026, 10, 26))  # MoHPW, 10 Kartik

    def test_round_trip_every_day(self):
        d = date(2000, 1, 1)
        while d < date(2032, 1, 1):
            self.assertEqual(dates.bangla_to_gregorian(*dates.gregorian_to_bangla(d)), d)
            d += timedelta(days=1)

    def test_impossible_dates_rejected(self):
        with self.assertRaises(ValueError):
            dates.bangla_to_gregorian(31, 7, 1433)  # Kartik has 30 days


class FindDatesTest(unittest.TestCase):
    def test_dual_date_header(self):
        text = NFC("তারিখ: ১৬ আশ্বিন ১৪৩৩ বঙ্গাব্দ / ০১ অক্টোবর ২০২৬ খ্রিস্টাব্দ")
        found = dates.find_dates(text)
        self.assertEqual([(cal, d) for *_, cal, d in found], [("bn", date(2026, 10, 1)), ("en", date(2026, 10, 1))])
        self.assertEqual(text[found[0][0]:found[0][1]], "১৬ আশ্বিন ১৪৩৩")
        self.assertEqual(dates.red_flags(text), [])

    def test_notice_date_skips_gazette_masthead(self):
        # Masthead (publication date) first, then the notice's own dual date, as in an extraordinary Gazette.
        text = "সোমবার, ডিসেম্বর ২, ২০২৪\nপ্রজ্ঞাপন\nতারিখ: ০২ অগ্রহায়ণ ১৪৩১/১৭ নভেম্বর ২০২৪"
        self.assertEqual(dates.notice_date(text), date(2024, 11, 17))

    def test_notice_date_needs_both_calendars_on_one_line_or_stacked(self):
        self.assertIsNone(dates.notice_date("তারিখ: ১৭ নভেম্বর ২০২৪"))
        self.assertIsNone(dates.notice_date("০২ অগ্রহায়ণ ১৪৩১/১৮ নভেম্বর ২০২৪"))
        # Letterheads stack them: the Bangla date, then the memo line with the Gregorian one (10 held notices).
        self.assertEqual(dates.notice_date("০২ অগ্রহায়ণ ১৪৩১\nনং ০৫.০০ তারিখ: ১৭ নভেম্বর ২০২৪"), date(2024, 11, 17))
        self.assertIsNone(dates.notice_date("০২ অগ্রহায়ণ ১৪৩১\nনং ০৫.০০\n১৭ নভেম্বর ২০২৪"))  # two lines away
        # A disagreeing date printed beside it is a red flag; a matching date further down never pairs past it.
        self.assertIsNone(dates.notice_date("০২ অগ্রহায়ণ ১৪৩১/১৮ নভেম্বর ২০২৪\n... ১৭ নভেম্বর ২০২৪ ..."))

    def test_doctored_english_date_is_flagged(self):
        text = NFC("তারিখ: ১৬ আশ্বিন ১৪৩৩ / ০২ অক্টোবর ২০২৬")
        self.assertEqual(dates.red_flags(text), ["BANGLA_AND_ENGLISH_DATES_DISAGREE"])

    def test_formats(self):
        for text, want in [("১৯/১১/২০২৬", date(2026, 11, 19)), ("19-11-2026", date(2026, 11, 19)),
                           ("1 October, 2026", date(2026, 10, 1)), ("নভেম্বর ৩০, ২০২৬", date(2026, 11, 30)),
                           ("৫ মে ২০২৬", date(2026, 5, 5))]:
            self.assertEqual([d for *_, d in dates.find_dates(NFC(text))], [want], text)
        self.assertEqual(dates.find_dates("৩১/০২/২০২৬"), [])
        self.assertEqual(dates.find_dates("নং ০৪.০২.২৬১০.০০০.৪২১.৫৬.০০১১.২৬.৫৯"), [])  # not "4 Feb 2610" in a memo
        self.assertEqual([d for *_, d in dates.find_dates("তারিখ ১৯.১১.২০২৬.")], [date(2026, 11, 19)])

    def test_nukta_letters_in_either_encoding(self):
        precomposed, decomposed = "০৫ জানুয়ারি ২০২৬", "০৫ জানুয়ারি ২০২৬"
        for text in (precomposed, decomposed):
            self.assertEqual([d for *_, d in dates.find_dates(NFC(text))], [date(2026, 1, 5)])

    def test_weekday(self):
        self.assertEqual(date(2026, 11, 30).weekday(), 0)  # a Monday
        self.assertEqual(dates.red_flags("সোমবার, নভেম্বর ৩০, ২০২৬"), [])
        self.assertEqual(dates.red_flags("রবিবার, নভেম্বর ৩০, ২০২৬"), ["WEEKDAY_DOES_NOT_MATCH_DATE"])


if __name__ == "__main__":
    unittest.main()
