"""python -m unittest discover -s tests   (no network: Telegram is a mock transport)"""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import httpx  # noqa: E402

from test_engine import NOTICE  # noqa: E402
from test_matcher import store  # noqa: E402

from src.api import telegram_bot  # noqa: E402
from src.api.telegram_bot import Bot, reply_text  # noqa: E402

TOKEN = "123:secret"


def fake_telegram(files):
    """Bot API stand-in: getFile and file downloads from `files`; records every call."""
    calls = []

    def handler(req):
        calls.append(req)
        path = req.url.path
        if path.endswith("/getFile"):
            fid = json.loads(req.content)["file_id"]
            return httpx.Response(200, json={"ok": True, "result": {"file_path": f"photos/{fid}"}})
        if "/file/" in path:
            return httpx.Response(200, content=files[path.rsplit("/", 1)[1]])
        return httpx.Response(200, json={"ok": True, "result": True})
    return httpx.Client(transport=httpx.MockTransport(handler)), calls


class TelegramTest(unittest.TestCase):
    def setUp(self):
        self.s = store(NOTICE)

    def test_text_gets_the_web_apps_verdict(self):
        bot = Bot(TOKEN, self.s, fake_telegram({})[0])
        reply = bot.handle({"text": NOTICE})
        self.assertTrue(reply.startswith("✅ সরকারি নোটিশের সাথে মিলেছে · Matches official"))
        self.assertIn("05.00.0000.147.11.014.25/06", reply)

    def test_altered_reply_names_the_words(self):
        altered = {"verdict": "ALTERED", "reason": "CRITICAL_WORDS_DIFFER", "red_flags": ["WEEKDAY_DOES_NOT_MATCH_DATE"],
                   "notice": {"memo_no": "m", "issued_on": "2026-10-01", "source_url": "https://x.test/n.pdf"},
                   "diff": [{"official": "১০", "shown": "২০", "confidence": 95.0}]}
        reply = reply_text(altered)
        self.assertIn("🔴 পরিবর্তিত · Altered", reply)
        self.assertIn("• ১০ → ২০", reply)
        self.assertIn("বার ও তারিখ মেলে না", reply)
        found = reply_text({**altered, "verdict": "CANT_VERIFY", "reason": "POSSIBLE_DIFFERENCE_COMPARE_YOURSELF"})
        self.assertTrue(found.startswith("🔎 দাপ্তরিক নোটিশ পাওয়া গেছে"))  # evidence, never a claim

    def test_memo_lookup_and_help(self):
        bot = Bot(TOKEN, self.s, fake_telegram({})[0])
        self.assertIn("in force", bot.handle({"text": "/memo ০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬"}))
        self.assertIn("No logged notice", bot.handle({"text": "/memo 99.99"}))
        self.assertIn("/memo", bot.handle({"text": "/start"}))
        self.assertIn("Telegram itself keeps", bot.handle({"text": "/help"}))
        self.assertIsNone(bot.handle({"sticker": {}}))

    def test_files_are_sniffed_and_capped(self):
        client, calls = fake_telegram({"t": b"hello", "png": b"\x89PNG\r\n\x1a\nbroken", "big": b"x"})
        bot = Bot(TOKEN, self.s, client)
        self.assertIn("Send a PDF, PNG or JPEG", bot.handle({"document": {"file_id": "t", "file_size": 5}}))
        self.assertIn("could not be read", bot.handle({"photo": [{"file_id": "t"}, {"file_id": "png"}]}))  # largest
        n = len(calls)
        self.assertIn("too large", bot.handle({"document": {"file_id": "big", "file_size": telegram_bot.MAX_UPLOAD + 1}}))
        self.assertEqual(len(calls), n)  # refused before asking Telegram for the file

    def test_checks_are_limited_per_chat(self):
        bot = Bot(TOKEN, self.s, fake_telegram({})[0])
        for _ in range(telegram_bot.PER_MINUTE):
            self.assertIn("Matches official", bot.handle({"text": NOTICE, "chat": {"id": 1}}))
        self.assertIn("Please wait", bot.handle({"text": NOTICE, "chat": {"id": 1}}))
        self.assertIn("Matches official", bot.handle({"text": NOTICE, "chat": {"id": 2}}))  # another chat
        self.assertIn("/memo", bot.handle({"text": "/help", "chat": {"id": 1}}))  # help is not a check
        self.assertTrue(bot.limit.allow(1, now=10**9))  # a minute later

    def test_messages_are_handled_at_once(self):
        import threading
        polls, sent = [], []

        def handler(req):
            if req.url.path.endswith("/getUpdates"):
                polls.append(1)
                if len(polls) > 1:
                    raise KeyboardInterrupt  # stops run() once the first batch is handed out
                msgs = [{"update_id": i, "message": {"message_id": i, "chat": {"id": i}, "text": "x"}} for i in (1, 2)]
                return httpx.Response(200, json={"ok": True, "result": msgs})
            sent.append(json.loads(req.content)["chat_id"])
            return httpx.Response(200, json={"ok": True, "result": True})
        bot = Bot(TOKEN, self.s, httpx.Client(transport=httpx.MockTransport(handler)))
        both = threading.Barrier(2, timeout=5)  # one at a time, the first would wait here alone and fail
        bot.handle = lambda msg: both.wait() is not None and "ok"
        with self.assertRaises(KeyboardInterrupt):
            bot.run()
        self.assertEqual(sorted(sent), [1, 2])

    def test_errors_never_print_the_token(self):
        def boom(req):
            raise httpx.ConnectError(f"cannot reach {req.url}")  # as httpx does: the URL holds the token

        def stop(seconds):
            raise KeyboardInterrupt
        bot = Bot(TOKEN, self.s, httpx.Client(transport=httpx.MockTransport(boom)))
        err, sleep = io.StringIO(), telegram_bot.time.sleep
        telegram_bot.time.sleep = stop
        try:
            with contextlib.redirect_stderr(err), self.assertRaises(KeyboardInterrupt):
                bot.run()
        finally:
            telegram_bot.time.sleep = sleep
        self.assertIn("getUpdates failed: ConnectError", err.getvalue())
        self.assertNotIn("secret", err.getvalue())


if __name__ == "__main__":
    unittest.main()
