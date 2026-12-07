"""python -m unittest discover -s tests   (the README's trust card must name the keys the verifier pins)"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TrustCardTest(unittest.TestCase):
    def test_every_pinned_key_is_on_the_trust_card(self):
        pins = json.loads((ROOT / "src" / "verifier-pwa" / "src" / "pins.json").read_text(encoding="utf-8"))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        card = readme[readme.index("## Trust card"):]
        card = card[:card.index("\n---")]
        for key in pins["log_vkeys"] + pins["witness_vkeys"]:
            self.assertIn(f"`{key}`", card)
        self.assertIn(f"| Quorum | {pins['quorum']} witness", card)


if __name__ == "__main__":
    unittest.main()
