"""The engine's invariants (plan §4.4) and the gates a notice passes before it is logged.

Every check returns reason codes; an empty list means it passed. A notice with any reason goes to review, never
to the log. The engine trusts no value in the IR: it re-cuts each field from the text and re-parses it (V3).
"""
import re

from src.compiler import dates, memo
from src.compiler.ir import TYPES, cut, tokenize

MIXED_DIGITS = re.compile(r"(?=.*[0-9])(?=.*[০-৯])")
CONF_MIN = 80.0  # Tesseract word confidence (0-100) every memo token must reach; see ingest's report


def v2_structure(ir):
    """V2: the IR has its required fields and the memo parses under a known grammar."""
    out = []
    f = ir.get("fields", {})
    if ir.get("ir_version") != 1:
        out.append("V2_IR_VERSION")
    if "memo_no" not in f:
        out.append("V2_NO_MEMO")
    elif f["memo_no"].get("grammar") == "memo_unknown_v1":
        out.append("V2_MEMO_FORMAT_UNKNOWN")
    if "issued_on" not in f:
        out.append("V2_NO_DUAL_DATE")
    return out


def v3_grounded(ir, text):
    """V3: every field value is exactly what its span of the text parses to; nums all occur in the text."""
    tokens = tokenize(text)
    if ir["source"].get("tokens") != len(tokens):
        return ["V3_TEXT_MISMATCH"]
    out = []
    for name, fld in ir["fields"].items():
        lo, hi = fld["span"]
        if not 0 <= lo < hi <= len(tokens):
            out.append(f"V3_BAD_SPAN_{name.upper()}")
            continue
        s, value = cut(text, tokens, fld["span"]), fld["value"]
        if name == "memo_no":
            # A slashed memo is only recognised after its label, which sits outside the span: compare the token.
            ok = value in {m.key for m in memo.find_memos(s)} or (
                fld.get("grammar") == "memo_slashed_v1" and value in [t.strip(",;:.।") for t in s.translate(memo.TO_ASCII).split()])
        elif name == "issued_on":
            ok = value in {d.isoformat() for *_, cal, d in dates.find_dates(s) if cal == "bn"}
        elif name == "type":
            ok = any(word in s for word, kind in TYPES if kind == value)
        else:
            ok = False
        if not ok:
            out.append(f"V3_UNGROUNDED_{name.upper()}")
    for rel in ir.get("relations", []):
        lo, hi = rel["target"]["span"]
        if not (0 <= lo < hi <= len(tokens)) or rel["target"]["value"] not in {
                m.key for m in memo.find_memos(cut(text, tokens, rel["target"]["span"]))}:
            out.append("V3_UNGROUNDED_RELATION")
        said = rel.get("target_date")
        if said and not (0 <= said["span"][0] < said["span"][1] <= len(tokens) and said["value"] in {
                d.isoformat() for *_, d in dates.find_dates(cut(text, tokens, said["span"]))}):
            out.append("V3_UNGROUNDED_RELATION_DATE")
    if set(ir["nums"]) - {d.isoformat() for *_, d in dates.find_dates(text)}:
        out.append("V3_UNGROUNDED_NUMS")
    return out


def v6_temporal(ir, text):
    """V6: the two calendars agree on the issue date, and the validity interval is ordered."""
    out = []
    issued = ir["fields"].get("issued_on", {}).get("value")
    found = dates.dual_date(text)
    if issued and (found is None or found[2].isoformat() != issued):
        out.append("V6_CALENDARS_DISAGREE")
    eff = ir.get("effective") or {}
    if eff.get("valid_from") and eff.get("valid_to") and eff["valid_to"] <= eff["valid_from"]:
        out.append("V6_VALIDITY_INVERTED")
    return out


def cross_checks(ir, text, conf=None, listing_memo=None, text_layer_memos=None):
    """Gates on OCR'd identity fields (docs/phase0-survey.md: OCR read 12 of 16 Gazette memos exactly)."""
    f = ir["fields"].get("memo_no")
    if not f:
        return []
    out = []
    tokens = tokenize(text)
    if MIXED_DIGITS.match(cut(text, tokens, f["span"])):
        out.append("MEMO_MIXED_SCRIPT_DIGITS")  # Bangla ৪ read as Latin 8 is the measured failure
    # An exact match with the channel's own listing (HTML, not OCR) is stronger evidence than any confidence
    # score: the floor guards only memos nothing else confirms. Text-layer agreement is not enough: a scan's
    # text layer may be the publisher's own OCR, with the same misreads.
    confirmed = listing_memo is not None and listing_memo == f["value"]
    if conf is None:
        out.append("MEMO_NO_OCR_CONFIDENCE")
    elif min(conf[f["span"][0]:f["span"][1]]) < CONF_MIN and not confirmed:
        out.append("MEMO_LOW_OCR_CONFIDENCE")
    if listing_memo and listing_memo != f["value"]:
        out.append("MEMO_DISAGREES_WITH_LISTING")
    if text_layer_memos and f["value"] not in text_layer_memos:
        out.append("MEMO_DISAGREES_WITH_TEXT_LAYER")
    return out


def accept(ir, text, **evidence):
    """All reasons a notice may not be logged; [] means accept."""
    return v2_structure(ir) + v3_grounded(ir, text) + v6_temporal(ir, text) + cross_checks(ir, text, **evidence)
