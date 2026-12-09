# Phase 0 source and format survey

*Run 5 Dec 2026. Covers the §14 checklist items "find where your top 5 offices publish notices" and "measure the format mix", and gives a first value for the §1.4 format-gap statistic.*

**Reproduce:** `python -I src/collect/survey.py` (polite crawl into the gitignored `data/cache/`), then `python -I src/normalize/probe.py` (prints the tables below).

## Headline

Of 197 notice attachments from five offices:

- **104 (53%) have no usable text layer.** These are 83 image-only PDFs, 19 scans carrying an invisible OCR layer that can't be trusted, and 2 JPEGs. They need OCR.
- **33 (17%) carry Unicode Bangla code points, but not one of them yields correct text.**
  - **19 of the 33 also use SutonnyMJ.** They mix encodings, so their legacy spans still need conversion.
  - **The other 14 are pure Unicode (mostly Nikosh), and their text layer is still broken in two ways:**
    - **Visual order:** in all 14 that contain vowel signs, 27–67% of ি/ে/ৈ come out before their consonant (`বাংলােদশ` for বাংলাদেশ, `তািরখ` for তারিখ).
    - **Conjuncts are lost:** joined letters drop out or become control characters (`জাতী` for জাতীয়…, `মণালয়` for মন্ত্রণালয়, `অভ"#রীণ` for অভ্যন্তরীণ).
  - **The PDFs themselves are at fault, not the extractor.** pypdf gives the same misorder rates as PyMuPDF on all 33 (26 over 20% with PyMuPDF, 27 with pypdf). *This was an unscripted spot check; the per-document rates and the glyph examples were not saved in a script.*
  - **The rendered page reads correctly.** I checked a MoPA notice by rendering page 1.
  - **Some text layers map letters wrongly as well:** a Cumilla notice gives `তাররখ` for তারিখ and `রি.` for খ্রি. This passes every "is it Bangla?" check.
  - **Only the Gazette's Unicode files extract in logical order** (3–6% flagged, which is noise).
- **Memo numbers and dates survive.** Bangla digits and dots come through intact even in the broken layers (`০৫.০০.০০০০.০০০.২০১.২৫.০০০৭.২৫.২৮০`), so a text layer can still back up those critical fields.
- **32 (16%) are typed in legacy ASCII-mapped fonts** (SutonnyMJ/SutonnyOMJ, the Bijoy family) and need conversion.
- **13 (7%) have unreadable text layers:** their fonts were embedded without a ToUnicode map, so the extracted text is raw glyph IDs (ASCII control characters). This is the likely cause of the S14 observation.
- 14 (7%) are English, and 1 link pointed to a page, not a file.

**What this means for the plan:**

