"""Reference witness (C2SP tlog-witness) with Ed25519 checkpoint cosignatures (C2SP tlog-cosignature, plan §4.7).

A witness cosigns a checkpoint only if the log signed it and it is consistent with the last checkpoint this
witness cosigned for that log, so an operator who forks or rewrites history cannot collect cosignatures.

    python -I src/witness/witness.py keygen <name>                 # writes keys/witness-<name>.skey, prints vkey
    python -I src/witness/witness.py serve <name> <port> <log vkey> [<log vkey> ...]
"""
import base64
import hashlib
import json
import os
import re
import struct
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

from cryptography.exceptions import InvalidSignature  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402

from src.ledger import merkle, note  # noqa: E402

COSIGNATURE_V1 = b"\x04"  # signed-note type byte: timestamped Ed25519 checkpoint cosignature
EMPTY_ROOT = hashlib.sha256(b"").digest()  # RFC 6962 hash of the empty tree
MAX_PROOF = 63
MAX_BODY = 64 * 1024


def _key_id(name, typed_key):
    return hashlib.sha256(name.encode() + b"\n" + typed_key).digest()[:4]


def signed_message(checkpoint_body, timestamp):
    """cosignature/v1 message: two header lines, then the checkpoint body exactly as the log signed it."""
    return f"cosignature/v1\ntime {timestamp}\n".encode() + checkpoint_body.encode()


class Cosigner:
    def __init__(self, name, seed: bytes):
        note._check_name(name)
        self.name, self._key = name, Ed25519PrivateKey.from_private_bytes(seed)
        self.public = self._key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.id = _key_id(name, COSIGNATURE_V1 + self.public)

    @property
    def vkey(self):
        return f"{self.name}+{self.id.hex()}+{base64.b64encode(COSIGNATURE_V1 + self.public).decode()}"

    def cosign(self, checkpoint_body, timestamp=None):
        t = int(time.time()) if timestamp is None else timestamp
        sig = self._key.sign(signed_message(checkpoint_body, t))
        return f"{note.DASH}{self.name} {base64.b64encode(self.id + struct.pack('>Q', t) + sig).decode()}\n"


class CosignatureVerifier:
    def __init__(self, vkey):
        name, id_hex, b64 = vkey.split("+", 2)
        note._check_name(name)
        raw = base64.b64decode(b64)
        if raw[:1] != COSIGNATURE_V1 or len(raw) != 33 or _key_id(name, raw).hex() != id_hex:
            raise ValueError(f"bad cosignature key for {name}")
        self.name, self.id, self._key = name, bytes.fromhex(id_hex), Ed25519PublicKey.from_public_bytes(raw[1:])

    def verify(self, checkpoint_body, payload):
        """payload: 8-byte big-endian timestamp || signature. Returns the timestamp, or None if invalid."""
        if len(payload) != 72:
            return None
        t = struct.unpack(">Q", payload[:8])[0]
        try:
            self._key.verify(payload[8:], signed_message(checkpoint_body, t))
            return t
        except InvalidSignature:
            return None


def verify_cosigned(cosigned_note, log_vkeys, witness_vkeys, quorum):
    """The checkpoint body if the log signed it and at least `quorum` known witnesses cosigned it, else raise."""
    body, good = note.open_note(cosigned_note, [note.Verifier(v) for v in log_vkeys])
    if not good:
        raise ValueError("no valid log signature")
    witnesses = {(w.name, w.id): w for w in map(CosignatureVerifier, witness_vkeys)}
    cosigned = set()
    for line in cosigned_note[cosigned_note.rfind("\n\n") + 2:].splitlines():
        name, b64 = line[len(note.DASH):].split(" ")
        raw = base64.b64decode(b64, validate=True)
        w = witnesses.get((name, raw[:4]))
        if w is None:
            continue
        if w.verify(body, raw[4:]) is None:
            raise ValueError(f"invalid cosignature from {name}")
        cosigned.add(name)
    if len(cosigned) < quorum:
        raise ValueError(f"{len(cosigned)} of {quorum} required witness cosignatures")
    return body, sorted(cosigned)


