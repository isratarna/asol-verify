"""python -m unittest discover -s tests"""
import copy
import sys
import unicodedata
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.compiler.ir import compile_notice, tokenize  # noqa: E402
from src.engine.invariants import accept  # noqa: E402
from src.ledger import merkle, note  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.normalize import canon  # noqa: E402

# Synthetic test notice (not a real one): letterhead, type, memo and dual date, body.
NOTICE = unicodedata.normalize("NFC", "\n".join([
    "গণপ্রজাতন্ত্রী বাংলাদেশ সরকার", "জনপ্রশাসন মন্ত্রণালয়", "প্রজ্ঞাপন",
    "নম্বর: ০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬ তারিখ: ১৬ আশ্বিন ১৪৩৩/০১ অক্টোবর ২০২৬",
    "পরীক্ষামূলক বিজ্ঞপ্তি: ১০ অক্টোবর ২০২৬ তারিখে অফিস খোলা থাকবে।"]))
SOURCE = {"url": "https://example.test/n.pdf", "raw_sha256": "ab" * 32, "fetched_at": "2026-12-05T07:00:00+00:00",
          "encoding": "ocr", "ocr_fingerprint": "f" * 16, "text_sha256": canon.sha256(NOTICE)}


def ok_conf(text):
    return [95.0] * len(tokenize(text))


class CompileTest(unittest.TestCase):
    def test_fields_are_spans(self):
        ir = compile_notice(NOTICE, SOURCE)
        f = ir["fields"]
        self.assertEqual(f["memo_no"]["value"], "05.00.0000.147.11.014.25/06")
        self.assertEqual(f["issued_on"]["value"], "2026-10-01")
        self.assertEqual(ir["type"], "PRAJNAPAN")
        self.assertEqual(ir["nums"], ["2026-10-01", "2026-10-10"])
        self.assertEqual(accept(ir, NOTICE, conf=ok_conf(NOTICE)), [])


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.ir = compile_notice(NOTICE, SOURCE)

    def test_value_not_in_span_is_rejected(self):
        bad = copy.deepcopy(self.ir)
        bad["fields"]["memo_no"]["value"] = "05.00.0000.147.11.014.25/07"  # a written value, not the text's
        self.assertIn("V3_UNGROUNDED_MEMO_NO", accept(bad, NOTICE, conf=ok_conf(NOTICE)))
        bad = copy.deepcopy(self.ir)
        bad["fields"]["issued_on"]["span"] = self.ir["fields"]["memo_no"]["span"]  # pointing elsewhere
        self.assertIn("V3_UNGROUNDED_ISSUED_ON", accept(bad, NOTICE, conf=ok_conf(NOTICE)))
        bad = copy.deepcopy(self.ir)
        bad["nums"].append("2026-12-25")
        self.assertIn("V3_UNGROUNDED_NUMS", accept(bad, NOTICE, conf=ok_conf(NOTICE)))

    def test_other_text_is_rejected(self):
        other = NOTICE + " অতিরিক্ত"
        self.assertEqual(accept(self.ir, other, conf=ok_conf(other))[:1], ["V3_TEXT_MISMATCH"])

    def test_missing_dual_date(self):
        text = NOTICE.replace("১৬ আশ্বিন ১৪৩৩/", "")
        self.assertIn("V2_NO_DUAL_DATE", accept(compile_notice(text, SOURCE), text, conf=ok_conf(text)))

    def test_ocr_gates(self):
        text = NOTICE.replace("০৫.০০.০০০০", "8৫.০০.০০০০")
        self.assertIn("MEMO_MIXED_SCRIPT_DIGITS", accept(compile_notice(text, SOURCE), text, conf=ok_conf(text)))
        low = ok_conf(NOTICE)
        low[self.ir["fields"]["memo_no"]["span"][0]] = 40.0
        self.assertEqual(accept(self.ir, NOTICE, conf=low), ["MEMO_LOW_OCR_CONFIDENCE"])
        # the channel's listing (HTML) confirming the exact memo outweighs a low OCR score; the text layer does not
        self.assertEqual(accept(self.ir, NOTICE, conf=low, listing_memo="05.00.0000.147.11.014.25/06"), [])
        self.assertEqual(accept(self.ir, NOTICE, conf=low, text_layer_memos={"05.00.0000.147.11.014.25/06"}),
                         ["MEMO_LOW_OCR_CONFIDENCE"])
        self.assertEqual(accept(self.ir, NOTICE, conf=low, listing_memo="05.00.0000.147.11.014.25/09"),
                         ["MEMO_LOW_OCR_CONFIDENCE", "MEMO_DISAGREES_WITH_LISTING"])
        self.assertEqual(accept(self.ir, NOTICE), ["MEMO_NO_OCR_CONFIDENCE"])
        self.assertEqual(accept(self.ir, NOTICE, conf=ok_conf(NOTICE), listing_memo="05.00.0000.147.11.014.25/09"),
                         ["MEMO_DISAGREES_WITH_LISTING"])
        self.assertEqual(accept(self.ir, NOTICE, conf=ok_conf(NOTICE), text_layer_memos={"1.2.3.4.5/6"}),
                         ["MEMO_DISAGREES_WITH_TEXT_LAYER"])

    def test_slashed_memo_is_grounded(self):
        text = NOTICE.replace("নম্বর: ০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬", "স্মারক নং: উমা/পরী/২০২৬/২১৭৬,")
        ir = compile_notice(text, SOURCE)
        self.assertEqual(ir["fields"]["memo_no"]["value"], "উমা/পরী/2026/2176")
        self.assertEqual(accept(ir, text, conf=ok_conf(text)), [])


