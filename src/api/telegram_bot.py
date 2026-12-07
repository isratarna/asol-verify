"""Telegram bot (plan C6, P1): forward a screenshot, a PDF or the text of a notice, get the verdict.

    TELEGRAM_BOT_TOKEN=... python -I src/api/telegram_bot.py      # long polling; run src/ingest.py first

The same store, matcher and wording (src/web/src/i18n.json) as the web app. A file is read into memory, checked
and dropped: nothing a user sends is stored or logged, and only counts are printed. The token is never printed:
an HTTP error names the URL, and the URL holds the token, so errors are reported by type only.
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

import httpx  # noqa: E402

from src.api.app import MAX_UPLOAD  # noqa: E402
from src.ingest import DB, lookup  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.match import matcher  # noqa: E402

API = "https://api.telegram.org"
WORDS = json.loads((ROOT / "src" / "web" / "src" / "i18n.json").read_text(encoding="utf-8"))
MAX_DIFF = 10  # rows in one reply; Telegram caps a message at 4096 characters
PER_MINUTE = 5  # checks per chat; one large scan takes seconds of OCR, and messages are handled one at a time
HELP = ("নোটিশের স্ক্রিনশট, PDF বা লেখা পাঠান; আসল দাপ্তরিক নোটিশের সাথে মিলিয়ে দেখা হবে। "
        "স্মারক নম্বর দিয়ে খুঁজতে: /memo <নম্বর>\n"
        "Send a screenshot, PDF or the text of a notice to check it against the official one. "
        "To look up a memo number: /memo <number>\n\n"
        "আসল আপনার পাঠানো কিছুই সংরক্ষণ করে না; তবে এই চ্যাটের বার্তা টেলিগ্রাম নিজে রাখে। "
        "Asol keeps nothing you send; Telegram itself keeps the messages in this chat.\n\n"
        f"{WORDS['MEANING']['bn']}\n{WORDS['MEANING']['en']}")


def both(w):
    return f"{w['bn']} · {w['en']}"


def reply_text(result):
    """One verdict as a chat message, the way the web app shows it (src/web/src/App.tsx, Verdict)."""
    found = result["verdict"] == "CANT_VERIFY" and result.get("notice") and result.get("diff")
    v = WORDS["FOUND_COMPARE"] if found else WORDS["VERDICTS"][result["verdict"]]
    lines = [f"{v['icon']} {both(v)}"]
    if result.get("reason") in WORDS["REASONS"]:
        lines.append(both(WORDS["REASONS"][result["reason"]]))
    n = result.get("notice")
    if n:
        lines += ["", f"দাপ্তরিক নোটিশ · Official notice: {n['memo_no']} ({n['issued_on']})", n["source_url"]]
        if n.get("status_reason"):
            lines.append(f"অবস্থা · Status: {n['status_reason']}")
    diff = result.get("diff") or []
    if diff:
        lines += ["", f"{len(diff)} জায়গায় পার্থক্য · differs in {len(diff)} place{'s' if len(diff) > 1 else ''}"]
        for d in diff[:MAX_DIFF]:
            unclear = " (অস্পষ্ট · unclear)" if d.get("confidence") is not None and d["confidence"] < 80 else ""
            lines.append(f"• {d['official'] or '—'} → {d['shown'] or '—'}{unclear}")
        if len(diff) > MAX_DIFF:
            lines.append(f"… +{len(diff) - MAX_DIFF}")
    for f in result.get("red_flags") or []:
        lines.append(f"⚠️ {both(WORDS['FLAGS'][f])}" if f in WORDS["FLAGS"] else f"⚠️ {f}")
    return "\n".join(lines)[:4096]


def memo_text(store, query):
    found, held = lookup(store, query[:200])
    if not found and not held:
        return "এই স্মারক নম্বরে কোনো দাপ্তরিক নোটিশ লগে নেই। · No logged notice has this memo number."
    lines = []
    for r in found:
        _, in_force = store.status_as_of(r["notice_id"], time.strftime("%Y-%m-%d"))
        state = "কার্যকর · in force" if in_force else f"কার্যকর নয় · not in force ({r['status_reason'] or 'expired'})"
        lines += [f"✅ {r['memo_no']} ({r['issued_on']}) · {state}", r["source_url"]]
    for r in held:
        lines += [f"⏳ যাচাইয়ের অপেক্ষায় · held for review: {r['source_url']}"]
    return "\n".join(lines)[:4096]


class Bot:
    def __init__(self, token, store, client=None):
        self.token, self.store = token, store
        self.client = client or httpx.Client(timeout=60)
        self.recent = {}  # chat id -> times of its recent checks (memory only)

    def call(self, method, **params):
        r = self.client.post(f"{API}/bot{self.token}/{method}", json=params)
        body = r.json()
        if not body.get("ok"):
            raise RuntimeError(f"{method}: {body.get('description', r.status_code)}")
        return body["result"]

    def download(self, file_id, size):
        """The file's bytes, or None if it is too large. Checked before and while downloading."""
        if size and size > MAX_UPLOAD:
            return None
        path = self.call("getFile", file_id=file_id)["file_path"]
        data = bytearray()
        with self.client.stream("GET", f"{API}/file/bot{self.token}/{path}") as r:
            for chunk in r.iter_bytes():
                data += chunk
                if len(data) > MAX_UPLOAD:
                    return None
        return bytes(data)

    def allow(self, chat, now=None):
        """At most PER_MINUTE checks (OCR or matching) per chat in any 60 s; help and /memo are not counted."""
        now = time.monotonic() if now is None else now
        recent = [t for t in self.recent.get(chat, []) if now - t < 60]
        self.recent[chat] = recent + [now] if len(recent) < PER_MINUTE else recent
        return len(recent) < PER_MINUTE

    def handle(self, msg):
        """The reply to one message, or None for messages that are not for us."""
        text = msg.get("text") or ""
        if text.startswith(("/start", "/help")):
            return HELP
        if text.startswith("/memo"):
            return memo_text(self.store, text[5:].strip()) if text[5:].strip() else HELP
        doc = msg.get("document")
        photo = (msg.get("photo") or [None])[-1]  # Telegram lists sizes smallest first
        if (doc or photo or text.strip()) and not self.allow(msg.get("chat", {}).get("id")):
            return f"অনুগ্রহ করে এক মিনিট অপেক্ষা করুন · Please wait a minute ({PER_MINUTE} checks a minute per chat)."
        if doc or photo:
            f = doc or photo
            data = self.download(f["file_id"], f.get("file_size"))
            if data is None:
                return "ফাইলটি খুব বড় (১৫ MB পর্যন্ত) · The file is too large (15 MB at most)."
            try:
                return reply_text(matcher.check_file(self.store, data))
            except matcher.UnsupportedFile:
                return "PDF, PNG বা JPEG পাঠান · Send a PDF, PNG or JPEG."
            except ValueError:
                return "ফাইলটি পড়া যায়নি · The file could not be read."
        if text.strip():
            return reply_text(matcher.check_text(self.store, text[:100_000]))
        return None

    def run(self):
        # shortcut: one message at a time, so a large scan being OCR'd delays everyone; add a worker pool before
        # the public beta (plan, days 31-60)
        offset, served = 0, 0
        while True:
            try:
                updates = self.call("getUpdates", offset=offset, timeout=50, allowed_updates=["message"])
            except Exception as e:  # by type only: the message would hold the URL, and the URL the token
                print(f"getUpdates failed: {type(e).__name__}; retrying in 10 s", file=sys.stderr)
                time.sleep(10)
                continue
            for u in updates:
                offset = u["update_id"] + 1
                msg = u.get("message")
                if not msg:
                    continue
                try:
                    reply = self.handle(msg)
                    if reply:
                        self.call("sendMessage", chat_id=msg["chat"]["id"], text=reply,
                                  reply_to_message_id=msg["message_id"], link_preview_options={"is_disabled": True})
                        served += 1
                except Exception as e:
                    print(f"message failed: {type(e).__name__}", file=sys.stderr)
            if updates:
                print(f"served {served}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        sys.exit("set TELEGRAM_BOT_TOKEN (from @BotFather); it is read from the environment, never from a file here")
    if not DB.exists():
        sys.exit("no log yet: run src/ingest.py")
    Bot(token, Store(str(DB))).run()
