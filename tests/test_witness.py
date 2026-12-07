"""python -m unittest discover -s tests"""
import base64
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ledger import merkle, note  # noqa: E402
from src.witness.witness import Cosigner, CosignatureVerifier, Witness, signed_message, verify_cosigned  # noqa: E402

ORIGIN = "asol.test/log"
LOG = note.Signer(ORIGIN, bytes(range(32)))


def leaves(n, tag=b""):
    return [merkle.leaf_hash(tag + bytes([i])) for i in range(n)]


def cp(hashes, signer=LOG):
    return note.sign(note.checkpoint(ORIGIN, len(hashes), merkle.root(hashes)), signer)


def request(old, proof, checkpoint):
    return "".join(f"{x}\n" for x in [f"old {old}", *(base64.b64encode(p).decode() for p in proof)]) + "\n" + checkpoint


class CosignatureTest(unittest.TestCase):
    def test_format_from_spec(self):
        w = Cosigner("witness.test/w1", bytes(32))
        self.assertEqual(signed_message("o\n5\nAA==\n", 1679315147), b"cosignature/v1\ntime 1679315147\no\n5\nAA==\n")
        name, id_hex, b64 = w.vkey.split("+")
        raw = base64.b64decode(b64)
        self.assertEqual(raw[:1], b"\x04")  # signed-note type byte for timestamped Ed25519 cosignatures
        self.assertEqual(id_hex, hashlib.sha256(name.encode() + b"\n" + raw).digest()[:4].hex())
        line = w.cosign("o\n5\nAA==\n", timestamp=1679315147)
        payload = base64.b64decode(line.split(" ")[2])
        self.assertEqual((len(payload), payload[:4].hex(), payload[4:12]), (76, id_hex, (1679315147).to_bytes(8, "big")))
        self.assertEqual(CosignatureVerifier(w.vkey).verify("o\n5\nAA==\n", payload[4:]), 1679315147)
        self.assertIsNone(CosignatureVerifier(w.vkey).verify("o\n6\nAA==\n", payload[4:]))

    def test_type_byte_keeps_ids_apart(self):
        # One name and seed as a log key (0x01) and as a cosigning key (0x04) must get different key IDs.
        self.assertNotEqual(note.Signer("k.test", bytes(32)).hash, Cosigner("k.test", bytes(32)).id)


class WitnessTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.w1, self.w2 = Cosigner("witness.test/w1", b"\x01" * 32), Cosigner("witness.test/w2", b"\x02" * 32)
        self.wit = Witness(self.w1, {ORIGIN: [LOG.vkey]}, Path(self.dir.name) / "w1.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_grows_with_the_log_and_quorum_verifies(self):
        h = leaves(5)
        self.assertEqual(self.wit.add_checkpoint(request(0, [], cp(h)))[0], 200)
        h8 = leaves(8)
        status, line, _ = self.wit.add_checkpoint(request(5, merkle.consistency_proof(5, h8), cp(h8)))
        self.assertEqual(status, 200)
        other = Witness(self.w2, {ORIGIN: [LOG.vkey]}, Path(self.dir.name) / "w2.json")
        line2 = other.add_checkpoint(request(0, [], cp(h8)))[1]
        body, names = verify_cosigned(cp(h8) + line + line2, [LOG.vkey], [self.w1.vkey, self.w2.vkey], 2)
        self.assertEqual(names, ["witness.test/w1", "witness.test/w2"])
        with self.assertRaises(ValueError):
            verify_cosigned(cp(h8) + line, [LOG.vkey], [self.w1.vkey, self.w2.vkey], 2)
        # state survives a restart
        again = Witness(self.w1, {ORIGIN: [LOG.vkey]}, Path(self.dir.name) / "w1.json")
        self.assertEqual(again.add_checkpoint(request(0, [], cp(h8)))[:2], (409, "8\n"))

    def test_fork_is_refused(self):
        h = leaves(5)
        self.wit.add_checkpoint(request(0, [], cp(h)))
        forked = leaves(5, b"backdated")  # same size, different history: the backdating attack
        self.assertEqual(self.wit.add_checkpoint(request(5, [], cp(forked)))[0], 422)
        bigger_fork = leaves(8, b"backdated")
        proof = merkle.consistency_proof(5, bigger_fork)
        self.assertEqual(self.wit.add_checkpoint(request(5, proof, cp(bigger_fork)))[0], 422)

    def test_errors_follow_the_spec(self):
        h = leaves(3)
        self.assertEqual(self.wit.add_checkpoint(request(2, [], cp(h)))[:2], (409, "0\n"))
        self.assertEqual(self.wit.add_checkpoint(request(4, [], cp(h)))[0], 400)
        stranger = note.Signer(ORIGIN, b"\x09" * 32)
        self.assertEqual(self.wit.add_checkpoint(request(0, [], cp(h, stranger)))[0], 403)
        unknown = note.sign(note.checkpoint("other.test/log", 3, merkle.root(h)), note.Signer("other.test/log", bytes(32)))
        self.assertEqual(self.wit.add_checkpoint(request(0, [], unknown))[0], 404)
        self.assertEqual(self.wit.add_checkpoint(request(0, [b"x" * 32], cp(h)))[0], 422)
        self.assertEqual(self.wit.add_checkpoint("old 01\n\n" + cp(h))[0], 400)

    def test_log_key_rotation_keeps_one_history(self):
        # SECURITY.md: same origin, new key. Witnesses restart trusting both keys, keep their state, and only
        # cosign the new key's checkpoint if it extends what the old key signed. Then the old key is dropped.
        new = note.Signer(ORIGIN, b"\x07" * 32)
        state = Path(self.dir.name) / "w1.json"
        h5, h8 = leaves(5), leaves(8)
        self.assertEqual(self.wit.add_checkpoint(request(0, [], cp(h5)))[0], 200)
        both = Witness(self.w1, {ORIGIN: [LOG.vkey, new.vkey]}, state)
        fork = leaves(8, b"stolen")
        self.assertEqual(both.add_checkpoint(request(5, merkle.consistency_proof(5, fork), cp(fork, new)))[0], 422)
        status, line, _ = both.add_checkpoint(request(5, merkle.consistency_proof(5, h8), cp(h8, new)))
        self.assertEqual(status, 200)
        verify_cosigned(cp(h8, new) + line, [LOG.vkey, new.vkey], [self.w1.vkey], 1)  # a phone pinning both
        only_new = Witness(self.w1, {ORIGIN: [new.vkey]}, state)
        self.assertEqual(only_new.add_checkpoint(request(8, [], cp(h8)))[0], 403)  # the old key is refused


if __name__ == "__main__":
    unittest.main()