- **Use rendered pages as the source of canonical text.** Render every page and OCR it, born-digital PDFs included. Use text layers only as a cross-check for digits and memo numbers. A reordering step alone would not repair the lost conjuncts.
- **OCR is the main path, not a fallback.** The 🎯 "95% readable" target for the normaliser (§4.2) depends almost entirely on Bangla OCR quality. First measurements are in [OCR of rendered pages](#ocr-of-rendered-pages-7-dec-2026) below.
- **Clean renders of born-digital pages should OCR far better than screenshots.** Measure the two separately.
- **OCR output differs between engine versions, so its output is part of the hash input** (V8 replay). Pin the OCR engine and its language data in §4.7 step 1, and cache the OCR output next to the raw bytes.

These are first measurements from one non-random sample of 37–40 files per office. Never round them up (§1.4).

## OCR of rendered pages (7 Dec 2026)

**Reproduce:** `python -I src/normalize/ocr.py fetch-models`, then `python -I src/normalize/ocr_check.py`. The first run OCRs every page of the 194 cached PDFs (27 minutes on 8 threads) into `data/cache/ocr/`; later runs read the cache.

**Setup:** Tesseract 5.4.0 (UB-Mannheim build), `tessdata_best` 4.1.0 `ben` and `eng` models pinned by SHA-256, `-l ben+eng --psm 3`, pages rendered at 300 dpi greyscale by MuPDF 1.28.5, one thread per process. Fingerprint `f00250f103e25c46`.

**Results:**

- **Memo numbers: OCR 12 of 16, text layer 4 of 16.** Ground truth is the memo number in the Gazette index title (HTML), for the 16 cached Gazette PDFs whose title carries one.
- **All 4 OCR misses involve a leading Bangla ৪ and Latin 8:** three substitutions (`88.00…` for `48.00…`, `86.00…` for `46.00…`) and one extra digit (`846.00…` for `46.00…`). *Unscripted spot check: forcing `-l ben` on one other file with the same error gave the same result.*
- **The index date is the Gazette's publication date, not the notice's date.** OCR finds it in all 16, but it comes from the masthead, which every extraordinary Gazette prints, so this says nothing about reading the notice's own date.
- **The notice's own date** (its dual Bangla/English date, both calendars agreeing on one line: `dates.notice_date`) is read in 13 of 16. In 8 of those 13 it is earlier than the publication date. There is no independent ground truth for it yet; the two calendars agreeing is the only check.
- **OCR finds a memo number in far more documents than the text layer does:** 66 of 83 scans (text layer: 0), 18 of 19 scans with an OCR layer (0), 13 of 32 legacy-font files (8), and 11 of 33 Unicode files (11).
- **Mixed Bangla/Latin digit runs are common in OCR text** (1,726 in the 83 scans), and they are not one confusion: Latin `1` is the most frequent (2,028; often a misread `/` or ১), then `0` (746) and `9` (404); `8` is 218. A blanket "Latin digit → Bangla digit" fix would corrupt text, so none is applied.
- **Date red flags on these genuine notices:** BANGLA_AND_ENGLISH_DATES_DISAGREE on 11 of 194 documents, WEEKDAY_DOES_NOT_MATCH_DATE on 1. The check compares every date in the text, including dates of referenced older notices, and OCR garbles some English dates. It stays a weak signal.

**What this means for the plan:**

- **The legacy-font converter is dropped.** OCR reads the SutonnyMJ files like any other page, so a per-span converter adds a second text path without adding coverage. If a later measurement shows legacy files OCR worse than the rest, reconsider.
- **The memo number comes from structured listing metadata when it exists** (the Gazette index, the portal listing), not from OCR. OCR's memo number is a cross-check; a disagreement sends the notice to review, never to the log as-is. At 12 of 16 exact, OCR alone cannot key the log.
- **`issued_on` is the date printed on the notice**, because that is what a paper copy shows and what the verifier asks the reader to compare (§4.7 step 8). It is read from the dual date with both calendars agreeing; no agreeing dual date sends the notice to review. The publication date from the listing goes in the leaf's meta.
- **The matcher must expect ৪/8 confusion** in screenshots. It may use it to find candidates, never to declare a match (§4.5: OCR noise can never produce a green verdict).
- **n = 16 is small.** Grow the ground-truth set before quoting an accuracy rate.

## The OCR confidence floor for memo numbers (7 Dec 2026)

**Reproduce:** `python -I src/engine/calibrate.py` (reads the OCR cache; no OCR is run).

**Question:** how confident must OCR be in a memo number before a notice may be logged (`CONF_MIN` in [invariants.py](../src/engine/invariants.py))? The first full ingest, with the floor at 80, logged 71 notices and held 474 for review; 363 of those were held for low memo confidence.

**Method:** the ground truth is the Gazette index title (HTML). The sample is the 203 cached Gazette PDFs whose title carries a memo number, whose memo and date no other index entry shares (so a reprint pair isn't counted twice), and which pass every other gate apart from the listing check. Leaving the listing check out puts these PDFs in the position of an office that publishes no listing. Dev is the older 142 by issue date (Jan–Apr); test is the newer 61 (May–Nov).

**Results:**

- **On dev, no floor makes a difference.** Between 0 and 90, none lets a wrong memo through, and the 95% upper bound on the wrong-memo rate is 2.6% at a floor of 0 (n = 142). The floor cannot be identified from this data. The pre-stated rule ("the lowest floor with no wrong memo on dev") returns 0, but that only means every floor passed.
- **Test: 1 wrong memo of 61 at a floor of 0.** OCR read `(অংশ-2)` as `(ংশ-2)` at confidence 34. **This test split is not clean.** While calibrating I inspected wrong memos from every row, including two from September and October. That led to the grammar fix in commit `ebc9871` (a space before a part qualifier; a memo running into a letter). So this is not a held-out result.
- **Where wrong memos come from:** in this sample, a cut-off or garbled part qualifier and one misread digit (165 → 163, confidence 37). Confidence was below 40 in the two misreads, but the truncations were read at 83 and 91, so confidence does not catch every kind of error.

**Decision:**

- **`CONF_MIN` stays at 80.** The data can't support any value. A wrong memo in the log is a false red later: a correct screenshot of that notice would differ on a critical word. Holding a notice for review costs only a CAN'T VERIFY.
- **An exact match with the channel's listing memo waives the floor.** That listing is HTML, independent of OCR, and stronger evidence than any confidence score. In the first ingest this applies to about 231 of the 363 low-confidence holds. Agreement with the PDF's text layer does not waive it, because a scan's text layer may be the publisher's own OCR, with the same misreads.
- **Portal offices (no listing memo) keep the floor at 80** (decided 2026-12-09, at the owner's request to pick one).
  In the current log only 5 of their notices are held for low memo confidence alone (MoHPW 3, MoPA 2, NBR 0);
  18 more MoHPW, 4 MoPA and 13 NBR holds also fail another gate, so no floor would log them. Lowering the floor
  could add at most those 5 notices, while one wrong memo in the log makes every correct screenshot of that
  notice a false red. Both measured misreads were below 40, but two truncations were read at 83 and 91, so
  confidence alone does not make a lower floor safe. Revisit if a portal office's held share grows.

## Effective-date phrases (8 Dec 2026)

Plan §4.3 lists effective-date phrases as P0. `python -I src/compiler/effective_survey.py` counts each "কার্যকর"
in the 308 current notices of the dev log (310 logged versions, 2 of them corrections):
- 68 are near "অবিলম্বে" (in force immediately). That is the default already: valid from the issue date, open-ended.
- 57 are about something else ("a promotion takes effect on joining").
- 238 notices never use the word.
- Only 6 put a date just before it, and they disagree in meaning:
  - 2 start the whole notice later (a price structure from 1 Feb 2026; an order from 1 Jan 2028);
  - 1 starts one clause later (the postings in items 2 and 3);
  - 1 is backdated ("deemed in force since 1 July 2026");
  - 1 names the issue date itself;
  - 1 is a false hit ("more effective health care").

Decision: not parsed yet. A rule that moved the start of a whole notice would show a partly-in-force notice as
not yet in force, a wrong status, to gain about two notices. Revisit with a scope-aware wording ("এ/এই আদেশ …
তারিখ হতে কার্যকর") when the corpus grows.

### Subject and signatory, rules only (8 Dec 2026)

Of the same 308 notices, 18 carry a "বিষয়:" subject line (15 of 37 from office channels, 3 of 271 from the
Gazette, which does not use one), so rules give a subject for 6%; plan §4.3 already expects an LLM span-pointer
here. The signing formula "আদেশক্রমে" appears in 131 (43%), but where the name and designation end is not
marked: lines run into the Gazette printer's credit ("… উপপরিচালক … কর্তৃক মুদ্রিত") or a phone number. Neither
is extracted yet; both are shown in the notice text.

## Format mix by office

| Office | n | unicode | legacy | english | scanned | ocr-layer | unreadable | image | not-a-file |
|---|---|---|---|---|---|---|---|---|---|
| bisecb (Cumilla board, exams) | 40 | 15 | 7 | 5 | 12 | 0 | 0 | 0 | 1 |
| gazette (BG Press, extraordinary) | 40 | 4 | 21 | 4 | 0 | 0 | 11 | 0 | 0 |
| mohpw (Housing and Public Works) | 40 | 3 | 0 | 0 | 37 | 0 | 0 | 0 | 0 |
| mopa (Public Administration) | 37 | 7 | 4 | 2 | 20 | 2 | 2 | 0 | 0 |
| nbr (National Board of Revenue) | 40 | 4 | 0 | 3 | 14 | 17 | 0 | 2 | 0 |
| **all** | **197** | **33** | **32** | **14** | **83** | **19** | **13** | **2** | **1** |

**Bucket definitions** ([probe.py](../src/normalize/probe.py)):

- *scanned*: fewer than 30 text characters per page.
- *ocr-layer*: most of the text is drawn invisibly, which is a scanner's OCR over a page image.
- *unreadable*: the text layer is mostly neither Bangla nor Latin characters.
- *unicode*: at least as many Bangla characters as Latin ones.
- *legacy*: mostly Latin letters, but more than 5% are Latin-1 or cp1252 symbols such as ‡, ¨ and Ö.
- *english*: the rest.

These are heuristics. I spot-checked the samples from the legacy, english and unreadable buckets by eye; the rest are not hand-labelled.

**Per office:**

- **MoHPW:** 37 of 40 files are pure scans.
- **NBR:** most files are scans; 17 of them have an English OCR layer run over Bangla text, which yields gibberish such as `q(rfitr{ s <trr[FFrI`.
- **Gazette:** mostly SutonnyMJ, or fonts without a ToUnicode map.
- **Cumilla board:** the most Unicode of the five, but its exam routines are in SutonnyMJ.

## Fonts seen

Counts are documents using each font, with the subset prefix removed:

- **unicode:** Nikosh 28, SutonnyMJ 15, Times New Roman 11–15, Calibri 9, SutonnyOMJ 8, NikoshBAN 7, SolaimanLipi 6, Nirmala UI 6
- **legacy:** SutonnyMJ 24 (+ Bold 23, -Bold 8, -Regular 8), Symbol 21, Nikosh 17, Vrinda 7, ShonarBangla 5
- **unreadable:** NikoshBAN 13, SutonnyMJ 13, TimesNewRoman 13, Nikosh 12, Symbol 10
- **ocr-layer:** Helvetica 19 (the scanner's invisible text font)

**Many documents mix encodings.** Some have a SutonnyMJ letterhead over a Nikosh body; others have a Unicode memo number inside legacy text, for example `স্মারক নং: উমা/পরী/২০২৬/২১৭০` set in a SutonnyMJ page. A converter would therefore have to work **per font span, not per document**. *Superseded 7 Dec 2026: OCR of rendered pages reads these files, and the converter is dropped (see [OCR of rendered pages](#ocr-of-rendered-pages-7-dec-2026)).*

## Where each office publishes

| Office | Framework | Listing used | Files | Notes |
|---|---|---|---|---|
| MoPA | New National Portal | `https://mopa.gov.bd/pages/notification-circulars?page=N` | PDFs on `objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/.../office-mopa/<year>/<month>/` | The listing table has a memo-number column (স্মারক নম্বর). Month folders count from 0 (`2026/0` = January). Other lists: `/pages/go-ultimates/<id>` (GOs), `/views/mopa-go`, `/pages/notices` |
| MoHPW | New National Portal | `https://mohpw.gov.bd/pages/office-orders?page=N` | Same object store | Also `/pages/notices`, `/pages/jobs` (recruitment), `/pages/press-releases` |
| Cumilla board | Custom | `https://web.comillaboard.gov.bd/bisecb/eventsexam` → `/bisecb/notice_details/<bangla-slug>` | `/asset/uploads/notice/<unix-time>_<name>.pdf` | One detail page per file. Publishes HSC routines (the Rina scenario) |
| NBR | Custom | `https://nbr.gov.bd/information-library/publicnotice/eng` | `/uploads/<section>/<name>.pdf` | File names such as `CamScanner_…` and `IMG_…` already mark scans |
| Gazette | BG Press | `https://www.dpp.gov.bd/bgpress/index.php/document/extraordinary_gazettes_monthly/YYYY-MM-01` | `/upload_file/gazettes/<id>_<n>.pdf` | Link text carries the memo or SRO number, e.g. `নম্বর: ০৪.০০.০০০০.০০০.৫২১.০৪.০০০১.২৫.৬৮` |

**robots.txt:** none of the crawled hosts publishes rules that restrict this crawl.

- The New Portal answers `/robots.txt` with its HTML catch-all page (status 404).
- dpp.gov.bd returns 404.
- nbr.gov.bd publishes only comments about content signals, with no directives.

**Blocked or unreachable:**

- **Dhaka Education Board** (`dhakaeducationboard.gov.bd/site/`, the old Portal) serves a "verifying you are not a robot" JavaScript challenge. It is not bypassed and was replaced by the Cumilla board. Collecting from it needs the board's cooperation or manual capture.
- **The inter-board site** `educationboard.gov.bd` timed out.
- **The Rajshahi board** is on the New Portal (`/pages/notices`), so the MoPA adapter would cover it.

**Adapter count:** the MoPA and MoHPW pages share one New Portal layout (`/pages/<list>?page=N`, a table, object-store links), so one adapter covers both and every other office on the New Portal. Cumilla, NBR and the Gazette each need their own adapter.

## Memo numbers and dates (2026 Gazette index)

**Data:** `python -I src/collect/gazette_index.py 2026-01 2026-11` indexes 3,741 extraordinary-Gazette entries (date, title, ministry, PDF) into [data/fixtures/gazette_index.jsonl](../data/fixtures/gazette_index.jsonl). 1,397 of the titles start with a dotted memo number. They are parsed by [memo.py](../src/compiler/memo.py), and dates by [dates.py](../src/compiler/dates.py).

**Reproduce:** `python -I src/compiler/memo.py` prints every figure in this section.

**Two schemes cover 95% of these memos:**

| Scheme | Segment widths | Example | Count |
|---|---|---|---|
| legacy | 2.2.4.3.2.3.2 + serial (dash or 8th segment) | `১৭.০০.০০০০.০৯০.৪৪.০১৬.২৫-৫৮` | 860 |
| e-Nothi | 2.2.4.3.3.2.4.2 + serial | `০৪.০০.০০০০.০০০.৪২১.৫৬.০০১১.২৬.৫৯` | 467 |
| other | extra or missing segments; a part qualifier such as `০০২০(অংশ-২)` is allowed in either scheme | | 70 |

**Findings that change the plan:**

1. **A memo number does not identify a notice.**
   - 71 memo keys are shared by 147 entries, about 10.5% of entries that have a memo.
   - 42 of those groups were published on the same day. For example, the Election Commission used one memo number for several constituency gazettes.
   - 22 are reprints with an identical title, such as `[একই তারিখ ও স্মারকে প্রতিস্থাপিত]`.
   - So `notice_id = bd/<issuer>/<memo-no>` (§4.3, §4.6) needs the issue date and a content hash. A memo lookup should return a set of candidates, and V1 should settle the match by content.
2. **The year part of a memo is when the *file* was opened, not when the notice was issued.**
   - In legacy memos it is the issue year in only 50 of 860 cases. In 666 it is one year earlier, and 144 differ otherwise.
   - In e-Nothi memos it matches the issue year in 344 of 467 cases. 76 are one year earlier, and 47 differ otherwise.
   - So §2.2's red flag "year segment doesn't match the issue date" would fire on most genuine notices. The implemented flag fires only when the file year is *later* than the issue date: 1 of 1,397 genuine entries, a legacy memo that seems to lack its year part.
3. **An unrecognised format is a weak signal.** 70 of 1,397 genuine memos (5.0%) don't match either scheme. Show this flag as context, never as a warning on its own.

**Dates:** the Bangla calendar follows both government revisions (1987, and 2019 from 1426 BS). It is checked against:

- the national days the 2019 revision pins: 21 Feb = 8 Falgun, 26 Mar = 12 Chaitra, 16 Dec = 1 Poush;
- the 1987 values: 9 Falgun, 2 Poush;
- the two dual dates printed on real notices: 16 Ashwin 1433 = 1 Oct 2026, and 10 Kartik 1433 = 26 Oct 2026;
- a round trip over every day from 2000 to 2031.

**What is still open:**

- **The dual-date red flag on real notice text:** measured on OCR text, it fires on 11 of 194 genuine documents (see [OCR of rendered pages](#ocr-of-rendered-pages-7-dec-2026)). Restricting it to the header dates should cut that; not done yet.
- **The meanings of the individual segments are still unconfirmed** (§14).

## Caveats

- **The samples are not random.** They are the first 37–40 files of one listing per office, so they lean towards the newest files and one section. The MoPA circulars list also includes Gazette reprints, and these drive its legacy count.
- **MoPA came up 3 files short** (37): its pages 1–4 held only 37 PDF links.
- **The visual-order check is a lower bound.** It only catches pre-base signs that don't follow a consonant. Misordering after a consonant (`বকে` read as `ব ে ক`) is invisible to it.
- **Some "english" files may be scans.** A few Cumilla files are CamScanner output with visible text. If that text sits under a full-page image, they belong with the scans, which moves at most a few counts.
- **Image notices on the New Portal aren't counted:** the crawler takes images only from `/uploads/` paths.
- **The crawler's User-Agent has no contact address yet**, unlike what §5.3 asks for. Add the team's project address before crawling regularly.

## §14 status (for the user to tick)

| Check | Result |
|---|---|
| Find where the top 5 offices publish; capture 40 from each | **Done for the provisional five** (197 files). The five are provisional until the impersonation ranking is done |
| Measure the format mix | **Done** (table above) |
| Test a legacy-font converter on 30 PDFs | **Dropped:** OCR reads the 32 legacy PDFs; see the OCR section |
| OCR character error rate on 50 screenshots | **Partly:** Tesseract is installed and field accuracy on 16 clean renders is measured; a character error rate on screenshots still needs hand-typed ground truth |
| Check National Portal framework versions | **Partly:** the New Portal (MoPA, MoHPW, Rajshahi) and the old Portal (Dhaka board, behind a challenge) were both seen |
