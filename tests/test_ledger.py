"""python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ledger import merkle, note  # noqa: E402

# Certificate Transparency reference tree (RFC 6962 test data): leaf inputs and the root at each size.
CT_LEAVES = ["", "00", "10", "2021", "3031", "40414243", "5051525354555657", "606162636465666768696a6b6c6d6e6f"]
CT_ROOTS = [
    "6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d",
    "fac54203e7cc696cf0dfcb42c92a1d9dbaf70ad9e621f4bd8d98662f00e3c125",
    "aeb6bcfe274b70a14fb067a5e5578264db0fa9b51af5e0ba159158f329e06e77",
    "d37ee418976dd95753c1c73862b9398fa2a2cf9b4ff0fdfe8b30cd95209614b7",
    "4e3bbb1f7b478dcfe71fb631631519a3bca12c9aefca1612bfce4c13a86264d4",
    "76e67dadbcdf1e10e1b74ddc608abd2f98dfb16fbce75277b5232a127f2087ef",
    "ddb89be403809e325750d3d263cd78929c2942b7942a34b77e122c9594a74c8c",
    "5dc9da79a70659a9ad559cb701ded9a2ab9d823aad2f4960cfe370eff4604328",
]
# golang.org/x/mod/sumdb/note documentation example.
GO_SKEY = "PRIVATE+KEY+PeterNeumann+c74f20a3+AYEKFALVFGyNhPJEMzD1QIDr+Y7hfZx09iUvxdXHKDFz"
GO_VKEY = "PeterNeumann+c74f20a3+ARpc2QcUPDhMQegwxbzhKqiBfsVkmqq/LDE4izWy10TW"
GO_TEXT = "If you think cryptography is the answer to your problem,\nthen you don't know what your problem is.\n"
GO_SIG = "— PeterNeumann x08go/ZJkuBS9UG/SffcvIAQxVBtiFupLLr8pAcElZInNIuGUgYN1FFYC2pZSNXgKvqfqdngotpRZb6KE6RyyBwJnAM=\n"

HASHES = [merkle.leaf_hash(f"notice {i}".encode()) for i in range(40)]


class MerkleTest(unittest.TestCase):
    def test_ct_reference_roots(self):
        hashes = [merkle.leaf_hash(bytes.fromhex(x)) for x in CT_LEAVES]
        self.assertEqual(merkle.root([]).hex(), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
        for size, want in enumerate(CT_ROOTS, 1):
            self.assertEqual(merkle.root(hashes[:size]).hex(), want, size)

    def test_every_inclusion_proof_verifies_and_tampering_fails(self):
        for n in range(1, len(HASHES) + 1):
            tree, r = HASHES[:n], merkle.root(HASHES[:n])
            for i in range(n):
                proof = merkle.inclusion_proof(i, tree)
                self.assertTrue(merkle.verify_inclusion(i, n, tree[i], proof, r), (i, n))
                other = tree[(i + 1) % n] if n > 1 else merkle.leaf_hash(b"forged")
                self.assertFalse(merkle.verify_inclusion(i, n, other, proof, r), (i, n))  # QR copied to another leaf
                if proof:
                    bad = [proof[0][:-1] + bytes([proof[0][-1] ^ 1])] + proof[1:]  # one flipped bit
                    self.assertFalse(merkle.verify_inclusion(i, n, tree[i], bad, r), (i, n))
                    self.assertFalse(merkle.verify_inclusion(i, n, tree[i], proof[:-1], r), (i, n))
                # The size is not checked against the proof here: it comes from the signed checkpoint with r.

    def test_every_consistency_proof_verifies(self):
        for n in range(1, len(HASHES) + 1):
            for m in range(1, n + 1):
                proof = merkle.consistency_proof(m, HASHES[:n])
                old, new = merkle.root(HASHES[:m]), merkle.root(HASHES[:n])
                self.assertTrue(merkle.verify_consistency(m, n, proof, old, new), (m, n))
                if m < n:
                    self.assertFalse(merkle.verify_consistency(m, n, proof, new, new), (m, n))

    def test_rewritten_history_is_not_consistent(self):
        # The operator backdates a notice by swapping leaf 3; the new tree cannot be proven an extension.
        forked = HASHES[:3] + [merkle.leaf_hash(b"backdated fake")] + HASHES[4:20]
        old = merkle.root(HASHES[:10])
        for m in range(4, 11):
            proof = merkle.consistency_proof(m, forked)
            self.assertFalse(merkle.verify_consistency(m, 20, proof, merkle.root(HASHES[:m]), merkle.root(forked)))
        self.assertFalse(merkle.verify_consistency(10, 20, merkle.consistency_proof(10, forked), old,
                                                   merkle.root(forked)))


class NoteTest(unittest.TestCase):
    def test_go_reference_key_and_signature(self):
        signer = note.Signer.from_skey(GO_SKEY)
        self.assertEqual(signer.vkey, GO_VKEY)
        self.assertEqual(note.sign(GO_TEXT, signer), GO_TEXT + "\n" + GO_SIG)
        self.assertEqual(note.open_note(GO_TEXT + "\n" + GO_SIG, [note.Verifier(GO_VKEY)]), (GO_TEXT, ["PeterNeumann"]))

    def test_signed_checkpoint_round_trip_and_tamper(self):
        log = note.Signer("asol.example/log/v1", bytes(range(32)))
        witness = note.Signer("witness.example", bytes(range(1, 33)))
        body = note.checkpoint("asol.example/log/v1", 20, merkle.root(HASHES[:20]))
        signed = note.sign(body, log, witness)
        verifiers = [note.Verifier(log.vkey), note.Verifier(witness.vkey)]
        text, names = note.open_note(signed, verifiers)
        self.assertEqual(names, ["asol.example/log/v1", "witness.example"])
        self.assertEqual(note.parse_checkpoint(text), ("asol.example/log/v1", 20, merkle.root(HASHES[:20])))

        with self.assertRaises(ValueError):  # one edited digit in the tree size
            note.open_note(signed.replace("\n20\n", "\n21\n"), verifiers)
        self.assertEqual(note.open_note(signed, [])[1], [])  # no pinned keys -> nothing verified

    def test_malformed_checkpoints(self):
        for bad in ["origin\n২০\n" + "A" * 43 + "=\n", "origin\n020\nAAAA\n", "origin\n20\nAAAA\n", "origin\n20\n", "origin\nx\n" + "A" * 44 + "\n"]:
            with self.assertRaises(ValueError):
                note.parse_checkpoint(bad)


if __name__ == "__main__":
    unittest.main()
