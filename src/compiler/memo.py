"""Memo-number (স্মারক নং) grammar: find, parse and key memo numbers in notice text (plan §4.3, §5.2).

Two schemes cover ~70% of dotted memo numbers in the 2026 Gazette index (docs/phase0-survey.md):
  enothi  2.2.4.3.3.2.4.2 + serial   ০৪.০০.০০০০.০০০.৪২১.৫৬.০০১১.২৬.৫৯
  legacy  2.2.4.3.2.3.2   + serial   ১৭.০০.০০০০.০৯০.৪৪.০১৬.২৫-৫৮
The year part is the year the FILE was opened, not the issue year, so it is only suspicious when it
is later than the issue date. The format is a red-flag check, never proof: forgers copy it (S5).
"""
import re
from dataclasses import dataclass
from datetime import date

DIGIT = "[০-৯0-9]"
TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
# A segment may carry a part qualifier, ০০২০(অংশ-২); it stays in the key because it tells memos apart.
SEG = rf"{DIGIT}+(?:\([^().\n]{{1,12}}\))?"
# Linear-time: digit runs, '(' and '.' are disjoint and the qualifier is bounded, so there is one way to match.
MEMO = re.compile(rf"(?<![০-৯0-9.])({SEG}(?:\.{SEG}){{4,}})(?:\s?[-/]\s?({DIGIT}{{1,6}}))?(?![০-৯0-9])")
SCHEMES = {"enothi": (2, 2, 4, 3, 3, 2, 4, 2), "legacy": (2, 2, 4, 3, 2, 3, 2)}


@dataclass(frozen=True)
class Memo:
    start: int  # span in the source text: the engine cuts the value out itself (V3)
    end: int
    scheme: str  # enothi | legacy | unknown
    fixed: tuple  # ASCII-digit segments of the file reference
    serial: str | None
    file_year: int | None

    @property
    def key(self):
        """Lookup key: the same memo written with '.', '-' or '/' before the serial gets one key."""
        return ".".join(self.fixed) + (f"/{self.serial}" if self.serial else "")


def parse(match):
    segs = match.group(1).translate(TO_ASCII).split(".")
    tail = match.group(2) and match.group(2).translate(TO_ASCII)
    lens = tuple(len(seg.split("(")[0]) for seg in segs)
    for scheme, shape in SCHEMES.items():
        n = len(shape)
        # the year part may be written in full (2026); the serial is either one more dotted segment or the tail
        if lens[: n - 1] == shape[:-1] and len(segs) >= n and lens[n - 1] in (2, 4) and segs[n - 1].isdigit() \
                and len(segs) <= n + (tail is None):
            serial = segs[n] if len(segs) > n else tail
            yy = int(segs[n - 1])
            return Memo(match.start(), match.end(), scheme, tuple(segs[:n]), serial, yy if yy > 999 else 2000 + yy)
    return Memo(match.start(), match.end(), "unknown", tuple(segs), tail, None)


def find_memos(text):
    return [parse(m) for m in MEMO.finditer(text)]


def red_flags(memo, issued_on: date):
    flags = []
    if memo.scheme == "unknown":
        flags.append("MEMO_FORMAT_UNRECOGNISED")
    if memo.file_year and memo.file_year > issued_on.year:
        flags.append("MEMO_FILE_YEAR_AFTER_ISSUE_DATE")
    return flags
