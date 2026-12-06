"""V4 diff-proof (plan §4.4): the words an ALTERED verdict highlights must be exactly the words that differ.

The matcher aligns with difflib; this module recomputes the difference with a plain longest-common-subsequence
table, sharing no code with it. If the two disagree, the verdict cannot be ALTERED (fail closed).
"""
import collections


def lcs_changes(a, b):
    """Words of a missing from b and words of b missing from a, under one longest common subsequence."""
    n, m = len(a), len(b)
    table = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        row, below = table[i], table[i + 1]
        for j in range(m - 1, -1, -1):
            row[j] = below[j + 1] + 1 if a[i] == b[j] else max(below[j], row[j + 1])
    removed, added, i, j = [], [], 0, 0
    while i < n and j < m:
        if a[i] == b[j]:
            i, j = i + 1, j + 1
        elif table[i + 1][j] >= table[i][j + 1]:
            removed.append(a[i])
            i += 1
        else:
            added.append(b[j])
            j += 1
    return removed + a[i:], added + b[j:]


def v4(official, query, declared_removed, declared_added):
    """[] when the declared changes are exactly the recomputed ones (as multisets of words)."""
    removed, added = lcs_changes(official, query)
    same = (collections.Counter(removed) == collections.Counter(declared_removed)
            and collections.Counter(added) == collections.Counter(declared_added))
    return [] if same else ["V4_DIFF_MISMATCH"]
