"""QR receipts (plan §4.7, compact mode): a logged notice's leaf fields + inclusion proof, packed losslessly.

The verifier rebuilds the exact leaf from the payload, folds the proof into a root and finds a cached, witnessed
checkpoint with that root. The payload carries no URL. It is base45 text (RFC 9285) so any scanner returns it
intact in QR alphanumeric mode.

Layout (big-endian): u8 version | u8 mode | u16 issuer id | memo | u24 issued_on | 32 match_sha256 |
u8 n + n x u24 nums | 32 meta_sha256 | varint leaf_index | varint tree_size | u8 k + k x 32 proof | 8 root prefix
[portable mode only: u8 s + s x (u8 length | signature: 4 key id, then the log's signature or a witness's
timestamp and signature)]
memo: u8 kind (0 = 4-bit digits '0-9 . /', 1 = UTF-8) | u8 length (characters or bytes) | data
Dates are days since 1900-01-01.

Portable mode (for notices printed and pinned on boards) carries the checkpoint's signatures, so a phone that never
cached a checkpoint can still verify. The checkpoint text is not carried: the verifier rebuilds it from the pinned
log key's name (the origin), the tree size and the root the proof folds to, and names each signature by its pinned
key id. Measured on the dev log: 224 bytes more, at most 643 in all (src/ledger/qr_size.py).
"""
import base64
import json
from datetime import date, timedelta
from pathlib import Path

from src.ledger import leaf, merkle

VERSION, COMPACT, PORTABLE = 1, 1, 2
EPOCH = date(1900, 1, 1)
ISSUERS = json.loads((Path(__file__).parent / "issuers.json").read_text(encoding="utf-8"))  # append-only
NIBBLES = "0123456789./"
B45 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"


