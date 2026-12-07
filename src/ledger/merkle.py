"""RFC 6962 / RFC 9162 §2.1 Merkle tree: tree hash, inclusion and consistency proofs and their verifiers.

Hashes are 32-byte SHA-256 values; leaves are hashed as SHA-256(0x00 || leaf), nodes as SHA-256(0x01 || l || r).
shortcut: proofs are recomputed from the full list of leaf hashes (O(n log n)); serve stored tiles
(C2SP tlog-tiles) once the log passes ~10^5 leaves.
"""
from hashlib import sha256


def leaf_hash(leaf: bytes) -> bytes:
    return sha256(b"\x00" + leaf).digest()


def node_hash(left: bytes, right: bytes) -> bytes:
    return sha256(b"\x01" + left + right).digest()


def _split(n):
    """Largest power of two smaller than n (n >= 2)."""
    return 1 << ((n - 1).bit_length() - 1)


def root(hashes) -> bytes:
    """MTH over a list of leaf hashes."""
    n = len(hashes)
    if n == 0:
        return sha256(b"").digest()
    if n == 1:
        return hashes[0]
    k = _split(n)
    return node_hash(root(hashes[:k]), root(hashes[k:]))


def inclusion_proof(index, hashes):
    n = len(hashes)
    if not 0 <= index < n:
        raise IndexError(f"leaf {index} not in a tree of {n}")
    if n == 1:
        return []
    k = _split(n)
    if index < k:
        return inclusion_proof(index, hashes[:k]) + [root(hashes[k:])]
    return inclusion_proof(index - k, hashes[k:]) + [root(hashes[:k])]


def consistency_proof(old_size, hashes):
    if not 0 < old_size <= len(hashes):
        raise ValueError(f"no consistency proof from {old_size} to {len(hashes)}")

    def sub(m, h, complete):
        n = len(h)
        if m == n:
            return [] if complete else [root(h)]
        k = _split(n)
        if m <= k:
            return sub(m, h[:k], complete) + [root(h[k:])]
        return sub(m - k, h[k:], False) + [root(h[:k])]

    return sub(old_size, hashes, True)


def verify_inclusion(index, size, leaf_h, proof, root_h) -> bool:
    """RFC 9162 §2.1.3.2."""
    return inclusion_root(index, size, leaf_h, proof) == root_h


def inclusion_root(index, size, leaf_h, proof):
    """The root an inclusion proof folds to, or None if the proof has the wrong shape for this tree."""
    if not 0 <= index < size:
        return None
    fn, sn, r = index, size - 1, leaf_h
    for p in proof:
        if sn == 0:
            return None
        if fn & 1 or fn == sn:
            r = node_hash(p, r)
            while fn and not fn & 1:
                fn, sn = fn >> 1, sn >> 1
        else:
            r = node_hash(r, p)
        fn, sn = fn >> 1, sn >> 1
    return r if sn == 0 else None


def verify_consistency(old_size, new_size, proof, old_root, new_root) -> bool:
    """RFC 9162 §2.1.4.2. A checkpoint is only accepted if this holds against the last one seen."""
    if not 0 < old_size <= new_size:
        return False
    if old_size == new_size:
        return not proof and old_root == new_root
    path = list(proof)
    if old_size & (old_size - 1) == 0:  # an exact power of two: the old root is itself a node of the new tree
        path.insert(0, old_root)
    if not path:
        return False
    fn, sn = old_size - 1, new_size - 1
    while fn & 1:
        fn, sn = fn >> 1, sn >> 1
    fr = sr = path[0]
    for c in path[1:]:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            fr, sr = node_hash(c, fr), node_hash(c, sr)
            while fn and not fn & 1:
                fn, sn = fn >> 1, sn >> 1
        else:
            sr = node_hash(sr, c)
        fn, sn = fn >> 1, sn >> 1
    return sn == 0 and fr == old_root and sr == new_root
