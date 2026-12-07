"""python -m unittest discover -s tests"""
import collections
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_engine import NOTICE, SOURCE, version  # noqa: E402

from src import ingest  # noqa: E402
from src.compiler import memo  # noqa: E402
from src.compiler.ir import compile_notice  # noqa: E402
from src.engine.invariants import v3_grounded  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.match import matcher as m  # noqa: E402

TARGET_KEY = "05.00.0000.147.11.014.25/06"
# Synthetic: a later notice whose body cancels NOTICE by its memo number.
CANCELLER = NOTICE.replace("০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬ তারিখ: ১৬ আশ্বিন ১৪৩৩/০১ অক্টোবর ২০২৬",
                           "০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৭ তারিখ: ১৬ কার্তিক ১৪৩৩/০১ নভেম্বর ২০২৬") \
    .replace("পরীক্ষামূলক বিজ্ঞপ্তি: ১০ অক্টোবর ২০২৬ তারিখে অফিস খোলা থাকবে।",
             "এ মন্ত্রণালয়ের ০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬ নং স্মারকে জারিকৃত প্রজ্ঞাপন এতদ্বারা বাতিল করা হলো।")

# Synthetic: the Election Commission's amendment wording (45 notices in the cache use it), aimed at NOTICE.
AMENDER = CANCELLER.replace(
    "এ মন্ত্রণালয়ের ০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬ নং স্মারকে জারিকৃত প্রজ্ঞাপন এতদ্বারা বাতিল করা হলো।",
    "এ মন্ত্রণালয়ের ০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬ মূলে ০১ অক্টোবর ২০২৬ তারিখে জারীকৃত বিজ্ঞপ্তিতে নিম্নরূপ "
    "সংশোধনী আনয়ন করা হইল:")


class CompileTest(unittest.TestCase):
    def test_memo_split_by_a_space_after_a_dot(self):
        self.assertEqual([x.key for x in memo.find_memos("০৫.০০.০০০০.১৪৭. ১১.০১৪.২৫.০৬")], [TARGET_KEY])

    def test_cancel_sentence_is_a_grounded_relation(self):
        ir = compile_notice(CANCELLER, SOURCE)
        self.assertEqual([(r["op"], r["target"]["value"]) for r in ir["relations"]], [("CANCELS", TARGET_KEY)])
        self.assertEqual(v3_grounded(ir, CANCELLER), [])
        ir["relations"][0]["target"]["value"] = "05.00.0000.147.11.014.25/09"
        self.assertEqual(v3_grounded(ir, CANCELLER), ["V3_UNGROUNDED_RELATION"])

    def test_amendment_wordings(self):
        self.assertEqual([(r["op"], r["target"]["value"]) for r in compile_notice(AMENDER, SOURCE)["relations"]],
                         [("AMENDS", TARGET_KEY)])
        circular = NOTICE.replace("পরীক্ষামূলক বিজ্ঞপ্তি:", "০৫.০০.০০০০.১৭০.১১.০১৬.২২.৯৬ নং পরিপত্র সংশোধনপূর্বক")
        self.assertEqual([r["op"] for r in compile_notice(circular, SOURCE)["relations"]], ["AMENDS"])

    def test_part_qualifier_with_or_without_a_space(self):
        for text in ("০৩.২২.০০০০.০৭৬.৪৬.০০৫.২০২৩(অংশ-১)-০৪", "০৩.২২.০০০০.০৭৬.৪৬.০০৫.২০২৩ (অংশ-১)-০৪"):
            (m_,) = memo.find_memos(text)
            self.assertEqual((m_.scheme, m_.key), ("legacy", "03.22.0000.076.46.005.2023(অংশ-1)/04"))

    def test_memo_cut_short_by_ocr_is_not_trusted(self):
        (m_,) = memo.find_memos("নং ১৭.০০.৮১৩৪.০৩৫.৪৬.১৪৮.২১তেংশ-১)-৩৬৯")  # OCR's reading of ২১(অংশ-১)
        self.assertEqual(m_.scheme, "unknown")

    def test_a_cancelled_memo_is_never_the_notices_own(self):
        # Real shape: the cancelled notice's memo comes before the notice's own memo is found.
        text = NOTICE.replace("নম্বর: ০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬",
                              "০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬ নং স্মারকে জারিকৃত প্রজ্ঞাপন বাতিল করা হলো। "
                              "নম্বর: ০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৭")
        ir = compile_notice(text, SOURCE)
        self.assertEqual((ir["fields"]["memo_no"]["value"], ir["relations"][0]["target"]["value"]),
                         ("05.00.0000.147.11.014.25/07", TARGET_KEY))

    def test_the_targets_date_is_captured_and_grounded(self):
        ir = compile_notice(AMENDER, SOURCE)
        self.assertEqual(ir["relations"][0]["target_date"]["value"], "2026-10-01")
        dated = CANCELLER.replace("২৫.০৬ নং স্মারকে", "২৫.০৬, তারিখ: ০১/১০/২০২৬ খ্রি. নং স্মারকে")
        ir = compile_notice(dated, SOURCE)
        self.assertEqual([(r["op"], r["target_date"]["value"]) for r in ir["relations"]], [("CANCELS", "2026-10-01")])
        self.assertEqual(v3_grounded(ir, dated), [])
        ir["relations"][0]["target_date"]["value"] = "2026-10-02"
        self.assertEqual(v3_grounded(ir, dated), ["V3_UNGROUNDED_RELATION_DATE"])
        self.assertNotIn("target_date", compile_notice(CANCELLER, SOURCE)["relations"][0])

    def test_a_mere_reference_is_not_a_relation(self):
        self.assertEqual(compile_notice(NOTICE, SOURCE)["relations"], [])


