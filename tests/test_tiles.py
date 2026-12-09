"""python -m unittest discover -s tests"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ledger import merkle, tiles  # noqa: E402


class TilesTest(unittest.TestCase):
    def test_paths_follow_the_spec(self):
        self.assertEqual(tiles.tile_path(0, 1234067), "tile/0/x001/x234/067")
        self.assertEqual(tiles.tile_path(1, 0, 3), "tile/1/000.p/3")
        self.assertEqual(tiles.tile_path("entries", 1000), "tile/entries/x001/000")

    def test_a_reader_rebuilds_the_tree_from_files_alone(self):
        for size in (1, 255, 256, 257, 65536 + 300):
            leaves = [f"leaf {i}".encode() for i in range(size)]
            hashes = [merkle.leaf_hash(x) for x in leaves]
            with tempfile.TemporaryDirectory() as d, self.subTest(size=size):
                tiles.write(d, leaves, "checkpoint text\n")
                self.assertEqual(tiles.read_leaves(d, size), leaves)
                self.assertEqual(merkle.root(tiles.read_hashes(d, 0, size)), merkle.root(hashes))
                level1 = tiles.read_hashes(d, 1, size >> 8)
                self.assertEqual(level1, [merkle.root(hashes[i:i + 256]) for i in range(0, (size >> 8) * 256, 256)])
                if size >> 16:
                    self.assertEqual(tiles.read_hashes(d, 2, 1), [merkle.root(hashes[:65536])])
                self.assertEqual((Path(d) / "checkpoint").read_bytes(), b"checkpoint text\n")  # LF on every OS

    def test_rewrite_drops_stale_partial_tiles(self):
        with tempfile.TemporaryDirectory() as d:
            tiles.write(d, [b"a", b"b"], "c\n")
            tiles.write(d, [b"a", b"b", b"c"], "c\n")
            self.assertFalse((Path(d) / tiles.tile_path(0, 0, 2)).exists())
            self.assertTrue((Path(d) / tiles.tile_path(0, 0, 3)).exists())


if __name__ == "__main__":
    unittest.main()
