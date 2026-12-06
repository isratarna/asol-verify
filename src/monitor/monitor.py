"""Monitor (plan §4.2 component 8, experiment E8): checks the log and re-fetches its sources. It reports with
evidence and never writes to the log.

    python -I src/monitor/monitor.py log <api base> <log vkey>       # audit the log, check it only grew
    python -I src/monitor/monitor.py sources <api base> [n]          # re-fetch n logged sources (default 20)

Log: the checkpoint's signature, every leaf rehashed to the checkpoint's root (a full audit), and a consistency
proof from the last checkpoint this monitor saw (saved in data/cache/monitor-state.json). A shrunk or rewritten
log is an alarm.

Sources: polite like the collector (src/collect/survey.py): its User-Agent, robots.txt, one request every DELAY
seconds, no retries. One failed fetch is not evidence of removal, so only 404/410 count as REMOVED, and an HTML
page where a PDF was logged (a bot challenge, say) is UNREACHABLE, never CHANGED. Results are appended to
data/cache/monitor.jsonl, never to the collector's manifest.
"""
import hashlib
import json
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

from src.collect.survey import DELAY, MAX_BYTES, UA  # noqa: E402
from src.ledger import merkle, note  # noqa: E402

CACHE = ROOT / "data" / "cache"
STATE = CACHE / "monitor-state.json"
REPORT = CACHE / "monitor.jsonl"
SAME, CHANGED, REMOVED, UNREACHABLE, SKIPPED = "SAME", "CHANGED", "REMOVED", "UNREACHABLE", "SKIPPED_BY_ROBOTS"


def check_log(get, log_vkey, state_path=STATE):
    """get(path) -> response text (raises on HTTP errors). Returns a list of alarms; [] means the log is honest
    as far as this monitor can see."""
    cp = get("/api/checkpoint")
    try:
        body, good = note.open_note(cp, [note.Verifier(log_vkey)])
        if not good:
            raise ValueError("not signed by the pinned log key")
        _, size, root = note.parse_checkpoint(body)
    except ValueError as e:
        return [f"CHECKPOINT_INVALID: {e}"]
    leaves = []
    while len(leaves) < size:
        page = json.loads(get(f"/api/log?start={len(leaves)}&limit=1000"))
        if not page:
            break
        leaves += [r["leaf"].encode("utf-8") for r in page]
    if merkle.root([merkle.leaf_hash(x) for x in leaves[:size]]) != root:
        return [f"LEAVES_DO_NOT_MATCH_ROOT: {len(leaves)} leaves served for a tree of {size}"]
    alarms = []
    seen = json.loads(state_path.read_text()) if state_path.exists() else None
    if seen:
        old, old_root = seen["size"], bytes.fromhex(seen["root"])
        if size < old:
            alarms.append(f"LOG_SHRANK: {old} -> {size}")
        elif size == old and root != old_root:
            alarms.append(f"LOG_REWRITTEN: two roots for size {size}")
        elif size > old:
            proof = [bytes.fromhex(p) for p in json.loads(get(f"/api/consistency?old={old}&new={size}"))["proof"]]
            if not merkle.verify_consistency(old, size, proof, old_root, root):
                alarms.append(f"LOG_REWRITTEN: size {size} is not an extension of size {old}")
    if not alarms:  # an alarm keeps the old state, so it repeats until someone looks
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({"size": size, "root": root.hex(), "checked_at": _now()}))
    return alarms


def classify(logged_sha, logged_is_pdf, status, body):
    """One fetch -> one of SAME, CHANGED, REMOVED, UNREACHABLE."""
    if status in (404, 410):
        return REMOVED
    if status != 200 or body is None:
        return UNREACHABLE
    if hashlib.sha256(body).hexdigest() == logged_sha:
        return SAME
    if logged_is_pdf and body[:5] != b"%PDF-":
        return UNREACHABLE  # an HTML page where the PDF was: a challenge or an error page, not a new version
    return CHANGED


class Fetcher:
    def __init__(self, delay=DELAY, client=None):
        import httpx
        self.client = client or httpx.Client(headers={"User-Agent": UA}, follow_redirects=True, timeout=60)
        self.delay, self.last, self.robots = delay, 0.0, {}

    def get(self, url):
        """(status, body) with body None on any error. One attempt."""
        time.sleep(max(0.0, self.last + self.delay - time.monotonic()))
        try:
            with self.client.stream("GET", url) as r:
                buf = bytearray()
                for chunk in r.iter_bytes():
                    buf += chunk
                    if len(buf) > MAX_BYTES:
                        return r.status_code, None
                return r.status_code, bytes(buf)
        except Exception:  # noqa: BLE001 - any network failure is UNREACHABLE
            return None, None
        finally:
            self.last = time.monotonic()

    def allowed(self, url):
        p = urlsplit(url)
        root = f"{p.scheme}://{p.netloc}"
        if root not in self.robots:
            status, body = self.get(root + "/robots.txt")
            rp = RobotFileParser()
            if status is None or status in (401, 403):
                rp.disallow_all = True
            elif status == 200 and body and not body.lstrip().startswith(b"<"):
                rp.parse(body.decode("utf-8", "replace").splitlines())
            else:  # 404, or an HTML catch-all page: no rules published
                rp.allow_all = True
            self.robots[root] = rp
        return self.robots[root].can_fetch(UA, url)


def check_sources(entries, fetcher, report=REPORT):
    """entries: rows from /api/log (source_url, raw_sha256, version_id). Re-fetches each once; returns results."""
    out = []
    for e in entries:
        url = e["source_url"]
        rec = {"checked_at": _now(), "url": url, "version_id": e["version_id"], "logged_sha256": e["raw_sha256"]}
        if not fetcher.allowed(url):
            rec["result"] = SKIPPED
        else:
            status, body = fetcher.get(url)
            logged_is_pdf = url.lower().endswith(".pdf")
            rec.update(status=status, result=classify(e["raw_sha256"], logged_is_pdf, status, body),
                       fetched_sha256=hashlib.sha256(body).hexdigest() if body is not None else None)
        out.append(rec)
        report.parent.mkdir(parents=True, exist_ok=True)
        with report.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return out


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _api(base):
    import httpx
    client = httpx.Client(base_url=base, timeout=60)

    def get(path):
        r = client.get(path)
        r.raise_for_status()
        return r.text
    return get


if __name__ == "__main__":
    cmd, base = sys.argv[1], sys.argv[2]
    get = _api(base)
    if cmd == "log":
        alarms = check_log(get, sys.argv[3])
        print("\n".join(alarms) or "log OK")
        sys.exit(bool(alarms))
    if cmd == "sources":
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
        rows, start = [], 0
        while page := json.loads(get(f"/api/log?start={start}&limit=1000")):
            rows += page
            start += len(page)
        sample = random.Random(_now()[:10]).sample(rows, min(n, len(rows)))  # a new sample each day
        for r in check_sources(sample, Fetcher()):
            print(r["result"], r["url"])