def cancelling(target_issued="2026-10-01", *later):
    """NOTICE as bd/mopa/target, then each (name, text, serial, issued_on) in later; relations applied."""
    s = Store()
    t = version("bd/mopa/target")
    t["issued_on"] = t["valid_from"] = target_issued
    s.append(t)
    for n, (name, text, serial, issued) in enumerate(later or [("canceller", CANCELLER, "07", "2026-11-01")]):
        c = version(f"bd/mopa/{name}", at=f"2026-12-0{6 + n}T07:00:00+00:00", text=text)
        c.update(memo_no=f"05.00.0000.147.11.014.25/{serial}", issued_on=issued, valid_from=issued,
                 raw_sha256=f"{n:02d}" * 32, relations=compile_notice(text, SOURCE)["relations"])
        s.append(c)
    s.set_coverage("mopa", "https://example.test/list", "2026-09-01", "2026-12-05", "test")
    counts = collections.Counter()
    ingest.apply_relations(s, counts)
    return s, counts


class ApplyTest(unittest.TestCase):
    def test_cancelled_notice_is_not_current(self):
        s, counts = cancelling()
        self.assertEqual(counts, {"CANCELS: applied": 1})
        old, new = s.history("bd/mopa/target")
        self.assertEqual((new["valid_to"], new["status_reason"]), ("2026-11-01", "CANCELLED_BY:bd/mopa/canceller"))
        self.assertEqual(new["prev_version"], old["version_id"])
        self.assertEqual(new["recorded_from"], "2026-12-06T07:00:00+00:00")
        self.assertTrue(s.status_as_of("bd/mopa/target", "2026-10-15")[1])
        self.assertFalse(s.status_as_of("bd/mopa/target", "2026-11-01")[1])
        self.assertEqual(m.check_text(s, NOTICE, today=date(2026, 12, 7))["verdict"], m.NOT_CURRENT)

    def test_replay_applies_nothing_twice(self):
        s, _ = cancelling()
        counts = collections.Counter()
        ingest.apply_relations(s, counts)
        self.assertEqual((counts, s.size()), ({}, 3))

    def test_target_not_earlier_is_refused(self):
        s, counts = cancelling(target_issued="2026-11-02")
        self.assertEqual(counts, {"CANCELS: target not earlier (V5)": 1})
        self.assertEqual(len(s.history("bd/mopa/target")), 1)

    def test_amended_then_cancelled(self):
        s, counts = cancelling("2026-10-01", ("amender", AMENDER, "07", "2026-11-01"),
                               ("canceller", CANCELLER.replace("২৫.০৭", "২৫.০৮"), "08", "2026-12-01"))
        self.assertEqual(counts, {"AMENDS: applied": 1, "CANCELS: applied": 1})
        _, amended, cancelled = s.history("bd/mopa/target")
        self.assertEqual((amended["status_reason"], amended["valid_to"]), ("AMENDED_BY:bd/mopa/amender", None))
        self.assertEqual((cancelled["status_reason"], cancelled["valid_to"]),
                         ("CANCELLED_BY:bd/mopa/canceller", "2026-12-01"))

    def test_amended_notice_is_in_force_but_not_current(self):
        s, _ = cancelling("2026-10-01", ("amender", AMENDER, "07", "2026-11-01"))
        self.assertTrue(s.status_as_of("bd/mopa/target", "2026-12-07")[1])
        self.assertEqual(m.check_text(s, NOTICE, today=date(2026, 12, 7))["verdict"], m.NOT_CURRENT)

    def test_a_named_date_picks_one_of_two_notices_sharing_a_memo(self):
        s = Store()
        for nid, issued in (("bd/mopa/sept", "2026-09-15"), ("bd/mopa/oct", "2026-10-01")):
            v = version(nid, text=NOTICE + nid)
            v.update(issued_on=issued, valid_from=issued, raw_sha256=nid.encode().hex().ljust(64, "0"))
            s.append(v)
        for text, name in ((AMENDER, "dated"), (CANCELLER, "undated")):
            c = version(f"bd/mopa/{name}", at="2026-12-06T07:00:00+00:00", text=text)
            c.update(memo_no=f"05.00.0000.147.11.014.25/{name}", issued_on="2026-11-01", valid_from="2026-11-01",
                     raw_sha256=name.encode().hex().ljust(64, "0"), relations=compile_notice(text, SOURCE)["relations"])
            s.append(c)
        counts = collections.Counter()
        ingest.apply_relations(s, counts)
        self.assertEqual(counts, {"AMENDS: applied": 1, "CANCELS: target ambiguous (V5)": 1})
        self.assertEqual(s.current("notice_id = ?", ("bd/mopa/oct",))[0]["status_reason"], "AMENDED_BY:bd/mopa/dated")
        self.assertIsNone(s.current("notice_id = ?", ("bd/mopa/sept",))[0]["status_reason"])


class SourceTest(unittest.TestCase):
    def test_a_reprint_is_another_source_not_a_leaf(self):
        s = Store()
        row = s.append(version("bd/mopa/x"))
        s.add_source(row, "https://example.test/reprint.pdf", "ef" * 32, "2026-12-06T07:00:00+00:00", "2026-10-02")
        s.add_source(row, "https://example.test/reprint.pdf", "ef" * 32, "2026-12-06T07:00:00+00:00", "2026-10-02")
        self.assertEqual(s.size(), 1)
        self.assertEqual([x["source_url"] for x in s.sources("bd/mopa/x")], ["https://example.test/reprint.pdf"])
        self.assertEqual(s.by_raw("ef" * 32), [])  # its bytes are no leaf's evidence: never VERIFIED by bytes


if __name__ == "__main__":
    unittest.main()
