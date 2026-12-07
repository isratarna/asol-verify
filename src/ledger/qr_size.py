"""How big a QR receipt is (plan §4.7: compact ≤ 700 B at level M; portable "+300 B, measure first").

    python -I src/ledger/qr_size.py      # over every current notice in the dev log, with its cosigned checkpoint

Compact is what src/ledger/qr.py packs today. Portable adds, per signature on the cosigned checkpoint, one length
byte and the raw signature (key id, then the log's signature or a witness's timestamp and signature); the
checkpoint text itself is rebuilt from the pinned origin, the tree size and the root the proof folds to.
QR version is the smallest that holds the base45 text in alphanumeric mode at error correction M (segno).
"""
import base64
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

import segno  # noqa: E402

from src.ingest import COSIGNED, DB  # noqa: E402
from src.ledger import qr  # noqa: E402
from src.ledger.store import Store  # noqa: E402


def signature_bytes(cosigned):
    lines = cosigned[cosigned.rfind("\n\n") + 2:].splitlines()
    return 1 + sum(1 + len(base64.b64decode(line.split(" ")[-1])) for line in lines)


def version(nbytes):
    return segno.make(qr.b45encode(bytes(nbytes)), error="m", mode="alphanumeric", boost_error=False).version


def main():
    s = Store(str(DB))
    size, root, hashes = s.size(), s.root(), s.leaf_hashes()
    compact = [len(qr.b45decode(qr.pack(r["leaf"], r["log_index"], size, s.inclusion_proof(r["log_index"]), root)))
               for r in s.current()]
    extra = signature_bytes(COSIGNED.read_text(encoding="utf-8"))
    print(f"{len(compact)} receipts, tree size {size}, {len(hashes).bit_length()} levels")
    for name, sizes in (("compact", compact), ("portable", [n + extra for n in compact])):
        print(f"{name:9} bytes: min {min(sizes)}, median {statistics.median(sizes):g}, max {max(sizes)}; "
              f"base45 chars at max {len(qr.b45encode(bytes(max(sizes))))}; QR version at M: "
              f"{version(min(sizes))}-{version(max(sizes))}")
    print(f"portable adds {extra} bytes for {COSIGNED.read_text(encoding='utf-8').count(chr(0x2014))} signatures")


if __name__ == "__main__":
    main()
