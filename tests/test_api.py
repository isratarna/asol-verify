"""python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.testclient import TestClient  # noqa: E402

from test_engine import NOTICE  # noqa: E402
from test_matcher import store  # noqa: E402

from src.api.app import create_app  # noqa: E402


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.s = store(NOTICE)
        self.c = TestClient(create_app(self.s))

    def test_check_text(self):
        r = self.c.post("/api/check", data={"text": NOTICE})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["verdict"], "MATCHES_OFFICIAL")

    def test_lookup_and_notice(self):
        found = self.c.get("/api/lookup", params={"memo": "০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬"}).json()["notices"]
        self.assertEqual(len(found), 1)
        n = self.c.get(f"/api/notice/{found[0]['version_id']}").json()
        self.assertEqual((n["tree_size"], n["proof"]), (1, []))
        self.assertIn('"memo_no":"05.00.0000.147.11.014.25/06"', n["leaf"])

    def test_qr_receipt(self):
        vid = self.s.current()[0]["version_id"]
        r = self.c.get(f"/api/qr/{vid}").json()
        self.assertTrue(r["svg"].startswith("<svg"))
        self.assertLessEqual(r["bytes"], 700)
        from src.ledger import qr
        self.assertEqual(qr.unpack(qr.b45decode(r["payload"]))["memo_no"], "05.00.0000.147.11.014.25/06")

    def test_portable_qr_needs_a_cosigned_checkpoint_for_this_tree(self):
        from src.api import app as api
        vid = self.s.current()[0]["version_id"]
        cosigned = api.COSIGNED
        api.COSIGNED = Path(__file__).parent / "no-such-checkpoint.txt"
        try:
            self.assertEqual(self.c.get(f"/api/qr/{vid}", params={"portable": True}).status_code, 409)
        finally:
            api.COSIGNED = cosigned

    def test_checks_are_limited_per_client(self):
        from src.api.app import CHECKS_PER_MINUTE
        codes = [self.c.post("/api/check", data={"text": "x"}).status_code for _ in range(CHECKS_PER_MINUTE + 1)]
        self.assertEqual((codes[0], codes[-1]), (200, 429))

    def test_results_name_the_witnessed_checkpoint(self):
        import json
        import tempfile
        from test_qr import LOG, W1, W2, fixture
        from src.api.app import witnessed
        _, cp, _, _ = fixture()  # 5 leaves, cosigned at 1765000000 and 1765000001
        with tempfile.TemporaryDirectory() as d:
            c, p = Path(d) / "cosigned.txt", Path(d) / "pins.json"
            c.write_text(cp, encoding="utf-8")
            p.write_text(json.dumps({"log_vkeys": [LOG.vkey], "witness_vkeys": [W1.vkey, W2.vkey], "quorum": 2}))
            self.assertEqual(witnessed(c, p), {"size": 5, "witnesses": ["witness.test/w1", "witness.test/w2"],
                                               "cosigned_at": "2025-12-06T05:46+00:00"})
            p.write_text(json.dumps({"log_vkeys": [LOG.vkey], "witness_vkeys": [W1.vkey], "quorum": 2}))
            self.assertIsNone(witnessed(c, p))  # below the quorum of pinned witnesses: claim nothing

    def test_not_current_names_the_later_notice(self):
        from test_engine import version
        s = store(NOTICE)
        s.append(version("bd/mopa/later", text=NOTICE.replace("২৫.০৬", "২৫.০৯")))
        s.close(s.current()[0]["notice_id"], "2026-11-01", "CANCELLED_BY:bd/mopa/later", "2026-12-06T07:00:00+00:00")
        r = TestClient(create_app(s)).post("/api/check", data={"text": NOTICE}).json()
        self.assertEqual(r["verdict"], "NOT_CURRENT")
        self.assertEqual(r["later"]["notice_id"], "bd/mopa/later")

    def test_bad_uploads(self):
        self.assertEqual(self.c.post("/api/check", files={"file": ("x.txt", b"hello")}).status_code, 415)
        self.assertEqual(self.c.post("/api/check", files={"file": ("x.png", b"\x89PNG\r\n\x1a\nbroken")}).status_code,
                         422)
        self.assertEqual(self.c.post("/api/check").status_code, 400)


if __name__ == "__main__":
    unittest.main()
