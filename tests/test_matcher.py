"""python -m unittest discover -s tests"""
import hashlib
import json
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_engine import NOTICE, version  # noqa: E402

from src.compiler.ir import tokenize  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.match import matcher as m  # noqa: E402

TODAY = date(2026, 12, 7)
OTHER = NOTICE.replace("পরীক্ষামূলক বিজ্ঞপ্তি: ১০ অক্টোবর ২০২৬ তারিখে অফিস খোলা থাকবে।",
                       "দ্বিতীয় পরীক্ষামূলক নোটিশ: সকল শাখায় নতুন হাজিরা ব্যবস্থা চালু হবে।") \
    .replace("০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬", "০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৭")


def store(*texts, valid_to=None):
    s = Store()
    for n, text in enumerate(texts):
        v = version(f"bd/mopa/{n}", text=text)
        v["valid_to"] = valid_to
        v["raw_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        v["word_conf"] = [95.0] * len(tokenize(text))  # read well at ingest
        s.append(v)
    s.set_coverage("mopa", "https://example.test/list", "2026-09-01", "2026-12-05", "test")
    return s


class VerdictTest(unittest.TestCase):
    def test_same_text_matches(self):
        r = m.check_text(store(NOTICE, OTHER), NOTICE, today=TODAY)
        self.assertEqual((r["verdict"], r["notice"]["notice_id"]), (m.MATCHES, "bd/mopa/0"))

    def test_cropped_screenshot_matches(self):
        cropped = NOTICE.split("\n", 2)[2]  # letterhead cut off
        self.assertEqual(m.check_text(store(NOTICE, OTHER), cropped, issuer="mopa", today=TODAY)["verdict"],
                         m.MATCHES)

    def test_changed_date_is_altered_with_the_words(self):
        fake = NOTICE.replace("১০ অক্টোবর", "১২ অক্টোবর")
        r = m.check_text(store(NOTICE, OTHER), fake, today=TODAY)
        self.assertEqual(r["verdict"], m.ALTERED)
        self.assertEqual([(d["official"], d["shown"]) for d in r["diff"]], [("10", "12")])

    def test_ocr_noise_around_digits_is_never_red(self):
        # From AsolBench's false reds: a dot read as a comma, and ৪ read as 8. Both read confidently.
        for fake in (NOTICE.replace("১৪৭.১১", "১৪৭,১১"), NOTICE.replace("১৪৭", "1৪7".replace("৪", "8"))):
            r = m.check_text(store(NOTICE), fake, today=TODAY)
            self.assertEqual(r["verdict"], m.CANT, r["diff"])

    def test_unsure_watermark_does_not_hide_a_sure_change(self):
        fake = NOTICE.replace("১০ অক্টোবর", "১২ অক্টোবর") + "\nDEMO COPY - FAKE"
        conf = [95.0] * len(tokenize(fake))
        conf[-4:] = [40.0] * 4  # the watermark reads badly; the changed date reads well
        r = m.check_text(store(NOTICE), fake, conf, today=TODAY)
        self.assertEqual((r["verdict"], r["diff"][0]["shown"]), (m.ALTERED, "12"))

    def test_unsure_ocr_never_turns_red_or_green(self):
        fake = NOTICE.replace("১০ অক্টোবর", "১২ অক্টোবর")
        conf = [95.0] * len(tokenize(fake))
        conf[[w for w in fake.split()].index("১২")] = 30.0
        self.assertEqual(m.check_text(store(NOTICE), fake, conf, today=TODAY)["verdict"], m.CANT)

    def test_only_a_substitution_read_well_on_both_sides_is_red(self):
        # AsolBench run 2's false reds: digits inserted (a masthead, junk OCR), or a logged word read badly.
        inserted = NOTICE.replace("১০ অক্টোবর", "১০ ২৩ অক্টোবর")
        self.assertEqual(m.check_text(store(NOTICE), inserted, today=TODAY)["verdict"], m.CANT)
        for longer in ("১০০ অক্টোবর", "১অ অক্টোবর"):  # run 3: digits gained or lost are OCR's, until shown otherwise
            fake = NOTICE.replace("১০ অক্টোবর", longer)
            self.assertEqual(m.check_text(store(NOTICE), fake, today=TODAY)["verdict"], m.CANT, longer)
        fake = NOTICE.replace("১০ অক্টোবর", "১২ অক্টোবর")
        s = store(NOTICE)
        row = s.current()[0]
        conf = [95.0] * len(tokenize(NOTICE))
        conf[NOTICE.split().index("১০")] = 30.0
        s.db.execute("UPDATE notice_version SET word_conf = ? WHERE version_id = ?", (json.dumps(conf), row["version_id"]))
        self.assertEqual(m.check_text(s, fake, today=TODAY)["verdict"], m.CANT)
        s.db.execute("UPDATE notice_version SET word_conf = NULL")
        self.assertEqual(m.check_text(s, fake, today=TODAY)["verdict"], m.CANT)

    def test_unknown_text_from_monitored_office_is_not_found(self):
        fake = NOTICE.replace("পরীক্ষামূলক বিজ্ঞপ্তি: ১০ অক্টোবর ২০২৬ তারিখে অফিস খোলা থাকবে।",
                              "সপ্তাহে দুই দিন বাসা থেকে অফিস করার সুযোগ থাকবে বলে জানানো যাচ্ছে।") \
            .replace("০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬", "০৫.০০.০০০০.১৪৭.১১.০৯৯.২৫.৯৯")
        r = m.check_text(store(), fake, today=TODAY)
        self.assertEqual((r["verdict"], r["claimed_issuer"]), (m.NOT_FOUND, "mopa"))

    def test_bangla_number_read_in_latin_digits_is_not_proof(self):
        # Runs 4, 7 and 10: "৪১," logged, read "83," in the screenshot. Both read confidently.
        fake = NOTICE.replace("১০ অক্টোবর", "83 অক্টোবর")
        self.assertEqual(m.check_text(store(NOTICE), fake, today=TODAY)["verdict"], m.CANT)

    def test_change_at_a_crop_boundary_is_not_proof(self):
        around = lambda o, q: [c[5] for c in m.align(o.split(), q.split(), [95.0] * len(q.split()))]  # noqa: E731
        self.assertEqual(around("a 1 b c", "a 2 b c"), [[1, 2]])
        self.assertEqual(around("a 1 b c", "2 b c"), [[0, 2]])  # cut off just before the number
        fake = NOTICE.replace("১০ অক্টোবর", "১২ অক্টোবর")
        old, m.ANCHOR = m.ANCHOR, 99  # no change is anchored that far: never ALTERED
        try:
            self.assertEqual(m.check_text(store(NOTICE), fake, today=TODAY)["verdict"], m.CANT)
        finally:
            m.ANCHOR = old

    def test_office_named_in_the_body_is_not_the_issuer(self):
        # AsolBench run 5: a committee list naming the ministry made another office's notice "MoPA: NOT FOUND".
        other = NOTICE.replace("জনপ্রশাসন মন্ত্রণালয়", "মন্ত্রিপরিষদ বিভাগ") + "\nসদস্য: সিনিয়র সচিব, জনপ্রশাসন মন্ত্রণালয়"
        r = m.check_text(store(), other, today=TODAY)
        self.assertEqual((r["verdict"], r["reason"]), (m.CANT, "ISSUER_UNKNOWN"))
        misread = other.replace("০৫.০০.০০০০.১৪৭", "০০০০.১৪৭")  # the screenshot lost the memo's start
        s = store(other)
        s.db.execute("UPDATE notice_version SET issuer_code = 'cabinet'")
        r = m.check_text(s, misread, today=TODAY)
        self.assertNotEqual(r["verdict"], m.NOT_FOUND)
        self.assertEqual(r["notice"]["notice_id"], "bd/mopa/0")

    def test_outside_coverage_or_unmonitored_is_cant_verify(self):
        old = NOTICE.replace("১৬ আশ্বিন ১৪৩৩/০১ অক্টোবর ২০২৬", "১৬ আশ্বিন ১৪২৮/০১ অক্টোবর ২০২১")
        self.assertEqual(m.check_text(store(), old, today=TODAY)["reason"], "DATE_OUTSIDE_COVERAGE")
        elsewhere = NOTICE.replace("জনপ্রশাসন মন্ত্রণালয়", "স্বরাষ্ট্র মন্ত্রণালয়")
        self.assertEqual(m.check_text(store(), elsewhere, today=TODAY)["reason"], "ISSUER_UNKNOWN")

    def test_held_for_review_is_never_not_found(self):
        s = store()
        s.review("cd" * 32, "https://example.test/h.pdf", "mopa", None, None, ["V2_NO_MEMO"], NOTICE, "2026-12-05")
        self.assertEqual(m.check_text(s, NOTICE, today=TODAY)["reason"], "MATCHES_A_NOTICE_HELD_FOR_REVIEW")

    def test_two_equally_good_notices_is_no_unique_match(self):
        twin = NOTICE + " "  # same words, logged twice under two ids
        s = store(NOTICE)
        v = version("bd/mopa/twin", text=twin + "x")
        v["text_canon"] = NOTICE
        s.append(v)
        self.assertEqual(m.check_text(s, NOTICE, today=TODAY)["reason"], "V1_NO_UNIQUE_MATCH")

    def test_green_needs_logged_notice_to_pass_invariants(self):
        broken = NOTICE.replace("১৬ আশ্বিন ১৪৩৩/", "")  # no dual date: V2 fails on the logged notice
        r = m.check_text(store(broken), broken, today=TODAY)
        self.assertEqual((r["verdict"], r["reason"]), (m.CANT, "LOGGED_NOTICE_FAILS_INVARIANTS"))

    def test_expired_is_not_current(self):
        r = m.check_text(store(NOTICE, valid_to="2026-11-01"), NOTICE, today=TODAY)
        self.assertEqual(r["verdict"], m.NOT_CURRENT)

    def test_exact_bytes_are_verified(self):
        s = store(NOTICE)
        r = m.check_pdf(s, NOTICE.encode(), today=TODAY)  # stands in for the logged PDF's bytes
        self.assertEqual((r["verdict"], r["proof"]), (m.VERIFIED, []))


if __name__ == "__main__":
    unittest.main()
