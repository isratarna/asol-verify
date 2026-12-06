"""python -m unittest discover -s tests

E8 (plan §6.2) on a local mirror: planted edits, removals and a challenge page; and a log that grows, forks,
shrinks or serves leaves that do not match its checkpoint. No live site is fetched.
"""
import functools
import hashlib
import http.server
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.testclient import TestClient  # noqa: E402
from test_engine import NOTICE, version  # noqa: E402
from test_qr import LOG, ORIGIN  # noqa: E402

from src.api.app import create_app  # noqa: E402
from src.ledger import note  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.monitor import monitor as mon  # noqa: E402


def grown(n, tag=""):
    s = Store()
    for i in range(n):
        s.append(version(f"bd/mopa/{i}", text=NOTICE + " " * i + tag))
    return s


def api(store, checkpoint_of=None):
    """The API over store, with its checkpoint signed for checkpoint_of (default: the same store)."""
    client = TestClient(create_app(store))
    cp_store = checkpoint_of or store

    def get(path):
        if path == "/api/checkpoint":
            return note.sign(note.checkpoint(ORIGIN, cp_store.size(), cp_store.root()), LOG)
        r = client.get(path)
        r.raise_for_status()
        return r.text
    return get


class LogMonitorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name) / "state.json"

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, get):
        return mon.check_log(get, LOG.vkey, self.state)

    def test_growing_log_is_fine(self):
        self.assertEqual(self.check(api(grown(3))), [])
        self.assertEqual(self.check(api(grown(7))), [])
        self.assertEqual(self.check(api(grown(7))), [])

    def test_rewritten_or_shrunk_log_raises_an_alarm(self):
        self.assertEqual(self.check(api(grown(5))), [])
        self.assertTrue(self.check(api(grown(5, "x")))[0].startswith("LOG_REWRITTEN"))
        self.assertTrue(self.check(api(grown(8, "x")))[0].startswith("LOG_REWRITTEN"))
        self.assertTrue(self.check(api(grown(3)))[0].startswith("LOG_SHRANK"))
        self.assertEqual(self.check(api(grown(8))), [])  # the honest log, grown, is still consistent

    def test_leaves_must_rebuild_the_signed_root(self):
        self.assertTrue(self.check(api(grown(4, "x"), checkpoint_of=grown(4)))[0].startswith("LEAVES_DO_NOT"))

    def test_checkpoint_needs_the_pinned_key(self):
        bad = note.Signer(ORIGIN, b"\x05" * 32)
        s = grown(2)
        get = api(s)
        self.assertTrue(mon.check_log(lambda p: note.sign(note.checkpoint(ORIGIN, s.size(), s.root()), bad)
                                      if p == "/api/checkpoint" else get(p), LOG.vkey, self.state)[0]
                        .startswith("CHECKPOINT_INVALID"))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class SourceMonitorTest(unittest.TestCase):
    def test_mirror_with_planted_changes(self):
        with tempfile.TemporaryDirectory() as d:
            site = Path(d)
            (site / "private").mkdir()
            files = {"same.pdf": b"%PDF-1.7 same", "edited.pdf": b"%PDF-1.7 edited", "challenge.pdf": b"<html>",
                     "private/x.pdf": b"%PDF-1.7 x"}
            for name, body in files.items():
                (site / name).write_bytes(body)
            (site / "robots.txt").write_text("User-agent: *\nDisallow: /private/\n")
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=d))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                base = f"http://127.0.0.1:{server.server_port}/"
                logged = {"same.pdf": b"%PDF-1.7 same", "edited.pdf": b"%PDF-1.7 original",
                          "gone.pdf": b"%PDF-1.7 gone", "challenge.pdf": b"%PDF-1.7 c", "private/x.pdf": b"%PDF-1.7 x"}
                entries = [{"source_url": base + k, "raw_sha256": hashlib.sha256(v).hexdigest(), "version_id": k}
                           for k, v in logged.items()]
                out = mon.check_sources(entries, mon.Fetcher(delay=0), Path(d) / "report.jsonl")
            finally:
                server.shutdown()
            self.assertEqual({r["version_id"]: r["result"] for r in out},
                             {"same.pdf": mon.SAME, "edited.pdf": mon.CHANGED, "gone.pdf": mon.REMOVED,
                              "challenge.pdf": mon.UNREACHABLE, "private/x.pdf": mon.SKIPPED})
            self.assertEqual(len((Path(d) / "report.jsonl").read_text().splitlines()), 5)

    def test_classify_never_calls_one_failure_a_removal(self):
        self.assertEqual(mon.classify("x", True, None, None), mon.UNREACHABLE)
        self.assertEqual(mon.classify("x", True, 503, b""), mon.UNREACHABLE)
        self.assertEqual(mon.classify("x", True, 403, b""), mon.UNREACHABLE)
        self.assertEqual(mon.classify("x", True, 410, b""), mon.REMOVED)


if __name__ == "__main__":
    unittest.main()
