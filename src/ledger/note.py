"""C2SP signed-note with Ed25519, and C2SP tlog-checkpoint bodies (plan §4.7).

A note is UTF-8 text ending in a newline, a blank line, then one line per signature:
    — <key name> <base64(4-byte key hash || 64-byte Ed25519 signature)>
Verifier keys use the Go/C2SP text form: <name>+<hex key hash>+<base64(0x01 || public key)>.
"""
import base64
import hashlib
import re

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

ED25519 = b"\x01"
DASH = "— "


def _key_hash(name, typed_key):
    return hashlib.sha256(name.encode() + b"\n" + typed_key).digest()[:4]


def _check_name(name):
    if not name or any(c.isspace() or c == "+" for c in name):
        raise ValueError(f"bad key name: {name!r}")


class Signer:
    def __init__(self, name, seed: bytes):
        _check_name(name)
        self.name, self._key = name, Ed25519PrivateKey.from_private_bytes(seed)
        self.public = self._key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.hash = _key_hash(name, ED25519 + self.public)

    @classmethod
    def from_skey(cls, skey):
        """PRIVATE+KEY+<name>+<hex hash>+<base64(0x01 || seed)>"""
        _, _, name, _, b64 = skey.split("+", 4)
        raw = base64.b64decode(b64)
        if raw[:1] != ED25519:
            raise ValueError("not an Ed25519 key")
        return cls(name, raw[1:])

    @property
    def vkey(self):
        return f"{self.name}+{self.hash.hex()}+{base64.b64encode(ED25519 + self.public).decode()}"

    def sign_line(self, text):
        return f"{DASH}{self.name} {base64.b64encode(self.hash + self._key.sign(text.encode())).decode()}\n"


class Verifier:
    def __init__(self, vkey):
        name, hash_hex, b64 = vkey.split("+", 2)  # base64 may itself contain '+'
        _check_name(name)
        raw = base64.b64decode(b64)
        if raw[:1] != ED25519 or len(raw) != 33 or _key_hash(name, raw).hex() != hash_hex:
            raise ValueError(f"bad verifier key for {name}")
        self.name, self.hash, self._key = name, bytes.fromhex(hash_hex), Ed25519PublicKey.from_public_bytes(raw[1:])

    def verify(self, text, sig):
        try:
            self._key.verify(sig, text.encode())
            return True
        except InvalidSignature:
            return False


def sign(text, *signers):
    if not text.endswith("\n"):
        raise ValueError("note text must end with a newline")
    return text + "\n" + "".join(s.sign_line(text) for s in signers)


def open_note(note, verifiers):
    """Return (text, names of verifiers whose signature checked out). Unknown keys are ignored;
    a bad signature from a known key rejects the whole note."""
    split = note.rfind("\n\n")
    if split < 0 or not note.endswith("\n"):
        raise ValueError("malformed note")
    text, lines = note[: split + 1], note[split + 2:].splitlines()
    by_id = {(v.name, v.hash): v for v in verifiers}
    good = []
    for line in lines:
        if not line.startswith(DASH):
            raise ValueError(f"malformed signature line: {line!r}")
        name, b64 = line[len(DASH):].split(" ")
        raw = base64.b64decode(b64, validate=True)
        v = by_id.get((name, raw[:4]))
        if v is None:
            continue
        if not v.verify(text, raw[4:]):
            raise ValueError(f"invalid signature from {name}")
        good.append(name)
    return text, good


def checkpoint(origin, size, root_hash, extensions=()):
    """C2SP tlog-checkpoint body: origin, decimal tree size, base64 root hash, optional extension lines."""
    return "".join(f"{line}\n" for line in (origin, str(size), base64.b64encode(root_hash).decode(), *extensions))


def parse_checkpoint(text):
    lines = text.split("\n")
    # ASCII only: str.isdigit() and int() also accept Bangla digits, which would allow a second spelling.
    if len(lines) < 4 or lines[-1] != "" or not re.fullmatch(r"0|[1-9][0-9]*", lines[1]):
        raise ValueError("malformed checkpoint")
    root_hash = base64.b64decode(lines[2], validate=True)
    if len(root_hash) != 32:
        raise ValueError("root hash must be 32 bytes")
    return lines[0], int(lines[1]), root_hash
