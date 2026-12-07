"""Notice IR (plan §4.3): canonical display text -> numbered tokens -> fields as token spans.

Every field is a span of the source text; the value is re-cut and re-parsed from the span by the engine (V3),
so a rule (or, later, an LLM pointer) can point but never write a value.
"""
import re

from . import dates, memo

IR_VERSION = 1
TOKEN = re.compile(r"\S+")
# Heading words in the order a notice states its type; the first one found in the first lines wins.
TYPES = (("অফিস আদেশ", "OFFICE_ORDER"), ("প্রজ্ঞাপন", "PRAJNAPAN"), ("পরিপত্র", "PORIPOTRO"),
         ("বিজ্ঞপ্তি", "NOTICE"), ("নোটিশ", "NOTICE"), ("Notification", "PRAJNAPAN"), ("Notice", "NOTICE"))
HEAD_CHARS = 1500  # the type heading sits in the letterhead block
MAX_NUMS = 8  # QR budget: 3 bytes a date, at most 32 bytes (plan §4.7)


# CANCELS (plan §4.3): "<memo> [নং|নম্বর] [স্মারকে] [জারিকৃত] প্রজ্ঞাপন|পরিপত্র|আদেশ [এতদ্বারা] বাতিল করা হলো|বাতিল বলে
# গণ্য হবে". Strict on purpose: the same verb also cancels committees, plots or parts of a notice, and anything
# this does not match stays unrelated (abstain) rather than guessed.
TAIL_DATE = (r"(?:[,;]?\s*(?:তারিখ|তাং)\s*[:ঃ-]?\s*(?:[০-৯0-9]{1,2}[./-][০-৯0-9]{1,2}[./-][০-৯0-9]{2,4}|"
             r"[০-৯0-9]{1,2}\s+\S+,?\s+[০-৯0-9]{4})\s*(?:খ্রি\S*)?)?")  # "<memo>, তারিখ: <date> ..." names the target's date
CANCEL_TAIL = re.compile(r"^" + TAIL_DATE + r"\s*(?:নং|নম্বর)?\s*(?:স্মারকে)?\s*(?:জারিকৃত|জারীকৃত)?\s*(?:অফিস\s*আদেশ|প্রজ্ঞাপন|পরিপত্র|আদেশ)"
                         r"(?:টি)?\s*(?:এতদ্বারা)?\s*বাতিল\s*(?:করা\s*হলো|করা\s*হল|বলে\s*গণ্য\s*হবে)")


# AMENDS: the two forms found in the cached corpus (45 notices, nearly all Election Commission Gazette
# notices): "<memo> মূলে ... জারীকৃত ... বিজ্ঞপ্তিতে নিম্নরূপ সংশোধনী আনয়ন করা হইল" and "<memo> নং পরিপত্র
# সংশোধনপূর্বক". The word between বিজ্ঞপ্তিতে and সংশোধনী is any one token, because OCR misreads নিম্নরূপ.
AMEND_TAIL = re.compile(r"^\s*(?:মূলে|মুলে)[^।]{0,160}?(?:বিজ্ঞপ্তি|প্রজ্ঞাপন|পরিপত্র)(?:তে|টিতে)\s*\S+\s*সংশোধনী\s*"
                        r"(?:আনয়ন|করা)|^\s*(?:নং|নম্বর)?\s*(?:পরিপত্র|প্রজ্ঞাপন|বিজ্ঞপ্তি)\s*সংশোধন\s*পূর্বক")


def relations(text, tokens):
    out = []
    for m in memo.find_memos(text):
        tail = text[m.end:m.end + 200]
        for op, scope, grammar, rule in (("CANCELS", "WHOLE", "cancel_v1", CANCEL_TAIL),
                                         ("AMENDS", "PART", "amend_v1", AMEND_TAIL)):
            hit = rule.match(tail)
            if hit:
                rel = {"op": op, "target": {"span": span_of(tokens, m.start, m.end), "value": m.key},
                       "scope": scope, "grammar": grammar}
                said = sorted(dates.find_dates(tail[:hit.end()]))  # the target's own date, when the wording gives it
                if said:
                    a, b, _, d = said[0]
                    rel["target_date"] = {"span": span_of(tokens, m.end + a, m.end + b), "value": d.isoformat()}
                out.append(rel)
    return out


def tokenize(text):
    return [(m.start(), m.end()) for m in TOKEN.finditer(text)]


def span_of(tokens, start, end):
    """Token range [i, j) covering the characters [start, end)."""
    i = next(k for k, (s, e) in enumerate(tokens) if e > start)
    j = next(k for k in range(len(tokens) - 1, -1, -1) if tokens[k][0] < end) + 1
    return [i, j]


def cut(text, tokens, span):
    return text[tokens[span[0]][0]:tokens[span[1] - 1][1]]


def own_memo(text, tokens=None, not_spans=()):
    # shortcut: the first memo in the text is the notice's own, skipping memos a relation points at (their token
    # spans in not_spans); later ones are references or the copy-distribution line. A PDF holding two notices is
    # not split. Upgrade when a heading-aware splitter exists.
    found = [m for m in memo.find_memos(text)
             if not not_spans or span_of(tokens, m.start, m.end) not in not_spans]
    return found[0] if found else None


def compile_notice(text, source):
    """text is canonical display text; source carries url, raw_sha256, fetched_at, encoding, ocr_fingerprint."""
    tokens = tokenize(text)
    fields = {}
    rels = relations(text, tokens)
    m = own_memo(text, tokens, [r["target"]["span"] for r in rels])  # a cancelled memo is not ours
    if m:
        fields["memo_no"] = {"span": span_of(tokens, m.start, m.end), "method": "rule",
                             "grammar": f"memo_{m.scheme}_v1", "value": m.key}
    d = dates.dual_date(text)
    if d:
        fields["issued_on"] = {"span": span_of(tokens, d[0], d[1]), "method": "rule", "grammar": "dual_date_v1",
                               "value": d[2].isoformat()}
    kind = "UNKNOWN"
    for word, name in TYPES:
        at = text.find(word, 0, HEAD_CHARS)
        if at >= 0:
            kind = name
            fields["type"] = {"span": span_of(tokens, at, at + len(word)), "method": "rule", "value": name}
            break
    nums = list(dict.fromkeys(dt.isoformat() for *_, dt in dates.find_dates(text)))[:MAX_NUMS]
    return {"ir_version": IR_VERSION, "source": {**source, "tokens": len(tokens)}, "fields": fields,
            "type": kind, "nums": nums, "relations": rels,
            "provenance": {"rules": sorted({f["grammar"] for f in fields.values() if "grammar" in f}),
                           "model": None, "prompt_sha256": None}}
