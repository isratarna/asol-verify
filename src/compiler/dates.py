"""Date grammar for notices: Gregorian dates in Bangla or English, Bangla-calendar dates, weekdays
(plan §2.2 red flags, §5.2). Notices usually carry both: "১৬ আশ্বিন ১৪৩৩ / ০১ অক্টোবর ২০২৬".

Bangla calendar as revised by the Government of Bangladesh: 1 Boishakh = 14 April.
  from 1426 (2019 revision): Boishakh-Ashwin 31 days, Kartik-Magh 30, Falgun 29 (30 in a leap year), Chaitra 30
  before 1426 (1987 revision): Boishakh-Bhadro 31 days, the rest 30, Falgun 31 in a leap year
A mismatch between the two dates is a weak red flag only: offices and converters do disagree.
"""
import re
import unicodedata
from datetime import date, timedelta

TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
N = "[০-৯0-9]"

# Spelling variants seen in notices; matched as whole alternatives, longest first.
EN_MONTHS = {
    1: ["জানুয়ারি", "জানুয়ারী", "january", "jan"], 2: ["ফেব্রুয়ারি", "ফেব্রুয়ারী", "february", "feb"],
    3: ["মার্চ", "march", "mar"], 4: ["এপ্রিল", "april", "apr"], 5: ["মে", "may"], 6: ["জুন", "june", "jun"],
    7: ["জুলাই", "july", "jul"], 8: ["আগস্ট", "আগষ্ট", "august", "aug"],
    9: ["সেপ্টেম্বর", "september", "sept", "sep"], 10: ["অক্টোবর", "october", "oct"],
    11: ["নভেম্বর", "november", "nov"], 12: ["ডিসেম্বর", "december", "dec"],
}
BN_MONTHS = {
    1: ["বৈশাখ"], 2: ["জ্যৈষ্ঠ", "জৈষ্ঠ"], 3: ["আষাঢ়", "আষাঢ়", "আষাঢ"], 4: ["শ্রাবণ", "শ্রাবন"], 5: ["ভাদ্র"],
    6: ["আশ্বিন"], 7: ["কার্তিক", "কার্ত্তিক"], 8: ["অগ্রহায়ণ", "অগ্রহায়ন", "অগ্রহায়ণ"], 9: ["পৌষ"],
    10: ["মাঘ"], 11: ["ফাল্গুন"], 12: ["চৈত্র"],
}
WEEKDAYS = {"সোমবার": 0, "মঙ্গলবার": 1, "বুধবার": 2, "বৃহস্পতিবার": 3, "শুক্রবার": 4, "শনিবার": 5, "রবিবার": 6}


def _alt(months):
    # Input is canonical text, which is NFC: য় ড় ঢ় are composition exclusions, so NFC splits them in two.
    names = {unicodedata.normalize("NFC", n): m for m, ns in months.items() for n in ns}
    names = sorted(names.items(), key=lambda x: -len(x[0]))
    return "|".join(re.escape(n) for n, _ in names), {n.lower(): m for n, m in names}


_EN_ALT, _EN_LOOKUP = _alt(EN_MONTHS)
_BN_ALT, _BN_LOOKUP = _alt(BN_MONTHS)
# "০১ অক্টোবর ২০২৬", "1 October, 2026", "অক্টোবর ০১, ২০২৬", "১৯/১১/২০২৬", "19-11-2026", "০১.১০.২০২৬"
EN_DAY_MONTH = re.compile(rf"(?<!{N})({N}{{1,2}})\s*({_EN_ALT})[,\s]+({N}{{4}})(?!{N})", re.I)
EN_MONTH_DAY = re.compile(rf"(?<![\w])({_EN_ALT})\s+({N}{{1,2}}),?\s+({N}{{4}})(?!{N})", re.I)
# Not inside a memo number: no digit or '.digit' on either side (a sentence-ending '.' is fine).
EN_NUMERIC = re.compile(rf"(?<![০-৯0-9.])({N}{{1,2}})[/.-]({N}{{1,2}})[/.-]({N}{{4}})(?![০-৯0-9]|\.{N})")
# Requires a 4-digit year in the 14xx range: Bangla-calendar years currently run 1430-1440.
BN_DATE = re.compile(rf"(?<!{N})({N}{{1,2}})\s*({_BN_ALT})[,\s]+(১৪{N}{{2}}|14{N}{{2}})(?!{N})")


