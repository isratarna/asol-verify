"""E7 (plan §6.2): attacks on QR receipts. Each must be rejected, and the trace must name the step that refused it.

python -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from test_qr import LOG, ORIGIN, W1, W2, fixture  # noqa: E402

from src.ledger import note, qr  # noqa: E402
from src.ledger.store import Store  # noqa: E402
from src.witness.witness import Cosigner  # noqa: E402


class ReceiptAttackTest(unittest.TestCase):
    def setUp(self):
        self.s, self.cp, self.rows, self.payloads = fixture()

    def verify(self, text, checkpoints=None):
        return qr.verify(text, [self.cp] if checkpoints is None else checkpoints, [LOG.vkey],
                         [W1.vkey, W2.vkey], 2)

    def refused_at(self, text, checkpoints=None):
        fields, trace = self.verify(text, checkpoints)
        self.assertIsNone(fields, trace)
        self.assertFalse(trace[-1][1])
        return trace[-1][0]

    def test_no_single_byte_edit_verifies(self):
        # Every byte of every receipt, flipped one bit at a time (8 edits a byte): none may verify.
        for text in self.payloads:
            raw = qr.b45decode(text)
            for i in range(len(raw)):
                for bit in range(8):
                    bad = bytearray(raw)
                    bad[i] ^= 1 << bit
                    with self.subTest(byte=i, bit=bit):
                        self.assertIn(self.refused_at(qr.b45encode(bytes(bad))), (1, 3, 4))

    def test_flipped_proof_byte_fails_at_step_3(self):
        p = qr.unpack(qr.b45decode(self.payloads[0]))
        self.assertTrue(p["proof"])
        raw = bytearray(qr.b45decode(self.payloads[0]))
        at = bytes(raw).index(p["proof"][0])
        raw[at] ^= 0x80
        self.assertEqual(self.refused_at(qr.b45encode(bytes(raw))), 3)

    def test_truncated_or_extended_receipt_fails_at_step_1(self):
        raw = qr.b45decode(self.payloads[0])
        for bad in (raw[:-1], raw[: len(raw) // 2], raw + b"\x00"):
            self.assertEqual(self.refused_at(qr.b45encode(bad)), 1)

    def test_qr_copied_onto_another_notice_shows_the_first_notice(self):
        # The receipt stays valid, but it proves notice 0's fields, and the verifier shows them: a reader of
        # notice 3 sees another issuer and memo number. A copied QR cannot vouch for another notice.
        fields, _ = self.verify(self.payloads[0])
        self.assertEqual((fields["issuer"], fields["memo_no"]), (self.rows[0]["issuer_code"], self.rows[0]["memo_no"]))
        self.assertNotEqual((fields["issuer"], fields["memo_no"]), (self.rows[3]["issuer_code"], self.rows[3]["memo_no"]))

    def test_checkpoint_from_an_impostor_log_fails_at_step_5(self):
        # Same tree and root, but signed by a key the verifier does not pin.
        body = note.checkpoint(ORIGIN, self.s.size(), self.s.root())
        impostor = note.Signer(ORIGIN, b"\x09" * 32)
        cp = note.sign(body, impostor) + W1.cosign(body, 1765000000) + W2.cosign(body, 1765000001)
        self.assertEqual(self.refused_at(self.payloads[0], [cp]), 5)

    def test_cosignatures_moved_from_another_checkpoint_fail_at_step_5(self):
        other = note.checkpoint(ORIGIN, self.s.size() + 1, b"\x11" * 32)
        body = note.checkpoint(ORIGIN, self.s.size(), self.s.root())
        moved = (W1.cosign(other, 1765000000) + W2.cosign(other, 1765000001)).splitlines(keepends=True)
        cp = note.sign(body, LOG) + "".join(moved)
        self.assertEqual(self.refused_at(self.payloads[0], [cp]), 5)

    def test_forked_log_with_a_stolen_log_key_needs_the_witnesses(self):
        # An attacker with the log's own key builds a tree holding a fake notice. Without the witnesses'
        # cosignatures its receipt is refused at step 5; the witnesses refuse a fork (tests/test_witness.py).
        from test_engine import NOTICE, version
        fork = Store()
        for n in range(5):
            fork.append(version(f"bd/mopa/{n}", text=NOTICE + " " * n + ("ভুয়া" if n == 2 else "")))
        body = note.checkpoint(ORIGIN, fork.size(), fork.root())
        cp = note.sign(body, LOG)
        r = fork.current()[2]
        text = qr.pack(r["leaf"], r["log_index"], fork.size(), fork.inclusion_proof(r["log_index"]), fork.root())
        self.assertEqual(self.refused_at(text, [cp]), 5)
        self.assertEqual(self.refused_at(text), 4)  # and the honest checkpoint does not cover it

    def test_checkpoint_for_another_witness_set_fails_at_step_5(self):
        body = note.checkpoint(ORIGIN, self.s.size(), self.s.root())
        rogue = Cosigner("witness.test/w2", b"\x07" * 32)  # a witness's name, not its key
        cp = note.sign(body, LOG) + W1.cosign(body, 1765000000) + rogue.cosign(body, 1765000001)
        self.assertEqual(self.refused_at(self.payloads[0], [cp]), 5)


if __name__ == "__main__":
    unittest.main()
