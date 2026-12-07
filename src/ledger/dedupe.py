"""Is a newly captured notice a reprint of one already logged? (plan §4.6; reprints are an extra source)

The caller compares only notices with the same issuer, memo key and issued_on, on their match-form text
(canon.match). Measured on the 47 cached Gazette pairs that share memo and publication date (gazette_index.py
shared), furniture removed: reprints of one notice 0.959-1.000, differing only in OCR noise; different notices
0.17-0.50; one same-title pair of different length 0.80. A corrected notice printed "[একই তারিখ ও স্মারকে
প্রতিস্থাপিত]" scores 0.96-0.97, inside the reprint range, so the marker decides it, not the score.
The closest different notices measured are 81 Election Commission corrections with near-identical boilerplate
(different memo serials, so ingest never compares them): highest of 3240 pairs 0.879, below SAME.
shortcut: two different notices that differ in only a name or a number score like reprints and would be
merged; none measured did. Comparing the numbers both texts carry would catch it, once OCR digit misreads
(৪ read as 8) are fixed.
"""
import difflib
import re

SAME, REVIEW = 0.93, 0.75  # between the closest different notices (0.879) and the lowest reprint (0.959)
# Gazette page furniture, which differs between reprints: the page-number and price footer "(11691) মূল্য :
# টাকা 8-00", the running header "11692 বাংলাদেশ গেজেট , অতিরিক্ত, ফেব্রুয়ারি 3, 2026", the masthead
# "রেজিস্টার্ড নং ডি এ-1". Removed as spans, not lines: OCR can join a footer onto a line of body text.
_FURNITURE = re.compile(r"\(\s*\d+\s*\)\s*মূল্য\s*:\s*টাকা\s*\S+"
                        r"|\d*\s*বাংলাদেশ\s*গেজেট\s*,\s*অতিরিক্ত\s*,\s*\S+\s+\S+\s*,?\s*\d{4}(?:\s+\d+)?"
                        r"|রেজিস্টার্ড\s*নং\s*ডি\s*এ\s*-\s*\S+")
_REPLACES = re.compile(r"একই\s*তারিখ\s*ও\s*স্মারক")  # ...স্মারকে প্রতিস্থাপিত / স্মারকের স্থলাভিষিক্ত


def _body(text):
    return _FURNITURE.sub("", text)


def similarity(a, b):
    # shortcut: quadratic in length (measured 0.1 s at 3k chars, 7.6 s at 30k, 23.7 s at 20k x 18k); fine
    # while only same issuer + memo + date pairs are compared (47 in the corpus). quick_ratio cannot prune:
    # it scored 0.865 on a pair whose ratio is 0.17. Add a linear prefilter if long lists get compared often.
    return difflib.SequenceMatcher(None, _body(a), _body(b), autojunk=False).ratio()


def same_notice(logged, new):
    """logged, new: match-form texts. Returns "same" (record new as a source of logged), "replaces" (new is
    a corrected version of logged: log it under the same notice_id with prev_version), "review" or "different"."""
    marked_new, marked_old = bool(_REPLACES.search(new)), bool(_REPLACES.search(logged))
    s = similarity(logged, new)
    if marked_new != marked_old:
        # shortcut: the replaced notice captured after its replacement goes to review; ordering by Gazette
        # page number would settle it, once that is parsed.
        return "replaces" if marked_new and s >= REVIEW else "review"
    return "same" if s >= SAME else "review" if s >= REVIEW else "different"
