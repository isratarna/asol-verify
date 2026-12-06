"""Canonical text (plan §4.7): the display form is hashed into the log, the matching form is compared.

Changing anything here changes every hash: tests/golden/canon.json pins the behaviour.
Invisible and look-alike characters are written as escapes so a reviewer can see them.
"""
import hashlib
import re
import unicodedata

_PUNCT = str.maketrans({
    **dict.fromkeys("\u201c\u201d\u201e\u201f\u2033", '"'),  # curly and double-prime quotes
    **dict.fromkeys("\u2018\u2019\u201a\u201b\u2032", "'"),
    **dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2015\u2212", "-"),  # hyphens, dashes, minus
    **dict.fromkeys("\u200b\ufeff\u00ad"),  # zero-width space, BOM, soft hyphen: invisible, never meaningful
})
_SPACE = re.compile("[ \t\u00a0\u1680\u2000-\u200a\u202f\u205f\u3000]+")
_LINES = re.compile("\r\n|[\r\n\u2028\u2029]")
_DIGITS = str.maketrans("\u09e6\u09e7\u09e8\u09e9\u09ea\u09eb\u09ec\u09ed\u09ee\u09ef", "0123456789")
ZWJ, ZWNJ = "\u200d", "\u200c"
KHANDA_TA_LEGACY, KHANDA_TA = "\u09a4\u09cd\u200d", "\u09ce"  # ta + virama + ZWJ, the pre-Unicode-4.1 spelling


def display(text):
    """NFC, plain quotes and dashes, single spaces, no blank lines, one paragraph per line."""
    text = unicodedata.normalize("NFC", text.translate(_PUNCT))  # NFC last: a removed character can split a pair
    lines = (_SPACE.sub(" ", line).strip() for line in _LINES.split(text))
    return "\n".join(line for line in lines if line)


def match(text):
    """From the display form: legacy khanda-ta to the khanda-ta letter, no ZWJ/ZWNJ, Bangla digits to ASCII."""
    text = display(text).replace(KHANDA_TA_LEGACY, KHANDA_TA).replace(ZWJ, "").replace(ZWNJ, "")
    return unicodedata.normalize("NFC", text.translate(_DIGITS))


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
