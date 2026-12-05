"""Phase 0 source survey: fetch up to PER_OFFICE notice attachments per office into data/cache.

Polite by design (plan §5.3): robots.txt honoured, one request at a time DELAY seconds apart,
no retries, every response cached by content hash so a re-run only fetches URLs it lacks.

    python -I src/collect/survey.py [office ...]
"""
import hashlib
import html
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

# shortcut: no contact address yet (plan §5.3 wants one); add it once the team has a project address.
UA = "asol-research-bot/0.1 (phase-0 format survey)"
DELAY = 3.0
PER_OFFICE = 40
MAX_BYTES = 20 * 2**20
CACHE = Path(__file__).resolve().parents[2] / "data" / "cache"

# Provisional five: offices the plan's cited fakes impersonate (S1/S7/S9, S5, S3/S4, S14, S27).
# Re-rank once the impersonation count (§1.4) is done. Dhaka board is left out: its site sits behind a
# browser challenge, which we do not bypass.
OFFICES = {
    "mopa": {
        "name": "Ministry of Public Administration",
        "pages": [f"https://mopa.gov.bd/pages/notification-circulars?page={n}" for n in range(1, 5)],
    },
    "mohpw": {
        "name": "Ministry of Housing and Public Works",
        "pages": [f"https://mohpw.gov.bd/pages/office-orders?page={n}" for n in range(1, 5)],
    },
    "bisecb": {
        "name": "Education Board, Cumilla (exam section)",
        "pages": ["https://web.comillaboard.gov.bd/bisecb/eventsexam"],
        "detail": r"/bisecb/notice_details/",
    },
    "nbr": {
        "name": "National Board of Revenue",
        "pages": ["https://nbr.gov.bd/information-library/publicnotice/eng"],
    },
    "gazette": {
        "name": "Bangladesh Gazette, extraordinary issues (BG Press)",
        "pages": ["https://www.dpp.gov.bd/bgpress/index.php/document/extraordinary_gazettes_monthly/2026-11-01"],
    },
}

ATTACH = re.compile(r'href="([^"]+?\.(?:pdf|jpe?g|png))"', re.I)
SITE_ASSET = re.compile(r"logo|favicon|banner|icon|slider|institute_", re.I)


def attachments(page_html, base):
    out = []
    for h in ATTACH.findall(page_html):
        u = urljoin(base, html.unescape(h))
        # shortcut: images count only under /uploads/ (NBR, Cumilla); New-Portal image notices are missed.
        if SITE_ASSET.search(u) or (not u.lower().endswith(".pdf") and "/uploads/" not in u):
            continue
        out.append(u)
    return list(dict.fromkeys(out))


class Fetcher:
    def __init__(self):
        self.raw = CACHE / "raw"
        self.raw.mkdir(parents=True, exist_ok=True)
        self.manifest = CACHE / "manifest.jsonl"
        self.seen = {}
        if self.manifest.exists():
            for line in self.manifest.read_text(encoding="utf-8").splitlines():
                rec = json.loads(line)
                if rec.get("file"):  # failed fetches are tried again (once) on the next run
                    self.seen[rec["url"]] = rec
        self.client = httpx.Client(headers={"User-Agent": UA}, follow_redirects=True, timeout=60)
        self.robots = {}
        self.last = 0.0

    def get(self, url, kind, office, source=None):
        if url in self.seen:
            rec = self.seen[url]
            return rec, (self.raw / rec["file"]).read_bytes()
        time.sleep(max(0.0, self.last + DELAY - time.monotonic()))
        rec = {"url": url, "kind": kind, "office": office, "source": source,
               "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        body = None
        try:
            with self.client.stream("GET", url) as r:
                rec.update(status=r.status_code, final_url=str(r.url), content_type=r.headers.get("content-type"))
                buf = bytearray()
                for chunk in r.iter_bytes():
                    buf += chunk
                    if len(buf) > MAX_BYTES:
                        raise ValueError(f"larger than {MAX_BYTES} bytes")
                body = bytes(buf)
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"
        finally:
            self.last = time.monotonic()
        if body is not None:
            digest = hashlib.sha256(body).hexdigest()
            (self.raw / digest).write_bytes(body)
            rec.update(sha256=digest, bytes=len(body), file=digest)
            self.seen[url] = rec
        with self.manifest.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec, body

    def allowed(self, url):
        p = urlsplit(url)
        root = f"{p.scheme}://{p.netloc}"
        if root not in self.robots:
            rec, body = self.get(root + "/robots.txt", "robots", None)
            rp = RobotFileParser()
            status = rec.get("status")
            if status is None or status in (401, 403):
                rp.disallow_all = True
            elif status == 200 and "text/plain" in (rec.get("content_type") or ""):
                rp.parse(body.decode("utf-8", "replace").splitlines())
            else:  # 404, or the New Portal's HTML catch-all page: no rules published
                rp.allow_all = True
            self.robots[root] = rp
        ok = self.robots[root].can_fetch(UA, url)
        if not ok:
            print(f"  robots.txt disallows {url}")
        return ok


def survey(office, cfg, f):
    got = []

    def add(urls, source):
        for u in urls:
            if len(got) < PER_OFFICE and u not in got and f.allowed(u):
                got.append(u)
                f.get(u, "attachment", office, source)

    for page in cfg["pages"]:
        if len(got) >= PER_OFFICE or not f.allowed(page):
            continue
        rec, body = f.get(page, "listing", office)
        if not body or rec.get("status") != 200:
            print(f"  {page}: {rec.get('status') or rec.get('error')}")
            continue
        text, base = body.decode("utf-8", "replace"), rec.get("final_url") or page
        if "detail" not in cfg:
            add(attachments(text, base), page)
            continue
        details = dict.fromkeys(urljoin(base, html.unescape(h)) for h in re.findall(r'href="([^"]+)"', text)
                                if re.search(cfg["detail"], h))
        for d in details:
            if len(got) >= PER_OFFICE:
                break
            if f.allowed(d):
                drec, dbody = f.get(d, "detail", office, page)
                if dbody:
                    add(attachments(dbody.decode("utf-8", "replace"), drec.get("final_url") or d), d)
    print(f"{office}: {len(got)} attachments")


if __name__ == "__main__":
    f = Fetcher()
    for office in sys.argv[1:] or OFFICES:
        survey(office, OFFICES[office], f)
