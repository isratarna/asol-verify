"""python -m unittest discover -s tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402

from src.bench import baseline_llm as b1  # noqa: E402

KEY = "test-key-not-real"


def client(handler):
    return httpx.Client(headers={"x-goog-api-key": KEY}, transport=httpx.MockTransport(handler))


def reply(obj):
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(obj)}]}}]})


class BaselineTest(unittest.TestCase):
    def test_ask_sends_the_key_in_a_header_only_and_reads_the_reply(self):
        seen = []

        def handler(req):
            seen.append(req)
            return reply({"real": False, "suspect_text": "১২৫"})
        out = b1.ask(client(handler), "some-model", b"\xff\xd8jpeg", "image/jpeg")
        self.assertEqual(out, {"real": False, "suspect_text": "১২৫"})
        self.assertNotIn(KEY, str(seen[0].url))
        self.assertEqual(seen[0].headers["x-goog-api-key"], KEY)
        self.assertEqual(json.loads(seen[0].content)["generationConfig"]["temperature"], 0)

    def test_errors_are_named_by_status_without_the_key(self):
        out = b1.ask(client(lambda req: httpx.Response(429, text=KEY)), "m", b"x", "image/png")
        self.assertEqual(out, {"error": "HTTP 429"})
        self.assertEqual(b1.ask(client(lambda req: reply({"verdict": "REAL"})), "m", b"x", "image/png"),
                         {"error": "unparseable"})

    def test_collect_resumes_and_retries_only_errors(self):
        calls = []

        def handler(req):
            calls.append(1)
            return reply({"real": True, "suspect_text": ""}) if len(calls) > 1 else httpx.Response(500)
        items = [(("a", "GENUINE", None), lambda: b"x", "image/jpeg"),
                 (("a", "TAMPERED", ["12", "13"]), lambda: b"y", "image/jpeg")]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "rec.json"
            rec = b1.collect(client(handler), "m", items, path, pause=0)
            self.assertEqual([x["reply"].get("error") for x in rec["replies"]], ["HTTP 500", None])
            rec = b1.collect(client(handler), "m", items, path, pause=0)  # only the failed one is asked again
            self.assertEqual(len(calls), 3)
            self.assertEqual([x["reply"].get("real") for x in rec["replies"]], [True, True])

    def test_score(self):
        rec = {"model": "m", "replies": [
            {"key": ["a", "GENUINE", None], "reply": {"real": False, "suspect_text": ""}},
            {"key": ["b", "GENUINE", None], "reply": {"error": "HTTP 429"}},
            {"key": ["a", "TAMPERED", ["12", "13"]], "reply": {"real": False, "suspect_text": "তারিখ ১৩"}},
            {"key": ["b", "TAMPERED", ["40", "50"]], "reply": {"real": True, "suspect_text": ""}}]}
        s = b1.score(rec)
        self.assertEqual([s[k]["n"] for k in ("false_verified", "false_red", "altered_recall",
                                              "altered_with_right_words", "errors")], [1, 1, 1, 1, 1])
        self.assertIn("| B1 m (?) | 1 / 2 (50.0%) |", b1.table(rec))


if __name__ == "__main__":
    unittest.main()
