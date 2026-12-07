"""python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import ingest  # noqa: E402

INDEX = {f"u{i}": {"title": f"নং {code}.00.0000.{i:03d}.11.014.25-{i}", "ministry": ministry}
         for i, (code, ministry) in enumerate(
             [("05", "Ministry of Public Administration")] * 3 + [("25", "Ministry of Housing & Public Works")] * 3 +
             [("08", "Ministry of Finance")] * 2 + [("08", "National Board of Revenue (NBR)")] * 2 +
             [("07", "Ministry of Finance")] * 2)}


class IssuerTest(unittest.TestCase):
    def test_one_office_one_code_whatever_the_spelling(self):
        self.assertEqual(ingest.issuer_by_name("Ministry of Housing & Public Works"), "mohpw")
        self.assertEqual(ingest.issuer_by_name("National Board of Revenue (NBR)"), "nbr")
        self.assertEqual(ingest.issuer_by_name("Cabinet Division"), "cabinet-division")

    def test_codes_are_learnt_only_where_clear(self):
        # 08 is mixed (Finance and NBR) and 07 has too few listings: neither is attributed.
        self.assertEqual(ingest.ministry_codes(INDEX), {"05": "mopa", "25": "mohpw"})

    def test_a_reposted_circular_is_issued_by_its_own_office(self):
        codes = ingest.ministry_codes(INDEX)
        site = {"office": "mohpw"}
        self.assertEqual(ingest.issuer_of(site, None, "05.00.0000.146.25.005.21/552", codes), "mopa")
        self.assertEqual(ingest.issuer_of(site, None, "25.00.0000.000.013.12.0006.25/99", codes), "mohpw")
        self.assertEqual(ingest.issuer_of({"office": "nbr"}, None, "08.01.0000.069.09.008.23/88", codes), "nbr")
        self.assertEqual(ingest.issuer_of({"office": "bisecb"}, None, "উমা/পরী/2026/2176", codes), "bisecb")
        gazette = {"office": "gazette"}
        self.assertEqual(ingest.issuer_of(gazette, {"ministry": "Ministry of Housing & Public Works"},
                                          "05.00.0000.1.2/3", codes), "mohpw")  # the listing decides


if __name__ == "__main__":
    unittest.main()