def version(nid="bd/mopa/x/2026-10-01/abc", at="2026-12-05T07:00:00+00:00", text=NOTICE, valid_from="2026-10-01"):
    return {"notice_id": nid, "issuer_code": "mopa", "memo_no": "05.00.0000.147.11.014.25/06",
            "issued_on": "2026-10-01", "notice_type": "PRAJNAPAN", "text_canon": text,
            "text_sha256": canon.sha256(text), "match_sha256": canon.sha256(canon.match(text)), "nums": ["2026-10-01"],
            "valid_from": valid_from, "valid_to": None, "recorded_from": at, "label": "OFFICIAL",
            "source_url": "https://example.test/n.pdf", "raw_sha256": "ab" * 32, "published_on": None,
            "ocr_fingerprint": "f" * 16, "relations": [], "word_conf": None}


class StoreTest(unittest.TestCase):
    def test_log_root_and_checkpoint(self):
        s = Store()
        a = s.append(version("bd/a"))
        b = s.append(version("bd/b"))
        self.assertEqual((a["log_index"], b["log_index"]), (0, 1))
        self.assertEqual(s.root(), merkle.root([merkle.leaf_hash(a["leaf"]), merkle.leaf_hash(b["leaf"])]))
        signer = note.Signer("asol.test/log", bytes(32))
        _, good = note.open_note(s.checkpoint("asol.test/log", signer), [note.Verifier(signer.vkey)])
        self.assertEqual(len(good), 1)
        proof = s.inclusion_proof(0)
        self.assertTrue(merkle.verify_inclusion(0, 2, merkle.leaf_hash(a["leaf"]), proof, s.root()))

    def test_versions_never_overwrite(self):
        s = Store()
        v1 = s.append(version(at="2026-12-05T07:00:00+00:00"))
        v2 = s.append(version(at="2026-12-06T07:00:00+00:00", text=NOTICE + " সংশোধিত"))
        hist = s.history(v1["notice_id"])
        self.assertEqual([h["version_id"] for h in hist], [v1["version_id"], v2["version_id"]])
        self.assertEqual(hist[0]["recorded_to"], "2026-12-06T07:00:00+00:00")
        self.assertEqual(v2["prev_version"], v1["version_id"])
        self.assertEqual(s.as_known_at(v1["notice_id"], "2026-12-05T12:00:00+00:00")["version_id"], v1["version_id"])
        self.assertEqual(s.as_known_at(v1["notice_id"], "2026-12-06T12:00:00+00:00")["version_id"], v2["version_id"])
        self.assertIsNone(s.as_known_at(v1["notice_id"], "2026-12-01T00:00:00+00:00"))
        self.assertEqual(s.size(), 2)  # the old leaf stays in the log
        with self.assertRaises(ValueError):  # V6: record time only moves forward
            s.append(version(at="2026-12-01T00:00:00+00:00"))

    def test_status_and_upcoming(self):
        s = Store()
        v = s.append(version(valid_from="2026-10-01"))
        self.assertEqual(s.status_as_of(v["notice_id"], "2026-10-02")[1], True)
        self.assertEqual(s.status_as_of(v["notice_id"], "2026-09-30")[1], False)
        self.assertEqual(s.status_as_of("bd/none", "2026-10-02"), (None, None))
        self.assertEqual(len(s.upcoming("2026-09-25", "2026-10-05")), 1)
        self.assertEqual(len(s.upcoming("2026-10-02", "2026-10-05")), 0)


if __name__ == "__main__":
    unittest.main()
