"""python -m unittest discover -s tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from normalize.label_scans import parse_label  # noqa: E402
from normalize.ocr_check import scan_labels  # noqa: E402

KNOWN = {"a" * 64}


def form(**kw):
    return {k: [v] for k, v in {"sha": "a" * 64, "status": "ok", "memo": "", "date": "", **kw}.items()}


class LabelTest(unittest.TestCase):
    def test_ok_label(self):
        row = parse_label(form(memo="৪৫.০০.০০০০.১৮২.০৬.০০২.২১-২৬৮", date="2026-08-14", ocr_memo="85.00"), KNOWN)
        self.assertEqual((row["status"], row["date"], row["ocr_memo"]), ("ok", "2026-08-14", "85.00"))

    def test_rejects(self):
        for bad in (form(sha="b" * 64, memo="৪৫.০০.০০০০.১৮২.০৬"), form(status="maybe"), form(memo="x" * 121),
                    form(memo="not a memo"), form(memo="৪৫.০০.০০০০.১৮২.০৬.০০২", date="14/08/2026")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_label(bad, KNOWN)

    def test_no_memo_drops_fields(self):
        row = parse_label(form(status="no_memo", memo="junk", date="bad"), KNOWN)
        self.assertEqual((row["memo"], row["date"]), ("", ""))

    def test_last_answer_wins(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "labels.jsonl"
            rows = [parse_label(form(status="unreadable"), KNOWN), parse_label(form(memo="০৫.০০.০০০০.১৪৭.১১"), KNOWN)]
            p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            self.assertEqual([(r["status"], r["memo"]) for r in scan_labels(p)], [("ok", "০৫.০০.০০০০.১৪৭.১১")])


if __name__ == "__main__":
    unittest.main()
