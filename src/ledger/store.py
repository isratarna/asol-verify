"""Bitemporal store of notice versions (plan §4.6) and the transparency log built from it (§4.7).

Two time axes: valid time (valid_from/valid_to: when a notice is in force) and record time (recorded_from/
recorded_to: when Asol believed this version). Rows are never updated except to close recorded_to; every
version is a new leaf, appended in order, so log_index is the Merkle position.
"""
import hashlib
import json
import sqlite3
from datetime import date

from src.ledger import leaf, merkle, note

SCHEMA = """
CREATE TABLE IF NOT EXISTS notice_version (
  version_id      TEXT PRIMARY KEY,   -- sha256 of the leaf
  notice_id       TEXT NOT NULL,
  issuer_code     TEXT NOT NULL,
  memo_no         TEXT NOT NULL,
  issued_on       DATE NOT NULL,
  notice_type     TEXT NOT NULL,
  text_canon      TEXT NOT NULL,
  text_sha256     TEXT NOT NULL,
  match_sha256    TEXT NOT NULL,
  nums            TEXT NOT NULL,      -- JSON array
  valid_from      DATE,
  valid_to        DATE,               -- exclusive; NULL = open-ended
  status_reason   TEXT,
  recorded_from   TIMESTAMP NOT NULL,
  recorded_to     TIMESTAMP,          -- NULL = currently believed
  label           TEXT NOT NULL,
  source_url      TEXT NOT NULL,
  raw_sha256      TEXT NOT NULL,
  published_on    DATE,               -- Gazette publication date, when the channel gives one
  ocr_fingerprint TEXT,
  noise_filter    INTEGER,            -- version of the OCR noise filter (src/normalize/ocr.py)
  relations       TEXT NOT NULL,      -- JSON array
  word_conf       TEXT,               -- JSON: OCR confidence per token of text_canon; not in the leaf
  prev_version    TEXT,
  log_index       INTEGER NOT NULL UNIQUE,
  leaf            BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS by_memo ON notice_version (memo_no);
CREATE INDEX IF NOT EXISTS by_raw ON notice_version (raw_sha256);
CREATE INDEX IF NOT EXISTS by_notice ON notice_version (notice_id);
CREATE TABLE IF NOT EXISTS review (     -- captured but not logged: a match here is CAN'T VERIFY, never NOT FOUND
  raw_sha256 TEXT, source_url TEXT, issuer_code TEXT, memo_no TEXT, issued_on DATE, reasons TEXT NOT NULL,
  text_canon TEXT, recorded_at TIMESTAMP NOT NULL
);
CREATE TABLE IF NOT EXISTS source (     -- more places one logged version was published (e.g. a Gazette reprint):
  notice_id TEXT NOT NULL, version_id TEXT NOT NULL, source_url TEXT NOT NULL, raw_sha256 TEXT NOT NULL,
  fetched_at TIMESTAMP NOT NULL, published_on DATE, -- not in the log: these bytes are no leaf's evidence
  UNIQUE (version_id, raw_sha256)
);
CREATE TABLE IF NOT EXISTS coverage (   -- where NOT FOUND may be claimed: an issuer's channel over a date window
  issuer_code TEXT PRIMARY KEY, channel TEXT NOT NULL, covered_from DATE NOT NULL, covered_to DATE NOT NULL,
  note TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)  # the API reads it from worker threads
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def append(self, v):
        """v: notice_id, issuer_code, memo_no, issued_on, notice_type, text_canon, text_sha256, match_sha256, nums,
        valid_from, valid_to, recorded_from, label, source_url, raw_sha256, published_on, ocr_fingerprint,
        relations; optional status_reason, noise_filter, word_conf. Returns the stored row."""
        prev = self.db.execute("SELECT * FROM notice_version WHERE notice_id = ? AND recorded_to IS NULL",
                               (v["notice_id"],)).fetchone()
        if prev and v["recorded_from"] < prev["recorded_from"]:
            raise ValueError("V6: record time must move forward")  # a backdated version would rewrite history
        size = self.size()
        meta = {"notice_id": v["notice_id"], "source_url": v["source_url"], "raw_sha256": v["raw_sha256"],
                "text_sha256": v["text_sha256"], "fetched_at": v["recorded_from"],
                "ocr_fingerprint": v["ocr_fingerprint"], "type": v["notice_type"], "valid_from": v["valid_from"],
                "valid_to": v["valid_to"], "relations": v["relations"], "label": v["label"],
                "prev_version": prev["version_id"] if prev else None, "published_on": v["published_on"],
                "status_reason": v.get("status_reason"), "noise_filter": v.get("noise_filter")}
        body = leaf.leaf(v["issuer_code"], v["memo_no"], date.fromisoformat(v["issued_on"]), v["match_sha256"],
                         v["nums"], meta)
        vid = hashlib.sha256(body).hexdigest()
        with self.db:
            if prev:
                self.db.execute("UPDATE notice_version SET recorded_to = ? WHERE version_id = ?",
                                (v["recorded_from"], prev["version_id"]))
            self.db.execute(
                "INSERT INTO notice_version VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (vid, v["notice_id"], v["issuer_code"], v["memo_no"], v["issued_on"], v["notice_type"],
                 v["text_canon"], v["text_sha256"], v["match_sha256"], json.dumps(v["nums"]), v["valid_from"],
                 v["valid_to"], v.get("status_reason"), v["recorded_from"], None, v["label"], v["source_url"],
                 v["raw_sha256"], v["published_on"], v["ocr_fingerprint"], v.get("noise_filter"), json.dumps(v["relations"], ensure_ascii=False),
                 None if v.get("word_conf") is None else json.dumps(v["word_conf"]), meta["prev_version"], size, body))
        return self.get(vid)

    def close(self, notice_id, valid_to, reason, recorded_from):
        """A new version of a notice with a status reason, e.g. cancelled (validity ends at valid_to, exclusive) or
        amended (valid_to None: still in force) by another notice."""
        cur = self.current("notice_id = ?", (notice_id,))[0]
        v = {k: cur[k] for k in cur.keys()}
        v.update(nums=json.loads(cur["nums"]), relations=json.loads(cur["relations"]), valid_to=valid_to,
                 word_conf=cur["word_conf"] and json.loads(cur["word_conf"]),
                 status_reason=reason, recorded_from=recorded_from)
        return self.append(v)

    def review(self, raw_sha256, source_url, issuer_code, memo_no, issued_on, reasons, text_canon, recorded_at):
        with self.db:
            self.db.execute("INSERT INTO review VALUES (?,?,?,?,?,?,?,?)", (raw_sha256, source_url, issuer_code,
                            memo_no, issued_on, json.dumps(reasons), text_canon, recorded_at))

    def resolve_review(self, raw_sha256):
        """A held file is now logged (or recorded as a source): it leaves the review queue, which is a work list,
        not evidence. The log's own entry is the record."""
        with self.db:
            self.db.execute("DELETE FROM review WHERE raw_sha256 = ?", (raw_sha256,))

    def add_source(self, row, source_url, raw_sha256, fetched_at, published_on):
        """Record another publication of the logged version row (same notice, same text): no new leaf."""
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO source VALUES (?,?,?,?,?,?)", (row["notice_id"], row["version_id"],
                            source_url, raw_sha256, fetched_at, published_on))

    def raws(self):
        """Every raw file already handled: logged (any version), recorded as another source, or held for review."""
        return {r[0] for r in self.db.execute("SELECT raw_sha256 FROM notice_version UNION SELECT raw_sha256 FROM "
                                              "source UNION SELECT raw_sha256 FROM review")}

    def urls(self):
        """source URL -> notice_id, for every logged version and every other source."""
        return dict(self.db.execute("SELECT source_url, notice_id FROM notice_version UNION "
                                    "SELECT source_url, notice_id FROM source").fetchall())

    def sources(self, notice_id):
        return self.db.execute("SELECT * FROM source WHERE notice_id = ? ORDER BY fetched_at, raw_sha256",
                               (notice_id,)).fetchall()

    def set_coverage(self, issuer_code, channel, covered_from, covered_to, note_text):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO coverage VALUES (?,?,?,?,?)",
                            (issuer_code, channel, covered_from, covered_to, note_text))

    def coverage(self, issuer_code):
        return self.db.execute("SELECT * FROM coverage WHERE issuer_code = ?", (issuer_code,)).fetchone()

    # --- lookups -----------------------------------------------------------------------------------------------
    def get(self, version_id):
        return self.db.execute("SELECT * FROM notice_version WHERE version_id = ?", (version_id,)).fetchone()

    def current(self, where="1", args=()):
        return self.db.execute(f"SELECT * FROM notice_version WHERE recorded_to IS NULL AND ({where}) "
                               "ORDER BY log_index", args).fetchall()

    def lookup_memo(self, key):
        return self.current("memo_no = ?", (key,))

    def by_raw(self, raw_sha256):
        return self.current("raw_sha256 = ?", (raw_sha256,))

    def reviews(self, where="1", args=()):
        return self.db.execute(f"SELECT * FROM review WHERE {where}", args).fetchall()

    # --- the four bitemporal queries (§4.6) ---------------------------------------------------------------------
    def status_as_of(self, notice_id, d):
        """Q1: the current version, and whether it is in force on date d (ISO string)."""
        row = (self.current("notice_id = ?", (notice_id,)) or [None])[0]
        if row is None:
            return None, None
        in_force = (row["valid_from"] is None or row["valid_from"] <= d) and (row["valid_to"] is None
                                                                              or d < row["valid_to"])
        return row, in_force

    def as_known_at(self, notice_id, t):
        """Q2: the version Asol believed at record time t (ISO timestamp)."""
        return self.db.execute("SELECT * FROM notice_version WHERE notice_id = ? AND recorded_from <= ? AND "
                               "(recorded_to IS NULL OR ? < recorded_to)", (notice_id, t, t)).fetchone()

    def history(self, notice_id):
        """Q3: every version, oldest first."""
        return self.db.execute("SELECT * FROM notice_version WHERE notice_id = ? ORDER BY log_index",
                               (notice_id,)).fetchall()

    def upcoming(self, d, until):
        """Q4: current notices taking effect in [d, until)."""
        return self.current("valid_from >= ? AND valid_from < ?", (d, until))

    # --- the log -----------------------------------------------------------------------------------------------
    def size(self):
        return self.db.execute("SELECT COUNT(*) FROM notice_version").fetchone()[0]

    def leaf_hashes(self):
        return [merkle.leaf_hash(r[0]) for r in self.db.execute("SELECT leaf FROM notice_version ORDER BY log_index")]

    def root(self):
        return merkle.root(self.leaf_hashes())

    def checkpoint(self, origin, signer):
        hashes = self.leaf_hashes()
        return note.sign(note.checkpoint(origin, len(hashes), merkle.root(hashes)), signer)

    def inclusion_proof(self, log_index, size=None):
        hashes = self.leaf_hashes()[:size]
        return merkle.inclusion_proof(log_index, hashes)