def _num(s):
    return int(s.translate(TO_ASCII))


def _leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def _month_lengths(bs_year):
    leap = _leap(bs_year + 594)  # Falgun of BS year Y falls in Feb/Mar of Gregorian year Y + 594
    if bs_year >= 1426:
        return [31] * 6 + [30, 30, 30, 30, 30 if leap else 29, 30]
    return [31] * 5 + [30] * 5 + [31 if leap else 30, 30]


def bangla_to_gregorian(day, month, bs_year):
    lengths = _month_lengths(bs_year)
    if not 1 <= month <= 12 or not 1 <= day <= lengths[month - 1]:
        raise ValueError(f"no such Bangla date: {day}/{month}/{bs_year}")
    return date(bs_year + 593, 4, 14) + timedelta(days=sum(lengths[: month - 1]) + day - 1)


def gregorian_to_bangla(d):
    bs_year = d.year - 593 if d >= date(d.year, 4, 14) else d.year - 594
    offset = (d - date(bs_year + 593, 4, 14)).days
    for month, length in enumerate(_month_lengths(bs_year), 1):
        if offset < length:
            return offset + 1, month, bs_year
        offset -= length


def find_dates(text):
    """Every date in canonical (NFC) text as (start, end, calendar, date); invalid dates are skipped."""
    found = []
    for rx, cal in ((EN_DAY_MONTH, "en"), (EN_MONTH_DAY, "en"), (EN_NUMERIC, "en"), (BN_DATE, "bn")):
        for m in rx.finditer(text):
            g = m.groups()
            try:
                if rx is EN_DAY_MONTH:
                    d = date(_num(g[2]), _EN_LOOKUP[g[1].lower()], _num(g[0]))
                elif rx is EN_MONTH_DAY:
                    d = date(_num(g[2]), _EN_LOOKUP[g[0].lower()], _num(g[1]))
                elif rx is EN_NUMERIC:  # Bangladesh writes day first
                    d = date(_num(g[2]), _num(g[1]), _num(g[0]))
                else:
                    d = bangla_to_gregorian(_num(g[0]), _BN_LOOKUP[g[1]], _num(g[2]))
            except ValueError:
                continue
            found.append((m.start(), m.end(), cal, d))
    return sorted(found)


def notice_date(text):
    """The date printed on the notice: the first Bangla-calendar date whose line, or the next line (letterheads
    stack the two) when its own prints no Gregorian date, also carries the same day in the Gregorian calendar. A Gazette masthead prints only the publication date, so it never qualifies.
    Two calendars agreeing is the self-check; None means no such pair, so the date needs review."""
    found = dual_date(text)
    return found and found[2]


def dual_date(text):
    """notice_date with its place: (start, end, date) of the Bangla-calendar half, or None."""
    found = [(text.count("\n", 0, s), s, e, cal, d) for s, e, cal, d in find_dates(text)]
    en = {(line, d) for line, _, _, cal, d in found if cal == "en"}
    en_lines = {line for line, _ in en}
    # The next line counts only when this line prints no Gregorian date: one printed beside it that disagrees is a
    # red flag, never to be paired past.
    return next(((s, e, d) for line, s, e, cal, d in found
                 if cal == "bn" and ((line, d) in en or (line not in en_lines and (line + 1, d) in en))), None)


def red_flags(text):
    """Dual-calendar and weekday disagreements in a notice header. Weak signals, never a verdict."""
    dates = find_dates(text)
    en = {d for *_, cal, d in dates if cal == "en"}
    bn = {d for *_, cal, d in dates if cal == "bn"}
    flags = []
    if en and bn and not en & bn:
        flags.append("BANGLA_AND_ENGLISH_DATES_DISAGREE")
    for name, wd in WEEKDAYS.items():
        if name in text and en and all(d.weekday() != wd for d in en):
            flags.append("WEEKDAY_DOES_NOT_MATCH_DATE")
    return flags
