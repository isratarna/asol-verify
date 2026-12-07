"""How the logged notices word their own start of force ("কার্যকর"): the measurement behind not parsing it yet.

    python -I src/compiler/effective_survey.py      # counts, then each dated clause in context

Each "কার্যকর" in a current notice is one of: "অবিলম্বে" (immediately) nearby; a date in the 90 characters before
it; or other. Notices without the word are counted once.
"""
import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

from src.compiler import dates  # noqa: E402
from src.ingest import DB  # noqa: E402
from src.ledger.store import Store  # noqa: E402

WINDOW = 90


def survey(rows):
    counts, dated = collections.Counter(), []
    for row in rows:
        text = row["text_canon"]
        hits = list(re.finditer("কার্যকর", text))
        if not hits:
            counts["no কার্যকর"] += 1
        for m in hits:
            before = text[max(0, m.start() - WINDOW):m.start()]
            if "অবিলম্বে" in text[max(0, m.start() - WINDOW):m.end() + 25]:
                counts["অবিলম্বে (immediately)"] += 1
            elif dates.find_dates(before):
                counts["a date before it"] += 1
                dated.append((row["issued_on"], (before + text[m.start():m.end() + 25]).replace("\n", " ")))
            else:
                counts["other"] += 1
    return counts, dated


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    counts, dated = survey(Store(str(DB)).current())
    print(dict(counts))
    for issued, ctx in dated:
        print(f"  issued {issued} | {ctx}")
