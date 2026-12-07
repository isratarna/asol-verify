"""Notice identity and log leaves (plan §4.3, §4.6, §4.7).

notice_id = bd/<issuer>/<memo key>/<issued_on>/<first 12 hex of the first-seen display-text hash>.
A memo number alone is shared by ~11% of Gazette entries (docs/phase0-survey.md), so the issue date and the
text hash tell same-memo notices apart. The hash is of the FIRST version ever logged, and the id is then
fixed: a corrected or edited notice keeps its id and chains to the old version through prev_version.
issued_on is the date printed on the notice (its dual date, both calendars agreeing: compiler.dates.notice_date),
because that is what a paper copy shows. It is NOT the Gazette publication date, which can be days later and
belongs in meta.
The same notice reprinted in another PDF OCRs slightly differently; ingest asks dedupe.same_notice before minting
an id, so a reprint becomes another source of the logged version and a correction a new version under its id.

The leaf is RFC 8785 canonical JSON. It holds only what a verifier shows and a QR can carry; everything
else is folded into meta_sha256 so the QR can rebuild the leaf exactly.
"""
import hashlib
import json
from datetime import date

LEAF_VERSION = 1
_MAX_INT = 2**53 - 1  # I-JSON: larger integers do not survive a JavaScript verifier


def jcs(value):
    """RFC 8785 for the subset the log uses: objects with ASCII keys, arrays, strings, safe integers, bool, null.

    For that subset, sorted keys + compact separators + raw UTF-8 is exactly the RFC's output. Floats are
    refused (their RFC serialisation differs from Python's), as are non-ASCII keys (UTF-16 sort order).
    """
    def check(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if not (isinstance(k, str) and k.isascii()):
                    raise ValueError(f"key must be an ASCII string: {k!r}")
                check(x)
        elif isinstance(v, list):
            for x in v:
                check(x)
        elif isinstance(v, bool) or v is None:
            pass
        elif isinstance(v, int):
            if abs(v) > _MAX_INT:
                raise ValueError(f"integer outside the I-JSON range: {v}")
        elif not isinstance(v, str):
            raise ValueError(f"type not allowed in a leaf: {type(v).__name__}")

    check(value)
    # encode() refuses lone surrogates, which RFC 8785 also forbids.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def notice_id(issuer, memo_key, issued_on: date, first_text_sha256):
    if not issuer.isascii() or "/" in issuer or len(first_text_sha256) != 64:
        raise ValueError("issuer must be an ASCII code without '/', text hash a SHA-256 hex digest")
    # The memo key may itself contain '/': split an id from both ends (issuer first, date and hash last).
    return f"bd/{issuer}/{memo_key}/{issued_on.isoformat()}/{first_text_sha256[:12]}"


def leaf(issuer, memo_key, issued_on: date, match_sha256, nums, meta):
    """The log entry: the fields a verifier displays, plus one hash of everything else (meta)."""
    return leaf_from_meta_hash(issuer, memo_key, issued_on, match_sha256, nums, hashlib.sha256(jcs(meta)).hexdigest())


def leaf_from_meta_hash(issuer, memo_key, issued_on: date, match_sha256, nums, meta_sha256):
    """The same leaf, rebuilt from what a QR code carries (plan §4.7)."""
    return jcs({"v": LEAF_VERSION, "issuer": issuer, "memo_no": memo_key, "issued_on": issued_on.isoformat(),
                "match_sha256": match_sha256, "nums": list(nums), "meta_sha256": meta_sha256})
