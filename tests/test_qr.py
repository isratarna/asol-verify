"""python -m unittest discover -s tests

Also writes tests/vectors/qr.json (when run with ASOL_WRITE_VECTORS=1): the cases the TypeScript verifier must
reproduce byte for byte.
"""
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_engine import NOTICE, version  # noqa: E402

from src.ledger import merkle, note, qr  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.witness.witness import Cosigner  # noqa: E402

ORIGIN = "asol.test/log/v1"
LOG = note.Signer(ORIGIN, bytes(range(32)))
W1, W2 = Cosigner("witness.test/w1", b"\x01" * 32), Cosigner("witness.test/w2", b"\x02" * 32)
VECTORS = Path(__file__).parent / "vectors" / "qr.json"


def fixture():
    s = Store()
    for n in range(5):
        v = version(f"bd/mopa/{n}", text=NOTICE + " " * n)
        if n == 3:
            v["memo_no"] = "উমা/পরী/2026/2176"  # a slashed memo: the UTF-8 encoding path
            v["issuer_code"] = "bisecb"
        s.append(v)
    body = note.checkpoint(ORIGIN, s.size(), s.root())
    cp = note.sign(body, LOG) + W1.cosign(body, 1765000000) + W2.cosign(body, 1765000001)
    rows = s.current()
    payloads = [qr.pack(r["leaf"], r["log_index"], s.size(), s.inclusion_proof(r["log_index"]), s.root())
                for r in rows]
    return s, cp, rows, payloads


def portable(s, cp, rows):
    return [qr.pack(r["leaf"], r["log_index"], s.size(), s.inclusion_proof(r["log_index"]), s.root(), cp)
            for r in rows]


class Base45Test(unittest.TestCase):
    def test_rfc9285_examples(self):
        for raw, enc in [(b"AB", "BB8"), (b"Hello!!", "%69 VD92EX0"), (b"base-45", "UJCLQE7W581"), (b"ietf!", "QED8WEX0")]:
            self.assertEqual(qr.b45encode(raw), enc)
            self.assertEqual(qr.b45decode(enc), raw)
        for bad in ("GGW", "a", "ZZZZ"):
            with self.assertRaises(ValueError):
                qr.b45decode(bad)


class QrTest(unittest.TestCase):
    def setUp(self):
        self.s, self.cp, self.rows, self.payloads = fixture()

    def verify(self, text, quorum=2):
        return qr.verify(text, [self.cp], [LOG.vkey], [W1.vkey, W2.vkey], quorum)

    def test_every_leaf_verifies_and_fields_are_shown(self):
        for row, text in zip(self.rows, self.payloads):
            fields, trace = self.verify(text)
            self.assertIsNotNone(fields, trace)
            self.assertEqual((fields["memo_no"], fields["issued_on"]), (row["memo_no"], row["issued_on"]))
            self.assertEqual([t[0] for t in trace], [1, 2, 3, 4, 5, 6])
        self.assertLessEqual(max(map(len, self.payloads)), 700)

    def test_edited_number_fails_at_a_named_step(self):
        raw = bytearray(qr.b45decode(self.payloads[0]))
        memo_len = raw[5]
        at = 6 + (memo_len + 1) // 2 + 3 + 32 + 1  # first byte of the first num
        raw[at + 2] ^= 1  # the date moves by one day
        fields, trace = self.verify(qr.b45encode(bytes(raw)))
        self.assertIsNone(fields)
        self.assertEqual(trace[-1][:2], (3, False))

    def test_needs_the_witness_quorum(self):
        fields, trace = qr.verify(self.payloads[0], [self.cp], [LOG.vkey], [W1.vkey], 2)
        self.assertEqual((fields, trace[-1][:2]), (None, (5, False)))

    def test_unknown_tree_and_garbage(self):
        self.assertEqual(qr.verify(self.payloads[0], [], [LOG.vkey], [W1.vkey], 1)[1][-1][:2], (4, False))
        self.assertEqual(self.verify("not a payload")[1][-1][:2], (1, False))

    def test_portable_verifies_with_no_cached_checkpoint(self):
        for row, text in zip(self.rows, portable(self.s, self.cp, self.rows)):
            fields, trace = qr.verify(text, [], [LOG.vkey], [W1.vkey, W2.vkey], 2)
            self.assertIsNotNone(fields, trace)
            self.assertEqual(fields["memo_no"], row["memo_no"])
            self.assertEqual([t[0] for t in trace], [1, 2, 3, 4, 5, 6])
            self.assertTrue(trace[3][2].endswith("carried in the QR"))
            self.assertLessEqual(len(qr.b45decode(text)) - len(qr.b45decode(self.payloads[0])), 300)

    def test_portable_forgeries_fail(self):
        text = portable(self.s, self.cp, self.rows)[0]
        raw = bytearray(qr.b45decode(text))
        raw[-1] ^= 1  # last byte of the last cosignature
        self.assertEqual(qr.verify(qr.b45encode(bytes(raw)), [], [LOG.vkey], [W1.vkey, W2.vkey], 2)[1][-1][:2],
                         (5, False))
        other = note.Signer(ORIGIN, bytes([9]) * 32)  # a log key nobody pinned: no checkpoint to rebuild
        self.assertEqual(qr.verify(text, [], [other.vkey], [W1.vkey, W2.vkey], 2)[1][-1][:2], (4, False))
        with self.assertRaises(ValueError):  # a checkpoint for another tree is refused when packing
            r = self.rows[0]
            qr.pack(r["leaf"], r["log_index"], self.s.size() - 1, self.s.inclusion_proof(r["log_index"]),
                    self.s.root(), self.cp)

    def test_no_single_bit_edit_of_a_portable_receipt_verifies(self):  # E7
        raw = qr.b45decode(portable(self.s, self.cp, self.rows)[0])
        for i in range(len(raw)):
            for bit in range(8):
                bad = bytearray(raw)
                bad[i] ^= 1 << bit
                fields, trace = qr.verify(qr.b45encode(bytes(bad)), [], [LOG.vkey], [W1.vkey, W2.vkey], 2)
                self.assertIsNone(fields, f"byte {i} bit {bit}")

    def test_vectors_are_current(self):
        data = {"origin": ORIGIN, "log_vkey": LOG.vkey, "witness_vkeys": [W1.vkey, W2.vkey], "quorum": 2,
                "checkpoint": self.cp, "issuers": qr.ISSUERS,
                "cases": [{"payload": p, "leaf": r["leaf"].decode(), "leaf_hash": merkle.leaf_hash(r["leaf"]).hex(),
                           "memo_no": r["memo_no"], "issued_on": r["issued_on"]}
                          for p, r in zip(self.payloads, self.rows)],
                "portable": portable(self.s, self.cp, self.rows)}
        if os.environ.get("ASOL_WRITE_VECTORS"):
            VECTORS.parent.mkdir(exist_ok=True)
            VECTORS.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        self.assertEqual(json.loads(VECTORS.read_text(encoding="utf-8")), data)


if __name__ == "__main__":
    unittest.main()
