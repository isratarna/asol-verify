"""HTTP API over the store and the matcher (plan §4.2 component 10), plus the built web app.

    python -I src/api/app.py          # http://127.0.0.1:8000 (run src/ingest.py first)

Uploads are untrusted: size-capped, sniffed by magic bytes, OCR'd in memory and never written to disk.
"""
import base64
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

import segno  # noqa: E402
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile  # noqa: E402
from fastapi.responses import PlainTextResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from src.ingest import CHECKPOINT, COSIGNED, DB, PINS, TILES, lookup  # noqa: E402
from src.witness.witness import verify_cosigned  # noqa: E402
from src.ledger import merkle, qr  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.issuer import stamp  # noqa: E402
from src.match import matcher  # noqa: E402

MAX_UPLOAD = 15 * 2**20
CHECKS_PER_MINUTE = 10  # per client address: each check may OCR up to 20 pages
WEB = ROOT / "src" / "web" / "dist"
PWA = ROOT / "src" / "verifier-pwa" / "dist"


def row_json(r):
    out = {k: r[k] for k in r.keys() if k != "leaf"}
    for k in ("nums", "relations", "reasons"):
        if k in out and isinstance(out[k], str):
            out[k] = json.loads(out[k])
    return out


class Limiter:
    """At most per_minute uses per key (a client address, a chat) in any 60 s. Memory only."""

    def __init__(self, per_minute):
        import threading
        self.per_minute, self.recent, self.lock = per_minute, {}, threading.Lock()  # the bot calls it from workers

    def allow(self, key, now=None):
        import time
        now = time.monotonic() if now is None else now
        with self.lock:
            recent = [t for t in self.recent.get(key, []) if now - t < 60]
            self.recent[key] = recent + [now] if len(recent) < self.per_minute else recent
            return len(recent) < self.per_minute


def witnessed(cosigned_path=COSIGNED, pins_path=PINS):
    """The cosigned checkpoint, checked against the verifier's pinned keys: its tree size, the witnesses whose
    cosignatures hold, and the earliest cosignature time. None if there is none or it does not check out."""
    if not cosigned_path.exists():
        return None
    text, pins = cosigned_path.read_text(encoding="utf-8"), json.loads(pins_path.read_text(encoding="utf-8"))
    try:
        body, names = verify_cosigned(text, pins["log_vkeys"], pins["witness_vkeys"], pins["quorum"])
    except ValueError:
        return None
    lines = [line.split(" ") for line in text[text.rfind("\n\n") + 2:].splitlines()]
    times = [int.from_bytes(base64.b64decode(b64)[4:12], "big") for _, name, b64 in lines if name in names]
    return {"size": int(body.split("\n")[1]), "witnesses": names,
            "cosigned_at": datetime.fromtimestamp(min(times), timezone.utc).isoformat(timespec="minutes")}


def receipt_json(payload, cosigned_path=COSIGNED, pins_path=PINS):
    """A QR receipt checked against the pinned keys, shaped like the offline verifier's result for the web app."""
    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    cached = [cosigned_path.read_text(encoding="utf-8")] if cosigned_path.exists() else []
    fields, trace = qr.verify(payload, cached, pins["log_vkeys"], pins["witness_vkeys"], pins["quorum"])
    shown = fields and {k: fields[k] for k in ("issuer", "memo_no", "issued_on", "nums")}
    return {"fields": shown or None, "trace": [list(t) for t in trace]}


def result_json(result):
    """A matcher result as JSON, with the inclusion proof in hex and the checkpoint it is against."""
    if result.get("proof") is not None:
        result["proof"] = [h.hex() for h in result["proof"]]
    result["checkpoint"] = CHECKPOINT.read_text(encoding="utf-8") if CHECKPOINT.exists() else None
    result["witnessed"] = witnessed()
    return result


