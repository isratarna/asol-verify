"""The log as static files, in the C2SP tlog-tiles layout (plan §4.7), so anyone can audit it without our API.

    <dir>/checkpoint                       the latest (cosigned) checkpoint
    <dir>/tile/<L>/<N>[.p/<W>]             hashes at tree height 8*L, nodes 256*N to 256*N+W-1, 32 bytes each
    <dir>/tile/entries/<N>[.p/<W>]         the leaves themselves, each prefixed by its 16-bit big-endian length

A tile holds only complete subtrees; the last tile of a level may be partial (.p/<W>). N is written in
three-digit groups, all but the last prefixed with x: 1234067 -> x001/x234/067.
"""
import shutil
from pathlib import Path

from src.ledger import merkle

WIDTH = 256
HEIGHT = 8  # log2(WIDTH): one tile level spans 8 tree levels


def tile_path(level, index, width=WIDTH):
    s = str(index)
    s = "0" * (-len(s) % 3) + s
    groups = [s[i:i + 3] for i in range(0, len(s), 3)]
    path = "/".join(["x" + g for g in groups[:-1]] + [groups[-1]])
    return f"tile/{level}/{path}" + (f".p/{width}" if width < WIDTH else "")


def levels(hashes):
    """[leaf hashes, height-8 node hashes, height-16 node hashes, ...]: complete subtrees only."""
    out, cur = [], list(hashes)
    while cur:
        out.append(cur)
        for _ in range(HEIGHT):
            cur = [merkle.node_hash(cur[i], cur[i + 1]) for i in range(0, len(cur) - 1, 2)]
    return out


def _chunks(items):
    for i in range(0, len(items), WIDTH):
        yield i // WIDTH, items[i:i + WIDTH]


def write(out_dir, leaves, checkpoint):
    """Rewrite out_dir from scratch: tiles for every leaf, then the checkpoint (written last, so a reader that
    sees it finds every tile it names)."""
    out_dir = Path(out_dir)
    if (out_dir / "tile").exists():
        shutil.rmtree(out_dir / "tile")
    files = {}
    for level, hashes in enumerate(levels([merkle.leaf_hash(x) for x in leaves])):
        for n, chunk in _chunks(hashes):
            files[tile_path(level, n, len(chunk))] = b"".join(chunk)
    for n, chunk in _chunks(leaves):
        files[tile_path("entries", n, len(chunk))] = b"".join(len(x).to_bytes(2, "big") + x for x in chunk)
    for rel, data in files.items():
        path = out_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (out_dir / "checkpoint").write_text(checkpoint, encoding="utf-8", newline="")  # served as is: LF, never CRLF
    return len(files)


def read_leaves(out_dir, size):
    """The first size leaves, from the entry bundles."""
    leaves = []
    for n in range(-(-size // WIDTH)):
        width = min(WIDTH, size - n * WIDTH)
        data, at = (Path(out_dir) / tile_path("entries", n, width)).read_bytes(), 0
        while at < len(data):
            k = int.from_bytes(data[at:at + 2], "big")
            leaves.append(data[at + 2:at + 2 + k])
            at += 2 + k
    return leaves


def read_hashes(out_dir, level, count):
    """The first count node hashes at tile level level."""
    out = []
    for n in range(-(-count // WIDTH)):
        data = (Path(out_dir) / tile_path(level, n, min(WIDTH, count - n * WIDTH))).read_bytes()
        out += [data[i:i + 32] for i in range(0, len(data), 32)]
    return out
