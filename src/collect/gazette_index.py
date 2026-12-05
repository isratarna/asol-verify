"""Index Bangladesh Gazette extraordinary-issue listings (date, title, ministry, PDF) into a fixture.

    python -I src/collect/gazette_index.py 2026-01 2026-11    # inclusive month range

Writes data/fixtures/gazette_index.jsonl, one row per gazette entry. The titles carry memo and
SRO numbers: real examples for the memo-number grammar (plan §5.2).
"""
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # python -I leaves the script's folder off the path
from survey import CACHE, Fetcher  # noqa: E402

LISTING = "https://www.dpp.gov.bd/bgpress/index.php/document/extraordinary_gazettes_monthly/{}-01"
OUT = CACHE.parent / "fixtures" / "gazette_index.jsonl"
ROW = re.compile(r"<tr>\s*<td>\s*(\d{2}-[A-Za-z]{3}-\d{4})\s*</td>\s*<td>.*?<a href=\"([^\"]+\.pdf)\"[^>]*>(.*?)</a>"
                 r".*?</td>\s*<td>(.*?)</td>", re.S)


def months(start, end):
    y, m = map(int, start.split("-"))
    while f"{y:04d}-{m:02d}" <= end:
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def parse(page_html):
    for date, pdf, title, ministry in ROW.findall(page_html):
        clean = lambda s: " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())
        yield {"date": datetime.strptime(date, "%d-%b-%Y").date().isoformat(),
               "title": clean(title), "ministry": clean(ministry), "pdf": pdf}


if __name__ == "__main__":
    f, rows = Fetcher(), {}
    for month in months(*sys.argv[1:3]):
        url = LISTING.format(month)
        if not f.allowed(url):
            continue
        rec, body = f.get(url, "listing", "gazette")
        if body and rec.get("status") == 200:
            for row in parse(body.decode("utf-8", "replace")):
                rows[row["pdf"]] = row
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as out:
        for row in sorted(rows.values(), key=lambda r: (r["date"], r["pdf"])):
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(rows)} entries -> {OUT}")