class Witness:
    def __init__(self, cosigner, logs, state_path):
        """logs: {origin: [log vkey, ...]}. State is the latest cosigned checkpoint per origin, in a JSON file."""
        self.cosigner, self.logs, self.path = cosigner, logs, Path(state_path)
        self.lock = threading.Lock()  # the size check and the persist step are one atomic step (spec)
        self.state = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def add_checkpoint(self, request):
        """Returns (HTTP status, body, content type)."""
        head, sep, rest = request.partition("\n\n")
        lines = head.split("\n")
        m = re.fullmatch(r"old (0|[1-9][0-9]*)", lines[0])
        if not sep or not m or len(lines) - 1 > MAX_PROOF:
            return 400, "malformed request\n", "text/plain"
        old = int(m.group(1))
        try:
            proof = [base64.b64decode(x, validate=True) for x in lines[1:]]
            origin = rest.split("\n", 1)[0]
        except ValueError:
            return 400, "malformed proof\n", "text/plain"
        if origin not in self.logs:
            return 404, "unknown log\n", "text/plain"
        try:
            body, good = note.open_note(rest, [note.Verifier(v) for v in self.logs[origin]])
            _, size, root = note.parse_checkpoint(body)
        except ValueError:
            return 403, "bad log signature or checkpoint\n", "text/plain"
        if not good:
            return 403, "no signature from a known log key\n", "text/plain"
        if old > size:
            return 400, "old size is larger than the checkpoint\n", "text/plain"
        with self.lock:
            cur = self.state.get(origin, {"size": 0, "root": base64.b64encode(EMPTY_ROOT).decode()})
            if old != cur["size"]:
                return 409, f"{cur['size']}\n", "text/x.tlog.size"
            cur_root = base64.b64decode(cur["root"])
            if (size == 0 and root != EMPTY_ROOT) or (old == 0 and proof):
                return 422, "inconsistent\n", "text/plain"
            if old == size and root != cur_root:
                return 422, "same size, different root: a fork\n", "text/plain"
            if 0 < old < size and not merkle.verify_consistency(old, size, proof, cur_root, root):
                return 422, "consistency proof does not verify\n", "text/plain"
            line = self.cosigner.cosign(body)
            self.state[origin] = {"size": size, "root": base64.b64encode(root).decode(), "note": rest + line}
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state), encoding="utf-8")
            os.replace(tmp, self.path)  # persisted before we answer
        return 200, line, "text/plain"

    def latest(self, origin_hash):
        for origin, s in self.state.items():
            if hashlib.sha256(origin.encode()).hexdigest() == origin_hash:
                return s["note"]
        return None


def serve(witness, port):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, ctype="text/plain"):
            data = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if self.path != "/add-checkpoint" or not 0 < n <= MAX_BODY:
                return self._send(404 if self.path != "/add-checkpoint" else 400, "bad request\n")
            try:
                request = self.rfile.read(n).decode("utf-8")
            except UnicodeDecodeError:
                return self._send(400, "not UTF-8\n")
            self._send(*witness.add_checkpoint(request))

        def do_GET(self):
            m = re.fullmatch(r"/([0-9a-f]{64})/checkpoint", self.path)
            found = m and witness.latest(m.group(1))
            self._send(200, found) if found else self._send(404, "not found\n")

    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


def key_path(name):
    return ROOT / "keys" / ("witness-" + re.sub(r"[^A-Za-z0-9.-]", "_", name) + ".seed")


def load_or_create(name):
    path = key_path(name)
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(os.urandom(32))
    return Cosigner(name, path.read_bytes())


if __name__ == "__main__":
    if sys.argv[1:2] == ["keygen"]:
        print(load_or_create(sys.argv[2]).vkey)
    elif sys.argv[1:2] == ["serve"]:
        name, port, vkeys = sys.argv[2], int(sys.argv[3]), sys.argv[4:]
        logs = {}
        for v in vkeys:  # a log's key is named after its origin
            logs.setdefault(v.split("+", 1)[0], []).append(v)
        state = ROOT / "data" / "cache" / ("witness-" + re.sub(r"[^A-Za-z0-9.-]", "_", name) + ".json")
        print(f"{name} on 127.0.0.1:{port}\n{load_or_create(name).vkey}")
        serve(Witness(load_or_create(name), logs, state), port)
    else:
        sys.exit(__doc__)
