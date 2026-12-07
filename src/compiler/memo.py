"""Memo-number (স্মারক নং) grammar: find, parse and key memo numbers in notice text (plan §4.3, §5.2).

Two schemes cover ~95% of dotted memo numbers in the 2026 Gazette index (docs/phase0-survey.md):
  enothi  2.2.4.3.3.2.4.2 + serial   ০৪.০০.০০০০.০০০.৪২১.৫৬.০০১১.২৬.৫৯
  legacy  2.2.4.3.2.3.2   + serial   ১৭.০০.০০০০.০৯০.৪৪.০১৬.২৫-৫৮
The year part is the year the FILE was opened, not the issue year, so it is only suspicious when it
is later than the issue date. The format is a red-flag check, never proof: forgers copy it (S5).

    python -I src/compiler/memo.py     # the measurements quoted in docs/phase0-survey.md
"""
import re
from dataclasses import dataclass, replace
from datetime import date

DIGIT = "[০-৯0-9]"
TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
# A segment may carry a part qualifier, ০০২০(অংশ-২); it stays in the key because it tells memos apart. OCR may
# put one space before it.
SEG = rf"{DIGIT}+(?: ?\([^().\n]{{1,12}}\))?"
# Linear-time: digit runs, '(' and '.' are disjoint and the qualifier is bounded, so there is one way to match.
# OCR often puts a space after a dot inside a memo (০৬. ০০৪); one space is allowed there, never two.
MEMO = re.compile(rf"(?<![০-৯0-9.])({SEG}(?:\. ?{SEG}){{4,}})(?:\s?[-/]\s?({DIGIT}{{1,6}}))?(?![০-৯0-9])")
SCHEMES = {"enothi": (2, 2, 4, 3, 3, 2, 4, 2), "legacy": (2, 2, 4, 3, 2, 3, 2)}
# Slash-separated memos (Education Board: উমা/পরী/২০২৬/২১৭৬), taken only after a স্মারক label because the shape
# alone also matches dates and paths. Bounded segments keep it linear-time.
SLASHED = re.compile(rf"স্মারক\s*(?:নং|নম্বর)\s*[:ঃ-]?\s*((?:[^\s/:ঃ,।]{{1,20}}/){{2,6}}{DIGIT}{{1,6}})(?![০-৯0-9])")


@dataclass(frozen=True)
class Memo:
    start: int  # span in the source text: the engine cuts the value out itself (V3)
    end: int
    scheme: str  # enothi | legacy | slashed | unknown
    fixed: tuple  # ASCII-digit segments of the file reference
    serial: str | None
    file_year: int | None

    @property
    def key(self):
        """Lookup key: the same memo written with '.', '-' or '/' before the serial gets one key."""
        if self.scheme == "slashed":
            return "/".join(self.fixed + (self.serial,))
        return ".".join(self.fixed) + (f"/{self.serial}" if self.serial else "")


def parse(match):
    segs = match.group(1).translate(TO_ASCII).replace(" ", "").split(".")
    tail = match.group(2) and match.group(2).translate(TO_ASCII)
    lens = tuple(len(seg.split("(")[0]) for seg in segs)
    for scheme, shape in SCHEMES.items():
        n = len(shape)
        # the year part may be written in full (2026); the serial is either one more dotted segment or the tail
        year = segs[n - 1].split("(")[0] if len(segs) >= n else ""  # the year may carry a part, ২৬(অংশ-৩)
        if lens[: n - 1] == shape[:-1] and len(segs) >= n and lens[n - 1] in (2, 4) and year.isdigit() \
                and len(segs) <= n + (tail is None):
            serial = segs[n] if len(segs) > n else tail
            yy = int(year)
            return Memo(match.start(), match.end(), scheme, tuple(segs[:n]), serial, yy if yy > 999 else 2000 + yy)
    return Memo(match.start(), match.end(), "unknown", tuple(segs), tail, None)


def find_memos(text):
    """Every memo number in text order: dotted ones anywhere, slashed ones after a স্মারক label."""
    # A memo running straight into a letter (২১তেংশ: OCR's reading of ২১(অংশ) was cut short): its key is not
    # trusted, so it is kept, at its place, as an unknown format, never read as a shorter memo.
    found = [replace(parse(m), scheme="unknown") if text[m.end():m.end() + 1].isalpha() else parse(m)
             for m in MEMO.finditer(text)]
    for m in SLASHED.finditer(text):
        if not any(d.start < m.end(1) and m.start(1) < d.end for d in found):
            segs = m.group(1).translate(TO_ASCII).split("/")
            year = next((int(x) for x in segs if len(x) == 4 and x.isdigit() and x[:2] in ("19", "20")), None)
            found.append(Memo(m.start(1), m.end(1), "slashed", tuple(segs[:-1]), segs[-1], year))
    return sorted(found, key=lambda x: x.start)


def red_flags(memo, issued_on: date):
    flags = []
    if memo.scheme == "unknown":
        flags.append("MEMO_FORMAT_UNRECOGNISED")
    if memo.file_year and memo.file_year > issued_on.year:
        flags.append("MEMO_FILE_YEAR_AFTER_ISSUE_DATE")
    return flags


def gazette_report(path):
    import collections
    import json

    rows = [json.loads(line) for line in open(path, encoding="utf-8")]
    schemes, years, flags, by_key = (collections.Counter(), collections.defaultdict(collections.Counter),
                                     collections.Counter(), collections.defaultdict(list))
    for r in rows:
        found = find_memos(r["title"])
        if not found:
            continue
        m, issued = found[0], date.fromisoformat(r["date"])
        schemes[m.scheme] += 1
        if m.file_year:
            gap = issued.year - m.file_year
            years[m.scheme]["same year" if gap == 0 else "1 year earlier" if gap == 1 else "other"] += 1
        flags.update(red_flags(m, issued))
        by_key[m.key].append(r)
    shared = [v for v in by_key.values() if len(v) > 1]
    print(f"{len(rows)} Gazette entries, {sum(schemes.values())} with a dotted memo number: {dict(schemes)}")
    for scheme, c in years.items():
        print(f"  {scheme}: year part vs issue year {dict(c)} (n={sum(c.values())})")
    print(f"red flags on these genuine entries: {dict(flags)}")
    print(f"memo keys shared by more than one entry: {len(shared)} keys, {sum(map(len, shared))} entries; "
          f"{sum(len({r['date'] for r in v}) == 1 for v in shared)} groups on one day, "
          f"{sum(len({r['title'] for r in v}) == 1 for v in shared)} with identical titles")


if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.stdout.reconfigure(encoding="utf-8")
    gazette_report(Path(__file__).resolve().parents[2] / "data" / "fixtures" / "gazette_index.jsonl")
