"""python -m unittest discover -s tests"""
import collections
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_engine import NOTICE, version  # noqa: E402

from src import ingest  # noqa: E402
from src.ledger import merkle  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.normalize import canon  # noqa: E402

AT = "2026-12-08T09:00:00+00:00"


def reading(text, fp="g" * 16, nf=2):
    pages = [[{"text": t, "conf": 95.0} for t in text.split()]]
    return lambda row: (text, pages, fp, nf, None)


def logged():
    s = Store()
    s.append(version("bd/mopa/a"))
    s.close("bd/mopa/a", None, "AMENDED_BY:bd/mopa/b", "2026-12-06T07:00:00+00:00")
    return s


class RereadTest(unittest.TestCase):
    def test_new_reading_is_a_new_version_with_status_carried_over(self):
        s = logged()
        before, old_root = s.size(), s.root()
        text = NOTICE + " ।"  # a new model reads one more mark
        counts = ingest.reread(s, AT, read=reading(text), counts=collections.Counter())
        self.assertEqual(counts["re-read: new version"], 1)
        cur = s.current("notice_id = ?", ("bd/mopa/a",))[0]
        self.assertEqual((cur["ocr_fingerprint"], cur["noise_filter"], cur["recorded_from"]), ("g" * 16, 2, AT))
        self.assertEqual((cur["status_reason"], cur["valid_to"], cur["valid_from"]),
                         ("AMENDED_BY:bd/mopa/b", None, "2026-10-01"))  # a re-reading, not an amendment
        self.assertEqual(cur["text_sha256"], canon.sha256(text))
        self.assertEqual(len(s.history("bd/mopa/a")), 3)
        hashes = s.leaf_hashes()  # the log only grew: the old checkpoint is a prefix of the new one
        self.assertTrue(merkle.verify_consistency(before, s.size(), merkle.consistency_proof(before, hashes),
                                                  old_root, s.root()))
        again = ingest.reread(s, "2026-12-09T09:00:00+00:00", read=reading(text),
                              counts=collections.Counter())
        self.assertEqual((again["re-read: new version"], s.size()), (0, before + 1))  # nothing left to re-read

    def test_reading_that_names_another_memo_is_held(self):
        s = logged()
        size = s.size()
        counts = ingest.reread(s, AT, read=reading(NOTICE.replace("২৫.০৬", "২৫.০৯")), counts=collections.Counter())
        self.assertEqual((counts["re-read: held, older reading stays current"], s.size()), (1, size))

    def test_handled_files_and_urls(self):
        s = logged()
        s.review("cd" * 32, "https://example.test/h.pdf", "mopa", None, None, ["V2_NO_MEMO"], NOTICE, AT)
        s.add_source(s.current()[0], "https://example.test/reprint.pdf", "ef" * 32, AT, None)
        self.assertEqual(s.raws(), {"ab" * 32, "cd" * 32, "ef" * 32})
        self.assertEqual(s.urls(), {"https://example.test/n.pdf": "bd/mopa/a",
                                    "https://example.test/reprint.pdf": "bd/mopa/a"})


class JournalReplayTest(unittest.TestCase):
    """V8 for an updated log: the base and each update re-run from the journal must give its roots."""

    def journal(self):
        def base(at):
            return logged()

        def apply(store, at):
            store.append(version(f"bd/mopa/{at}"))
            return store, None, None
        b = base(None)
        lines = [ingest.journal_line("2026-12-01T00:00:00+00:00", (0, merkle.root([]).hex()), b, base=True)]
        for at in ("2026-12-02T00:00:00+00:00", "2026-12-03T00:00:00+00:00"):
            before = (b.size(), b.root().hex())
            apply(b, at)
            lines.append(ingest.journal_line(at, before, b))
        for e in lines:
            e["dirty"] = False  # the test runs on whatever the working tree is
        return lines, base, apply

    def test_replay_gives_the_journalled_roots(self):
        lines, base, apply = self.journal()
        self.assertIsNone(ingest.replay_journal(lines, base, apply, same_code=lambda c: True))

    def test_replay_refuses_what_it_cannot_reproduce(self):
        lines, base, apply = self.journal()
        wrong = [*lines[:2], {**lines[2], "root_after": "00" * 32}]
        self.assertIn("the journal says", ingest.replay_journal(wrong, base, apply, same_code=lambda c: True))
        self.assertIn("check it out", ingest.replay_journal(lines, base, apply, same_code=lambda c: False))
        self.assertIn("OCR models", ingest.replay_journal(lines, base, apply, same_code=lambda c: True,
                                                          fingerprint="0" * 16))
        self.assertIn("uncommitted", ingest.replay_journal([{**lines[0], "dirty": True}], base, apply,
                                                           same_code=lambda c: True))
        self.assertIn("base build", ingest.replay_journal(lines[1:], base, apply, same_code=lambda c: True))


if __name__ == "__main__":
    unittest.main()
