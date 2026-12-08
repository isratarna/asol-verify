"""python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pymupdf  # noqa: E402

from src.issuer.stamp import CAPTION, SIZE, receipt_of, stamp  # noqa: E402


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


    def test_embedded_receipt_is_verified_like_a_qr(self):
        import json
        import tempfile
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_qr import LOG, W1, W2, fixture, portable
        from src.api.app import receipt_json
        from src.ledger import qr
        store, cp, rows, _ = fixture()
        payload = portable(store, cp, rows)[0]
        doc = pymupdf.open()
        doc.new_page()
        pdf = stamp(doc.tobytes(), payload)
        self.assertEqual(receipt_of(pdf), payload)
        self.assertIsNone(receipt_of(doc.tobytes()))
        self.assertIsNone(receipt_of(b"%PDF-broken"))
        with tempfile.TemporaryDirectory() as d:
            c, p = Path(d) / "c.txt", Path(d) / "pins.json"
            p.write_text(json.dumps({"log_vkeys": [LOG.vkey], "witness_vkeys": [W1.vkey, W2.vkey], "quorum": 2}))
            r = receipt_json(receipt_of(pdf), c, p)  # no cached checkpoint: the portable receipt carries its own
            self.assertEqual((r["fields"]["memo_no"], len(r["trace"])), (rows[0]["memo_no"], 6))
            raw = bytearray(qr.b45decode(payload))
            raw[-1] ^= 1
            self.assertIsNone(receipt_json(qr.b45encode(bytes(raw)), c, p)["fields"])  # a forged one says so


if __name__ == "__main__":
    unittest.main()