def create_app(store=None):
    app = FastAPI(title="Asol", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.store = store
    limit = Limiter(CHECKS_PER_MINUTE)

    def db():
        if app.state.store is None:
            if not DB.exists():
                raise HTTPException(503, "no log yet: run src/ingest.py")
            app.state.store = Store(str(DB))
        return app.state.store

    @app.post("/api/check")
    async def check(request: Request, file: UploadFile | None = File(None), text: str | None = Form(None)):
        """One verdict for an uploaded PDF or image, or pasted text."""
        # shortcut: keyed by the connecting address; behind a reverse proxy, key by its forwarded address instead
        if not limit.allow(request.client.host if request.client else None):
            raise HTTPException(429, f"at most {CHECKS_PER_MINUTE} checks a minute")
        s = db()
        if file is not None:
            data = await file.read(MAX_UPLOAD + 1)
            if len(data) > MAX_UPLOAD:
                raise HTTPException(413, "file too large")
            receipt = stamp.receipt_of(data) if data[:5] == b"%PDF-" else None
            try:
                result = matcher.check_file(s, data)
            except matcher.UnsupportedFile as e:
                raise HTTPException(415, str(e))
            except ValueError as e:
                raise HTTPException(422, str(e))
            if receipt:  # a stamped PDF: its receipt takes the cryptographic path, as a scanned QR would
                result["receipt"] = receipt_json(receipt)
        elif text and text.strip():
            result = matcher.check_text(s, text[:100_000])
        else:
            raise HTTPException(400, "send a file or text")
        reason = ((result.get("notice") or {}).get("status_reason") or "").partition(":")[2]
        later = s.current("notice_id = ?", (reason,)) if reason else []
        if later:  # NOT CURRENT: the notice that cancelled or amended it, to link to (acceptance test 4)
            result["later"] = {k: later[0][k] for k in ("notice_id", "memo_no", "issued_on", "source_url")}
        return result_json(result)

    @app.get("/api/lookup")
    def memo_lookup(memo: str):
        found, held = lookup(db(), memo[:200])
        return {"notices": [row_json(r) for r in found], "held_for_review": [row_json(r) for r in held]}

    @app.get("/api/notice/{version_id}")
    def notice(version_id: str):
        s = db()
        r = s.get(version_id)
        if r is None:
            raise HTTPException(404, "no such version")
        return {"notice": row_json(r), "leaf": r["leaf"].decode("utf-8"),
                "proof": [h.hex() for h in s.inclusion_proof(r["log_index"])], "tree_size": s.size(),
                "checkpoint": CHECKPOINT.read_text(encoding="utf-8") if CHECKPOINT.exists() else None,
                "other_sources": [dict(x) for x in s.sources(r["notice_id"])]}  # reprints; not in the log

    @app.get("/api/status/{notice_id:path}")
    def status(notice_id: str, on: str | None = None):
        row, in_force = db().status_as_of(notice_id, on or date.today().isoformat())
        if row is None:
            raise HTTPException(404, "no such notice")
        return {"notice": row_json(row), "in_force": in_force}

    @app.get("/api/history/{notice_id:path}")
    def history(notice_id: str):
        return [row_json(r) for r in db().history(notice_id)]

    @app.get("/api/checkpoint", response_class=PlainTextResponse)
    def checkpoint():
        if not CHECKPOINT.exists():
            raise HTTPException(503, "no checkpoint yet")
        return CHECKPOINT.read_text(encoding="utf-8")

    @app.get("/api/checkpoint/cosigned", response_class=PlainTextResponse)
    def cosigned():
        """The checkpoint with witness cosignatures: what the offline verifier caches."""
        if not COSIGNED.exists():
            raise HTTPException(503, "no cosigned checkpoint yet: run src/ingest.py publish")
        return COSIGNED.read_text(encoding="utf-8")

    @app.get("/api/consistency")
    def consistency(old: int, new: int):
        """RFC 6962 consistency proof from tree size old to new, for monitors and witnesses."""
        hashes = db().leaf_hashes()
        if not 0 < old <= new <= len(hashes):
            raise HTTPException(400, f"need 0 < old <= new <= {len(hashes)}")
        return {"old": old, "new": new, "proof": [p.hex() for p in merkle.consistency_proof(old, hashes[:new])]}

    @app.get("/api/log")
    def log(start: int = 0, limit: int = 1000):
        """Leaves in log order with their sources, so anyone can recompute the root and re-fetch the sources."""
        rows = db().db.execute("SELECT log_index, version_id, source_url, raw_sha256, leaf FROM notice_version "
                               "WHERE log_index >= ? ORDER BY log_index LIMIT ?", (start, min(limit, 1000)))
        return [{"log_index": r["log_index"], "version_id": r["version_id"], "source_url": r["source_url"],
                 "raw_sha256": r["raw_sha256"], "leaf": r["leaf"].decode("utf-8")} for r in rows]

    @app.get("/api/qr/{version_id}")
    def qr_code(version_id: str, portable: bool = False):
        """The QR receipt for a logged version (plan §4.7), as base45 text and an SVG image. Compact by default;
        portable carries the cosignatures too, for a notice printed and pinned on a board."""
        s = db()
        r = s.get(version_id)
        if r is None:
            raise HTTPException(404, "no such version")
        cosigned = None
        if portable:
            cosigned = COSIGNED.read_text(encoding="utf-8") if COSIGNED.exists() else ""
            if cosigned.split("\n")[1:2] != [str(s.size())]:
                raise HTTPException(409, "no cosigned checkpoint for the current tree: run src/ingest.py publish")
        payload = qr.pack(r["leaf"], r["log_index"], s.size(), s.inclusion_proof(r["log_index"]), s.root(), cosigned)
        svg = segno.make(payload, error="m", mode="alphanumeric").svg_inline(scale=4)
        return {"payload": payload, "bytes": len(qr.b45decode(payload)), "svg": svg}

    if TILES.exists():  # the log as static C2SP tlog-tiles: audit it without this API
        app.mount("/log", StaticFiles(directory=TILES), name="tiles")
    if PWA.exists():
        app.mount("/verify", StaticFiles(directory=PWA, html=True), name="verifier")
    if WEB.exists():
        app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