def b45encode(data: bytes) -> str:
    out = []
    for i in range(0, len(data) - 1, 2):
        n = data[i] * 256 + data[i + 1]
        out += [B45[n % 45], B45[n // 45 % 45], B45[n // 2025]]
    if len(data) % 2:
        out += [B45[data[-1] % 45], B45[data[-1] // 45]]
    return "".join(out)


def b45decode(text: str) -> bytes:
    try:
        vals = [B45.index(c) for c in text]
    except ValueError:
        raise ValueError("not base45") from None
    if len(vals) % 3 == 1:
        raise ValueError("bad base45 length")
    out = bytearray()
    for i in range(0, len(vals), 3):
        chunk = vals[i:i + 3]
        n = sum(v * 45**k for k, v in enumerate(chunk))
        if (len(chunk) == 3 and n > 0xFFFF) or (len(chunk) == 2 and n > 0xFF):
            raise ValueError("base45 value out of range")
        out += n.to_bytes(len(chunk) - 1, "big")
    return bytes(out)


MAX_DAYS = (date(9999, 12, 31) - EPOCH).days


def _varint(n):
    out = bytearray()
    while True:
        out.append((n & 0x7F) | (0x80 if n > 0x7F else 0))
        n >>= 7
        if not n:
            return bytes(out)


def _days(iso):
    return (date.fromisoformat(iso) - EPOCH).days.to_bytes(3, "big")


def _memo(key):
    if all(c in NIBBLES for c in key):
        nib = [NIBBLES.index(c) for c in key] + [15] * (len(key) % 2)
        return bytes([0, len(key)]) + bytes(nib[i] << 4 | nib[i + 1] for i in range(0, len(nib), 2))
    raw = key.encode("utf-8")
    return bytes([1, len(raw)]) + raw


def pack(leaf_bytes, leaf_index, tree_size, proof, root, cosigned=None):
    """Compact mode; portable mode when `cosigned` (the cosigned checkpoint note for this tree) is given."""
    f = json.loads(leaf_bytes)
    if f["v"] != 1:
        raise ValueError("unknown leaf version")
    out = bytearray([VERSION, PORTABLE if cosigned else COMPACT]) + ISSUERS.index(f["issuer"]).to_bytes(2, "big")
    out += _memo(f["memo_no"]) + _days(f["issued_on"]) + bytes.fromhex(f["match_sha256"])
    out += bytes([len(f["nums"])]) + b"".join(_days(n) for n in f["nums"])  # nums are dates for now
    out += bytes.fromhex(f["meta_sha256"]) + _varint(leaf_index) + _varint(tree_size)
    out += bytes([len(proof)]) + b"".join(proof) + root[:8]
    if cosigned:
        from src.ledger import note
        split = cosigned.rfind("\n\n")
        origin = cosigned.split("\n", 1)[0]
        if cosigned[:split + 1] != note.checkpoint(origin, tree_size, root):
            raise ValueError("not this tree's checkpoint, or it has extension lines a verifier cannot rebuild")
        sigs = [base64.b64decode(line.split(" ")[-1], validate=True) for line in cosigned[split + 2:].splitlines()]
        out += bytes([len(sigs)]) + b"".join(bytes([len(s)]) + s for s in sigs)
    if leaf.leaf_from_meta_hash(*_fields(unpack(bytes(out)))) != leaf_bytes:
        raise ValueError("payload does not rebuild the leaf")  # lossless or nothing
    return b45encode(bytes(out))


def portable_note(p, log_vkeys, witness_vkeys):
    """The cosigned checkpoint a portable payload stands for, rebuilt; None if no pinned log key signed it."""
    from src.ledger import note
    names = {bytes.fromhex(v.split("+")[1]): v.split("+")[0] for v in [*log_vkeys, *witness_vkeys]}
    logs = {bytes.fromhex(v.split("+")[1]) for v in log_vkeys}
    origin = next((names[s[:4]] for s in p["signatures"] if s[:4] in logs), None)
    root = merkle.inclusion_root(p["leaf_index"], p["tree_size"],
                                 merkle.leaf_hash(leaf.leaf_from_meta_hash(*_fields(p))), p["proof"])
    if origin is None or root is None:
        return None
    lines = "".join(f"{note.DASH}{names[s[:4]]} {base64.b64encode(s).decode()}\n"
                    for s in p["signatures"] if s[:4] in names)  # unknown keys are ignored, as in a note
    return note.checkpoint(origin, p["tree_size"], root) + "\n" + lines


class _Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def take(self, n):
        if self.at + n > len(self.data):
            raise ValueError("payload too short")
        self.at += n
        return self.data[self.at - n:self.at]

    def u(self, n):
        return int.from_bytes(self.take(n), "big")

    def varint(self):
        n = shift = 0
        while True:
            b = self.u(1)
            n |= (b & 0x7F) << shift
            if not b & 0x80:
                if b == 0 and shift:
                    raise ValueError("varint not minimal")  # one value, one encoding
                return n
            shift += 7
            if shift > 63:
                raise ValueError("varint too long")


def unpack(data: bytes):
    r = _Reader(data)
    version, mode = r.u(1), r.u(1)
    if version != VERSION or mode not in (COMPACT, PORTABLE):
        raise ValueError("unsupported payload version or mode")
    p = {"issuer": ISSUERS[r.u(2)]}
    kind, n = r.u(1), r.u(1)
    if kind == 0:
        nib = [x for b in r.take((n + 1) // 2) for x in (b >> 4, b & 15)]
        if n % 2 and nib.pop() != 15:
            raise ValueError("memo padding must be F")  # else 16 receipts decode to one notice
        p["memo_no"] = "".join(NIBBLES[x] for x in nib)
    elif kind == 1:
        p["memo_no"] = r.take(n).decode("utf-8")
    else:
        raise ValueError("unknown memo encoding")
    def day():
        d = r.u(3)
        if d > MAX_DAYS:
            raise ValueError("date out of range")
        return (EPOCH + timedelta(days=d)).isoformat()

    p["issued_on"], p["match_sha256"] = day(), r.take(32).hex()
    p["nums"] = [day() for _ in range(r.u(1))]
    p["meta_sha256"], p["leaf_index"], p["tree_size"] = r.take(32).hex(), r.varint(), r.varint()
    p["proof"] = [r.take(32) for _ in range(r.u(1))]
    p["root_prefix"] = r.take(8)
    p["signatures"] = [r.take(r.u(1)) for _ in range(r.u(1))] if mode == PORTABLE else []
    if any(len(s) < 4 for s in p["signatures"]):
        raise ValueError("signature too short")
    if r.at != len(data):
        raise ValueError("trailing bytes")
    return p


def _fields(p):
    return (p["issuer"], p["memo_no"], date.fromisoformat(p["issued_on"]), p["match_sha256"], p["nums"],
            p["meta_sha256"])


def verify(text, checkpoints, log_vkeys, witness_vkeys, quorum):
    """Reference verifier (plan §4.7 steps 1-6); the offline PWA mirrors it. checkpoints: cosigned notes cached
    on the device. Returns (fields, trace); a failure names its step, and nothing after it runs."""
    from src.ledger import note
    from src.witness.witness import verify_cosigned

    trace = []

    def fail(step, why):
        trace.append((step, False, why))
        return None, trace

    try:
        p = unpack(b45decode(text.strip()))
    except (ValueError, IndexError) as e:
        return fail(1, f"payload: {e}")
    trace.append((1, True, "payload parsed"))
    leaf_bytes = leaf.leaf_from_meta_hash(*_fields(p))
    trace.append((2, True, "leaf rebuilt"))
    cached = list(checkpoints)
    if p["signatures"]:  # after the cached ones: a cached checkpoint for this tree is used first
        checkpoints = [*cached, *filter(None, [portable_note(p, log_vkeys, witness_vkeys)])]
    for cp in checkpoints:
        try:
            _, size, root = note.parse_checkpoint(note.open_note(cp, [])[0])
        except ValueError:
            continue
        if size == p["tree_size"] and root[:8] == p["root_prefix"]:
            break
    else:
        return fail(4, "no cached checkpoint for this tree")
    if not merkle.verify_inclusion(p["leaf_index"], size, merkle.leaf_hash(leaf_bytes), p["proof"], root):
        return fail(3, "inclusion proof does not lead to the checkpoint's root")
    where = "cached" if cp in cached else "carried in the QR"
    trace += [(3, True, "inclusion proof checks"), (4, True, f"checkpoint for tree size {size}, {where}")]
    try:
        _, names = verify_cosigned(cp, log_vkeys, witness_vkeys, quorum)
    except ValueError as e:
        return fail(5, str(e))
    trace += [(5, True, "log signature valid"), (6, True, "cosigned by " + ", ".join(names))]
    return p, trace
