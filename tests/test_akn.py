"""python -m unittest discover -s tests"""
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_engine import NOTICE, version  # noqa: E402

from src.ledger import akn, merkle  # noqa: E402
from src.ledger.store import Store  # noqa: E402

A = "{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}"


class AknTest(unittest.TestCase):
    def test_notice_exports_as_an_akn_doc(self):
        s = Store()
        s.append(version("bd/mopa/a", text=NOTICE + "\n<script> & co"))
        row = s.current()[0]
        root = ET.fromstring(akn.export(row).split("?>", 1)[1])  # parses: markup in the text is escaped
        doc = root.find(A + "doc")
        self.assertEqual(root.tag, A + "akomaNtoso")
        self.assertEqual(doc.find(f"{A}meta/{A}identification/{A}FRBRWork/{A}FRBRnumber").get("value"), row["memo_no"])
        uri = doc.find(f"{A}meta/{A}identification/{A}FRBRWork/{A}FRBRuri").get("value")
        self.assertTrue(uri.startswith(f"/akn/bd/doc/") and "/mopa/" in uri and "//" not in uri, uri)
        body = [p.text for p in doc.find(A + "mainBody")]
        self.assertEqual(body[-1], "<script> & co")
        leaf = [e.text for e in doc.find(f"{A}meta/{A}proprietary") if e.tag.endswith("leafSha256")]
        self.assertEqual(leaf, [merkle.leaf_hash(row["leaf"]).hex()])


if __name__ == "__main__":
    unittest.main()
