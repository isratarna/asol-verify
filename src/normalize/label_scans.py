"""Label scans by hand: the ground truth ocr_check needs for scans, which no listing covers.

    python -I src/normalize/label_scans.py        # then open http://127.0.0.1:8765

Shows each cached scan (probe buckets "scanned" and "ocr-layer") beside what OCR read: memo number and notice
date. Confirm or correct, then save. Each answer is appended to data/fixtures/scan_labels.jsonl; the last
answer for a file wins. Files come in a fixed random order, so the first N labelled are a random sample.
Rerun any time to continue.
"""
import html
import json
import random
import sys
import unicodedata
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # runs under -I

import pymupdf

from src.compiler import dates, memo
from src.normalize import ocr
from src.normalize.probe import probe

ROOT = ocr.ROOT
RAW = ROOT / "data" / "cache" / "raw"
OUT = ROOT / "data" / "fixtures" / "scan_labels.jsonl"
BUCKETS = ("scanned", "ocr-layer")
STATUSES = ("ok", "no_memo", "unreadable")
PORT = 8765


def scans():
    shas = set()
    for line in (ROOT / "data" / "cache" / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("kind") == "attachment" and r.get("file") and (RAW / r["file"]).read_bytes()[:5] == b"%PDF-":
            shas.add(r["file"])
    out = sorted(s for s in shas if probe((RAW / s).read_bytes())["bucket"] in BUCKETS)
    random.Random(0).shuffle(out)
    return out


def labels():
    if not OUT.exists():
        return {}
    return {r["sha"]: r for r in map(json.loads, OUT.read_text(encoding="utf-8").splitlines())}


def guess(sha):
    """What OCR read: the first memo key and the notice's dual date."""
    text = unicodedata.normalize("NFC", ocr.text(ocr.ocr_pdf((RAW / sha).read_bytes())["pages"]))
    found = memo.find_memos(text)
    d = dates.notice_date(text)
    return (found[0].key if found else ""), (d.isoformat() if d else "")


def parse_label(form, known):
    """Form fields -> a label row, or ValueError. The form comes from a browser: check every field."""
    one = lambda k: (form.get(k) or [""])[0].strip()  # noqa: E731
    sha, status, memo_text, day = one("sha"), one("status"), one("memo"), one("date")
    if sha not in known:
        raise ValueError("unknown file")
    if status not in STATUSES:
        raise ValueError("bad status")
    if len(memo_text) > 120:
        raise ValueError("memo too long")
    if status == "ok":
        if not memo.find_memos(unicodedata.normalize("NFC", memo_text)):
            raise ValueError("the memo number does not parse; check it, or choose 'no memo printed'")
        date.fromisoformat(day) if day else None  # raises ValueError on a malformed date
    return {"sha": sha, "status": status, "memo": memo_text if status == "ok" else "",
            "date": day if status == "ok" else "", "ocr_memo": one("ocr_memo"), "ocr_date": one("ocr_date"),
            "labelled_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}


PAGE = """<!DOCTYPE html><html lang="bn"><head><meta charset="utf-8"><title>Scan labels {n}/{total}</title>
<style>body{{font:16px system-ui,sans-serif;margin:0;display:flex;height:100vh}}
#img{{flex:1;overflow:auto;background:#555;padding:8px}} #img img{{width:100%;background:#fff}}
form{{width:380px;padding:16px;overflow:auto}} label{{display:block;margin:12px 0 4px;font-weight:600}}
input[type=text],input[type=date]{{width:100%;font:18px monospace;padding:6px;box-sizing:border-box}}
.ocr{{color:#555;font-size:14px}} button{{font-size:16px;padding:8px 12px;margin:6px 6px 0 0}}
.err{{background:#fdd;padding:8px}} nav a{{margin-right:6px}}</style></head><body>
<div id="img"><nav>Page: {pages}</nav><img src="/img/{sha}/{p}" alt="Page {p1} of the scan"></div>
<form method="post" action="/save">
<p><b>{n} of {total}</b> scans · {done} labelled · file {short}</p>{error}
<input type="hidden" name="sha" value="{sha}"><input type="hidden" name="ocr_memo" value="{ocr_memo}">
<input type="hidden" name="ocr_date" value="{ocr_date}">
<label for="memo">Memo number (স্মারক নং), as printed</label>
<input type="text" id="memo" name="memo" value="{memo}" autofocus>
<div class="ocr">OCR read: {ocr_memo_show}</div>
<label for="date">Notice date (Gregorian)</label>
<input type="date" id="date" name="date" value="{day}">
<div class="ocr">OCR read: {ocr_date_show}. Leave empty if none is printed.</div>
<button name="status" value="ok">Save (Enter)</button>
<button name="status" value="no_memo">No memo printed</button>
<button name="status" value="unreadable">Can't read</button>
<p class="ocr">The fields start with OCR's reading: fix any wrong digit. Bangla or English digits both work.
Each answer is saved to data/fixtures/scan_labels.jsonl. Stop any time; rerun to continue.</p>
</form></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="text/html; charset=utf-8", where=None):
        self.send_response(code)
        if where:
            self.send_header("Location", where)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body if isinstance(body, bytes) else body.encode("utf-8"))

    def item(self, i, form=None, error=""):
        sha = SCANS[i]
        ocr_memo, ocr_date = guess(sha)
        done = labels()
        p = int((parse_qs(urlsplit(self.path).query).get("p") or ["0"])[0]) if form is None else 0
        count = pymupdf.open(RAW / sha).page_count
        p = min(max(p, 0), count - 1)
        old = done.get(sha) or {}
        f = lambda k, d: html.escape((form or {}).get(k, [d])[0])  # noqa: E731
        self.send(200, PAGE.format(
            n=i + 1, total=len(SCANS), done=len(done), short=sha[:12], sha=sha, p=p, p1=p + 1,
            pages=" ".join(f'<a href="/item/{i}?p={k}">{k + 1}</a>' for k in range(min(count, 40))),
            error=f'<p class="err">{html.escape(error)}</p>' if error else "",
            memo=f("memo", old.get("memo") or ocr_memo), day=f("date", old.get("date") or ocr_date),
            ocr_memo=html.escape(ocr_memo), ocr_date=html.escape(ocr_date),
            ocr_memo_show=html.escape(ocr_memo or "nothing"), ocr_date_show=html.escape(ocr_date or "nothing")))

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            done = labels()
            todo = [i for i, s in enumerate(SCANS) if s not in done]
            return self.send(303, "", where=f"/item/{todo[0]}" if todo else "/done")
        if path == "/done":
            return self.send(200, f"<p>All {len(SCANS)} scans labelled. Run python -I src/normalize/ocr_check.py</p>")
        parts = path.strip("/").split("/")
        if parts[0] == "item" and len(parts) == 2 and parts[1].isdigit() and int(parts[1]) < len(SCANS):
            return self.item(int(parts[1]))
        if parts[0] == "img" and len(parts) == 3 and parts[1] in SCANS and parts[2].isdigit():
            doc = pymupdf.open(RAW / parts[1])
            if int(parts[2]) < doc.page_count:
                return self.send(200, doc[int(parts[2])].get_pixmap(dpi=150).tobytes("png"), "image/png")
        self.send(404, "not found")

    def do_POST(self):
        if self.path != "/save":
            return self.send(404, "not found")
        length = int(self.headers.get("Content-Length") or 0)
        if length > 10_000:
            return self.send(413, "too large")
        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        try:
            row = parse_label(form, set(SCANS))
        except ValueError as e:
            sha = (form.get("sha") or [""])[0]
            return self.item(SCANS.index(sha), form, str(e)) if sha in SCANS else self.send(400, str(e))
        with OUT.open("a", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
        self.send(303, "", where="/")

    def log_message(self, *args):  # keep the console for errors only
        pass


if __name__ == "__main__":
    SCANS = scans()
    print(f"{len(SCANS)} scans, {len(labels())} labelled. Open http://127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
