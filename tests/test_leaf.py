"""python -m unittest discover -s tests"""
import hashlib
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ledger import leaf  # noqa: E402

B, DEL = chr(92), chr(0x7F)  # backslash and DEL, spelled out so the expected bytes are easy to read


class JcsTest(unittest.TestCase):
    def test_subset_matches_rfc8785(self):
        # Keys sorted, no whitespace, raw UTF-8; quote, backslash and control characters escaped, DEL not.
        value = 'q"' + B + chr(10) + chr(0x1F) + DEL
        got = leaf.jcs({"b": [1, True, None], "a": {"z": "আসল", "y": value}})
        escaped = "q" + B + '"' + B + B + B + "n" + B + "u001f" + DEL
        self.assertEqual(got, ('{"a":{"y":"' + escaped + '","z":"আসল"},"b":[1,true,null]}').encode("utf-8"))

    def test_refuses_outside_subset(self):
        for bad in (1.5, {"ক": 1}, {1: 1}, 2**53, b"x", chr(0xD800)):
            with self.subTest(bad=ascii(bad)), self.assertRaises((ValueError, UnicodeEncodeError)):
                leaf.jcs(bad)


class LeafTest(unittest.TestCase):
    def test_golden(self):
        meta = {"source_url": "https://mopa.gov.bd/x.pdf", "raw_sha256": "ab" * 32, "prev_version": None}
        meta_json = '{"prev_version":null,"raw_sha256":"' + "ab" * 32 + '","source_url":"https://mopa.gov.bd/x.pdf"}'
        got = leaf.leaf("mopa", "05.00.0000.147.11.014.25/06", date(2026, 1, 6), "cd" * 32, ["2026-01-06", "44"], meta)
        want = ('{"issued_on":"2026-01-06","issuer":"mopa","match_sha256":"' + "cd" * 32
                + '","memo_no":"05.00.0000.147.11.014.25/06","meta_sha256":"'
                + hashlib.sha256(meta_json.encode()).hexdigest() + '","nums":["2026-01-06","44"],"v":1}')
        self.assertEqual(got, want.encode("utf-8"))

    def test_meta_change_changes_leaf(self):
        args = ("mopa", "1.2.3.4.5/6", date(2026, 1, 6), "cd" * 32, [])
        self.assertNotEqual(leaf.leaf(*args, {"label": "OFFICIAL"}), leaf.leaf(*args, {"label": "CORRECTED"}))

    def test_notice_id(self):
        h = "0123456789ab" + "f" * 52
        self.assertEqual(leaf.notice_id("mopa", "05.00.0000.147.11.014.25/06", date(2026, 1, 6), h),
                         "bd/mopa/05.00.0000.147.11.014.25/06/2026-01-06/0123456789ab")
        for issuer, digest in (("mo/pa", h), ("ম", h), ("mopa", h[:12])):
            with self.subTest(issuer=ascii(issuer)), self.assertRaises(ValueError):
                leaf.notice_id(issuer, "1", date(2026, 1, 6), digest)


if __name__ == "__main__":
    unittest.main()
