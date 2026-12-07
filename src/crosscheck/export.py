"""Export the log and Python's proofs for the Go cross-check (plan §8, Phase 5: "Go cross-check").

    python -I src/crosscheck/export.py [out.json]     # default data/cache/crosscheck.json

The Go side (src/crosscheck/go) checks all of it with golang.org/x/mod/sumdb/{tlog,note}, the Go team's own
reference code for these formats, so a mistake shared by our Python and TypeScript would still be caught.
"""
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

from src import ingest  # noqa: E402
from src.ledger import merkle  # noqa: E402
from src.ledger.store import Store  # noqa: E402


def export(store, checkpoint, vkey):
    b64 = lambda b: base64.b64encode(b).decode()  # noqa: E731
    leaves = [r[0] for r in store.db.execute("SELECT leaf FROM notice_version ORDER BY log_index")]
    hashes = store.leaf_hashes()
    n = len(hashes)
    return {
        "vkey": vkey, "checkpoint": checkpoint, "leaves": [b64(x) for x in leaves],
        "inclusion": [{"index": i, "proof": [b64(h) for h in merkle.inclusion_proof(i, hashes)]} for i in range(n)],
        "consistency": [{"old": m, "old_root": b64(merkle.root(hashes[:m])),
                         "proof": [b64(h) for h in merkle.consistency_proof(m, hashes)]} for m in range(1, n)],
    }


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ingest.CACHE / "crosscheck.json"
    cp = (ingest.COSIGNED if ingest.COSIGNED.exists() else ingest.CHECKPOINT).read_text(encoding="utf-8")
    out.write_text(json.dumps(export(Store(str(ingest.DB)), cp, ingest.signer().vkey)), encoding="utf-8")
    print(f"wrote {out}")
