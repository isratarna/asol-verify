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


class CompileTest(unittest.TestCase):
    def test_memo_split_by_a_space_after_a_dot(self):
        self.assertEqual([x.key for x in memo.find_memos("০৫.০০.০০০০.১৪৭. ১১.০১৪.২৫.০৬")], [TARGET_KEY])

    def test_cancel_sentence_is_a_grounded_relation(self):
        ir = compile_notice(CANCELLER, SOURCE)
        self.assertEqual([(r["op"], r["target"]["value"]) for r in ir["relations"]], [("CANCELS", TARGET_KEY)])
        self.assertEqual(v3_grounded(ir, CANCELLER), [])
        ir["relations"][0]["target"]["value"] = "05.00.0000.147.11.014.25/09"
        self.assertEqual(v3_grounded(ir, CANCELLER), ["V3_UNGROUNDED_RELATION"])

    def test_a_mere_reference_is_not_a_relation(self):
        self.assertEqual(compile_notice(NOTICE, SOURCE)["relations"], [])


def cancelling(target_issued="2026-10-01"):
    s = Store()
    t = version("bd/mopa/target")
    t["issued_on"] = t["valid_from"] = target_issued
    s.append(t)
    c = version("bd/mopa/canceller", at="2026-12-06T07:00:00+00:00", text=CANCELLER)
    c.update(memo_no="05.00.0000.147.11.014.25/07", issued_on="2026-11-01", valid_from="2026-11-01",
             raw_sha256="cd" * 32, relations=compile_notice(CANCELLER, SOURCE)["relations"])
    s.append(c)
    s.set_coverage("mopa", "https://example.test/list", "2026-09-01", "2026-12-05", "test")
    counts = collections.Counter()
    ingest.apply_relations(s, counts)
    return s, counts


class ApplyTest(unittest.TestCase):
    def test_cancelled_notice_is_not_current(self):
        s, counts = cancelling()
        self.assertEqual(counts, {"relations applied": 1})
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
        self.assertEqual(counts, {"relation target not earlier (V5)": 1})
        self.assertEqual(len(s.history("bd/mopa/target")), 1)


if __name__ == "__main__":
    unittest.main()
