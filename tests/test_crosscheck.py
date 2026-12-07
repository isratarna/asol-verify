"""python -m unittest discover -s tests   (the Go half runs only where Go is installed)"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from test_engine import version  # noqa: E402

from src.crosscheck.export import export  # noqa: E402
from src.ledger import note  # noqa: E402
from src.ledger.store import Store  # noqa: E402

GO = shutil.which("go") or next((p for p in ("C:/Program Files/Go/bin/go.exe",) if Path(p).exists()), None)


@unittest.skipUnless(GO, "Go is not installed")
class GoCrossCheckTest(unittest.TestCase):
    def run_go(self, data):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "cc.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return subprocess.run([GO, "run", ".", str(path)], cwd=ROOT / "src" / "crosscheck" / "go",
                                  capture_output=True, text=True, timeout=300)

    def test_reference_code_agrees_and_refuses_another_key(self):
        s = Store()
        for i in range(7):  # 7 leaves: proofs through an unbalanced tree
            s.append(version(f"bd/mopa/{i}"))
        signer = note.Signer("asol.test/log", bytes(32))
        data = export(s, s.checkpoint("asol.test/log", signer), signer.vkey)
        ok = self.run_go(data)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("root of 7 leaves", ok.stdout)
        other = note.Signer("asol.test/log", bytes([1]) * 32)  # a real key, not ours: the signature must fail
        bad = self.run_go({**data, "vkey": other.vkey})
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("checkpoint signature", bad.stderr)


if __name__ == "__main__":
    unittest.main()
