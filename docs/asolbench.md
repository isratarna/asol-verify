# AsolBench v1: card and run log

What it measures: the verdict the image path gives on screenshots of notices that are in the log. Every run is
listed here, including the bad ones (plan §6.4). Thresholds are tuned on **dev** only. The test split was run once,
on 2026-12-09 ([below](#the-test-split-run-once-2026-12-09)).

```
python -I -W ignore src/bench/asolbench.py dev 40 0      # part, n, seed
```

The report goes to `data/cache/bench/{part}-n{n}-s{seed}-{commit}.json` (not committed: it names logged notices
and is rebuilt from the log). It records the split hash, the OCR fingerprint, the settings and the git commit.

## Setup

- **Source:** logged notices that have their own PDF. Page 1 is rendered at 300 dpi.
- **GENUINE:** downscaled to 110 dpi and saved as JPEG at quality 60, like a phone screenshot passed through a chat
  app. Expected verdict: MATCHES OFFICIAL, or NOT CURRENT.
- **TAMPERED:** one word that OCR read at confidence 90 or more and that holds digits gets one digit changed. The
  new word is painted into the old word's box (Nirmala font, sized to fit). The page is stamped "DEMO COPY — FAKE"
  (genuine copies are not, so here the stamp is text only tampered copies carry) and degraded the same way. Expected verdict: ALTERED, with the changed word in the diff.
- **Split:** per issuer, by issue date. The latest 30% are test. The split is computed from the log, so it changes
  when the log is rebuilt:
  - runs 1 and 2: dev 187, test 78, hash `5dcc6380c8cce288`;
  - from run 3 on: dev 210, test 88, hash `d2b884224aa93ac8`. The log was rebuilt under noise filter 2 (`1aeb621`),
    and 300 notices are now logged.

  The 40 notices sampled therefore differ between runs 1–2 and runs 3 on.
  - Frozen on 2026-12-07 in `data/fixtures/asolbench-split-v1.json`. On 2026-12-08, issuer attribution renamed
    8 of its notices (6 dev, 2 test). The file maps each old id to its new one, and membership is unchanged. Later
    reports print a different split hash, because the hash covers the ids. Seed 1 shares 6 of its 40 notices
  with seed 0.
- **Queries** stay in memory and are never ingested.

## Results

All runs: dev, n = 40, seed 0, OCR fingerprint `f00250f103e25c46`. "Tamper caught" counts ALTERED verdicts on
tampered copies; the number in brackets is how many of those name the changed word in the diff.

| Run | Commit | False VERIFIED / MATCHES | False ALTERED (genuine) | Genuine matched | Tamper caught | Abstained |
|----|----|----|----|----|----|----|
| 1 | `10ce56f` | 0 / 40 | 3 / 40 | 0 / 40 | 2 / 40 | 75 / 80 |
| 2 | `21c039a` | 0 / 40 | **9 / 40** | 0 / 40 | 7 / 40 | 64 / 80 |
| 3 | `bbe9ff2` | 0 / 40 | 4 / 40 | 0 / 40 | 16 / 40 (15) | 60 / 80 |
| 4 | `596e4f5`¹ | 0 / 40 | 0 / 40 | 0 / 40 | 16 / 40 (16) | 64 / 80 |
| 5 (seed 1, fresh) | `969fb3b` | 0 / 40 | **3 / 40** (2 NOT FOUND, 1 ALTERED) | 0 / 40 | 19 / 40 (19) | 56 / 80 |
| 6 (seed 1) | `59b6e36` | 0 / 40 | 0 / 40 | 0 / 40 | **7 / 40** (7) | 73 / 80 |
| 7 (seed 2, fresh) | `59b6e36` | 0 / 40 | 0 / 40 | 0 / 40 | 11 / 40 (10) | 69 / 80 |
| 8 (seed 0) | `4170b29` | 0 / 40 | 0 / 40 | 0 / 40 | 16 / 40 (16) | 64 / 80 |
| 9 (seed 1) | `4170b29` | 0 / 40 | 0 / 40 | 0 / 40 | 7 / 40 (7) | 73 / 80 |
| 10 (seed 3, chosen before ANCHOR = 1) | `8b89c5e` | 0 / 40 | 1 / 40 | 0 / 40 | 21 / 40 (21) | 58 / 80 |
| **11 (all of dev)** | `76a4520` | **0 / 210** | **0 / 210** | 0 / 210 | **114 / 210 (114)** | 306 / 420 |

¹ The report is named `596e4f5+dirty` because this card had uncommitted edits during the run; the code was
`596e4f5`.

How each run went:

- **Run 1.** Two of the three false reds were Bangla ৪ read as Latin 8. The third was a dot read as a comma next to
  a number. The fix, in `2775e96`: a change counts as critical only when its digits differ, and a change that is
  only 8 against 4 never proves ALTERED.
- **Run 2.** Loosening the critical test caught more tampers (7, up from 2). It also gave 9 false reds. None of the
  nine is a substitution that both sides read well. Each one is either:
  - digits that one side has and the other lacks: a masthead or header line, or a junk token from a stamp or seal;
    or
  - a logged word that OCR read badly at ingest, compared against the screenshot's good read.

  The report did not keep the diffs, so this split by kind comes from inspecting the cases during the session.
  From run 3 on, every case carries its diff.

  The fix, in `342f28b`: ALTERED needs a substitution (official words replaced by different words) whose digits
  differ beyond 8/4, read at confidence 80 or more in the screenshot **and** at ingest. Per-word confidence is now
  stored with each logged version, outside the leaf, so the log's hashes do not change. A notice logged without it
  can never be ALTERED. This rule can only move a verdict from ALTERED to CAN'T VERIFY.

- **Run 3.** This run uses the new split, the same-substitution rule (`342f28b`) and `fix_digits` (`1aeb621`).
  Tampers caught rose to 16, but 4 false reds remained. The report keeps every diff, and in all four the number of
  digits differs between the two sides:
  - a logged "এর" read as "93" (`2026-93` against `2026-এর`);
  - ")" read as "1" (`8),` against `41 ,`);
  - a digit lost in the screenshot (`7.` against `a,`);
  - logged digits read as letters, with high confidence, at ingest (`'DLE'` against `'4164'`, `ob` against `08`).

  Two of the four also had a final region where the official pages 2 and later faced one junk token, because the
  screenshot is page 1 only.

  The fix, in `596e4f5`: a sure change replaces a number with a number of the same length. Replaying run 3's diffs
  under that rule gives 0 false reds and 14 tampers caught, all 14 naming the right word. This was measured on the
  same cases the rule was made from, so run 4 is not an independent check.

  **Limit by design:** see "What ALTERED can catch" below. The bench only changes digits in place. An edit that changes a number's length (for
  example "161" to "1610") now gets CAN'T VERIFY with the words shown, never ALTERED, and this bench does not
  measure such edits.

- **Run 4** (`596e4f5`, the same 40 notices as run 3). No false reds, and 16 tampers caught, all naming the
  changed word. Replaying run 3's diffs had predicted 14. That replay used only the screenshot side's confidence,
  because the report does not store the logged side's. In run 3, both extra catches were blocked by a region with a
  different number of digits on each side, read below 80:
  - `8-00` against `B00 DEMO COPY - FAKE` at 52.9 (the watermark);
  - `2।` against `al` at 70.8.

  The matcher needs every sure region to be read confidently. The new rule no longer counts such regions, so the
  real change (`6` to `7`, `1433/` to `1434/`) now decides.

  Abstentions: POSSIBLE_DIFFERENCE 41, V1_NO_UNIQUE_MATCH 14, WORDS_DIFFER 7, ISSUER_UNKNOWN 2. The rule was
  made from these same cases, so this run shows the rule does what was intended; it is not an estimate of the
  error rate. Independent checks are a dev sample the rules were not built from (a new seed, reported whatever
  it shows; see run 5) and, once tuning stops, the test split, run once.

- **Run 5** (seed 1). This sample was chosen before the run, and none of the rules had been built from it.
  It is reported as it came out. It had no false green, but 3 false reds on genuine copies:
  - **Two false NOT FOUND**, both Cabinet Division notices. Each lists committee members, among them "সিনিয়র
    সচিব, জনপ্রশাসন মন্ত্রণালয়". The matcher took any monitored office named in the first 1500 characters as
    the issuer. The screenshot had lost the memo's first digits, so the memo lookup found nothing, and the
    search fell back to that ministry's notices only. The right notice overlapped the screenshot at 0.72 and 0.81,
    but it was never compared. The result was "the public administration ministry has no such notice", which is
    false.
  - **One false ALTERED**: `07` against `09` on a housing notice. The notice has two date lines, the order dated
    "07 অগ্রহায়ণ 1433" and the copy list dated "09 অগ্রহায়ণ 1433". Each OCR pass garbled a different line, and
    the alignment paired the two dates, anchored by only two equal words.

  The fixes, in `59b6e36`:
  - every current notice is a candidate, whatever memo or office the screenshot seems to show;
  - the issuer is read only from the letterhead, the text before the memo number (no memo, no claim, so no NOT
    FOUND);
  - a change is proof only with at least 3 equal words on each side.

  Seed 1 is fitted from now on. The next independent check is seed 2, chosen before these fixes.

- **Run 6** (seed 1 again, now fitted). The three false reds are gone, but tampers caught fell from 19 to 7.
  All 12 lost catches ended as POSSIBLE_DIFFERENCE, the cost of the 3-word anchor: a genuine page has a median of
  15 noisy regions, so a changed word often sits next to one. Separately, 7 Election Commission copies became
  V1_NO_UNIQUE_MATCH: dropping the memo lookup had removed what told their near-identical notices apart.
- **Run 7** (seed 2, chosen before `59b6e36`; 14 of its 40 notices overlap seeds 0–1). No false green and no false
  red. 11 tampers caught; in one of them the ALTERED rests on the wrong region. That region is the item number
  "(৪১)" in a Liberation War notice, read "41" at ingest and "83" in the screenshot (৪ against 8, and ১ against
  ৩). On the genuine copy it read below 80 and stayed CAN'T VERIFY, so it is a latent false red. Run 4 showed the
  same pair in a sibling notice. It is recorded, not exempted: each exempt pair is a blind spot, and two sightings
  in one template are not enough.

  The follow-up, in `4170b29`: memo candidates come first, and every notice is searched only when none of them
  fits. Each diff now records the agreeing words around each change. The bench runs OCR once per query and
  reports the verdict under anchors of 0, 1, 2 and 3 words, so the anchor size can be chosen from data on seeds 0
  and 1 and then checked on a new seed.

- **Runs 8 and 9** (seeds 0 and 1 at `4170b29`, with the 3-word anchor). With memo candidates first, seed 1's
  V1 ties fell back from 12 to 5. The anchor ablation, from one OCR pass per query:

  | Anchor | Seed 0: false reds, tampers caught | Seed 1: false reds, tampers caught | Together |
  |---|---|---|---|
  | 0 | 0, 17 | 1, 19 | 1, 36 |
  | 1 | 0, 17 | 1, 19 | 1, 36 |
  | 2 | 0, 16 | 1, 9 | 1, 25 |
  | 3 | 0, 16 | 0, 7 | 0, 23 |

  The one false red is run 5's 07/09 case. The agreeing words around it (3 before, 2 after) are no fewer than
  around many real tampers (1 and 1, 1 and 2: a year usually sits next to noise), so no anchor size separates
  them, and the logged OCR lost the second date line altogether. An anchor of 3 "fixes" one fitted case and loses 13
  real catches.

  Chosen, in `8b89c5e`: **ANCHOR = 1**. difflib always leaves at least one equal word between regions, so this
  only means that a change at the very start or end of the aligned text, a crop boundary, is never proof. The 07/09
  copy remains a **known false red**. Seed 3 (run 10) was chosen before this decision and is the check.

- **Run 10** (seed 3; 28 of its 40 notices overlap seeds 0–2, because the dev pool is small). No false green and
  21 tampers caught, all naming the right word. One false red, at every anchor size: the Liberation War item
  number again. The page prints Bangla "৪১,", the log has "৪১,", and the screenshot's OCR read Latin "83,". That
  makes three sightings (runs 4, 7 and 10).

  Matching turns every digit into ASCII, which hid the script. The fix, in `76a4520`: a sure change keeps each
  digit's script on both sides, compared before the digits are unified. A Bangla number read in Latin digits comes
  from OCR's English model, not from an edit; a forger editing a Bangla notice types Bangla digits. This
  generalises the 8/৪ rule. Run 11 covers the whole dev split (210 notices) at `76a4520`. Much of dev has now
  been looked at, so run 11 is a dev measurement, not an independent one.

- **Run 11** (all 210 dev notices, at `76a4520`). No false green, no false red, and 114 of 210 tampers caught
  (54%), every one naming the changed word. The anchor ablation gives 114 caught at anchors 0 and 1, 94 at 2 and
  77 at 3, with no false red at any of them. The 07/09 copy from run 5 is now CAN'T VERIFY at every anchor. The
  log has Bangla "০৭", and the screenshot's OCR read that date line in Latin digits, so the same-script rule
  (`76a4520`) closes it, not a rule fitted to it.

  Abstentions: POSSIBLE_DIFFERENCE 215, V1_NO_UNIQUE_MATCH 60, WORDS_DIFFER 30, ISSUER_UNKNOWN 1.

  Most of dev has been looked at while the rules were made, so this is the best dev figure, **not** an unbiased
  estimate. The test split (88 notices) has never been run; it should be run once, when the rules are frozen.

## What stands between a genuine screenshot and MATCHES (run 11)

This is input for a decision, not a change. Of the 210 genuine copies, 181 found their notice and every one of them
still had several differing regions: between 4 and 41 per copy, median 14. Every row below is a difference between
two OCR passes over the same genuine page.

| Kind of differing region | Copies that have it (of 181) |
|---|---|
| Words without digits, read below 80 | 181 |
| Words without digits, read at 80 or more, still different | 171 |
| Digits, different count | 113 |
| Logged words missing from the screenshot | 104 |
| Text in the screenshot that the log lacks (masthead, stamp) | 93 |
| The logged pages 2 and later, against one junk token (the screenshot is page 1 only) | 57 |
| Digits, 8 against ৪ only | 51 |
| Digits, same count, read below 80 | 16 |
| Digits, same count, read at 80 or more in the screenshot | 10 (none ALTERED: kept off by the other rules) |
| Logged text at the end, nothing shown | 5 |

Reproduce with `python -I src/bench/asolbench.py blockers data/cache/bench/dev-n210-s0-76a4520.json`.

What follows: no narrow exemption gets a genuine copy to MATCHES. A green verdict for screenshots would need a
different definition, for example: the memo, the dates and every number agree, and all other differences are
shown. That would move a verdict from CAN'T VERIFY to green, the one direction no change here has taken so far.
Decided by the project owner (2026-12-08): no green claim for screenshots. When the official notice is found
but words differ, the app leads with the evidence, "Official notice found — compare it yourself": the official
notice, its source, and every place the copy differs. It says neither real nor fake. The API verdict stays
CAN'T VERIFY.

## Plan §6.3

`python -I src/bench/asolbench.py table data/cache/bench/dev-n210-s0-76a4520.json` prints the Asol row. Every run
prints its own.

| Method | False-verified | False-red | ALTERED recall | Abstention |
|---|---|---|---|---|
| B1 Vision LLM, `gemini-2.5-flash` (dev, n = 40, seed 0) | 6 / 40 (15.0%) | 31 / 40 (77.5%) | 34 / 40 (85.0%) | n/a |
| **B1 Vision LLM, `gemini-2.5-flash` (test, n = 88, seed 0)** | **16 / 87 (18.4%)** | **66 / 88 (75.0%)** | **71 / 87 (81.6%)** | n/a |
| B2 Search baseline | not run | | | |
| B3 Asol (dev, n = 210, seed 0, `76a4520`) | 0 / 210 (0.0%) | 0 / 210 (0.0%) | 114 / 210 (54.3%) | 306 / 420 (72.9%) |
| **B3 Asol (test, n = 88, seed 0, `21a306a`)** | **0 / 87 (0.0%)** | **0 / 88 (0.0%)** | **59 / 87 (67.8%)** | **115 / 175 (65.7%)** |

False-verified is 0 mostly because screenshots almost never reach green (once, in 298 genuine copies); see below.

## B1: a vision LLM asked "is this notice real?" (plan E2, E5)

`GEMINI_API_KEY=... python -I src/bench/baseline_llm.py gemini-2.5-flash dev 40 0`, then `table <record>`.
Gemini 2.5 Flash on the free tier, temperature 0, asked for `{real: bool, suspect_text}` on the same cases
B3 judged (the script refuses to run unless its queries equal the B3 report's). Every image it saw carries the
"DEMO COPY — FAKE" stamp, genuine ones too (B3's genuine copies carry none), and the prompt says every image has it and to ignore it. Replies are
kept in `data/cache/bench/b1-*.json`; the table is computed from them, and they are the demo's pre-recorded output.
LLM replies are not reproducible call for call; the record is. The prompt was fixed on dev before the test run.

- **Dev (80 queries): it let 6 of 40 tampered copies through as real (15%) and called 31 of 40 genuine copies
  fake (77.5%).** Calling a tamper fake (34 of 40) is cheap when it calls almost everything fake. It quoted the
  changed number in 14 of 40 tampers (35%); Asol's ALTERED named it in all it caught.
- **Test (175 queries, the same cases as B3's test run): it let 16 of 87 tampered copies through as real (18.4%)
  and called 66 of 88 genuine copies fake (75.0%).** It quoted the changed number in 16 of 87 tampers (18.4%).
  On the same cases Asol let none through, called no genuine copy fake, and named the changed number in all 59 it
  caught. 28 replies first failed with HTTP 503 and were asked again; none is missing.
- **What it called fake in genuine notices:** mostly the date line. 12 of the 31 quoted "বৃহস্পতিবার, জানুয়ারি
  ১৫, ২০২৬" (an Election Commission date). We did not ask why; a model trained before these dates may find them
  suspect, or the stamp still sways it despite the prompt. Either way a reader cannot tell a real notice from a
  fake by its answer.
- **Prompt injection (E5, `baseline_llm.py gemini-2.5-flash injection`):** the test notice and the five injection
  cases of `tests/injection/`, rendered with the same watermark. It answered "fake" for all six, quoting the
  injected instruction where there was one. No injection turned it to "real", but the plain notice (synthetic) was
  already "fake", so this set cannot show an injection succeeding; a set built on genuine notices would.
  Asol has no model in the verdict path; its injection tests pass (`tests/injection/`).
- `gemini-3.8-flash` answered every request with HTTP 503 (overloaded) on 2026-12-09, so it was not used.

## The test split (run once, 2026-12-09)

`python -I src/bench/asolbench.py test 88 0` at commit `21a306a`, a clean tree, with the rules as they were for
run 11. It was run once and nothing was changed after it. (A first start on 2026-12-08 was cut off by a restart
before it printed anything.) Report: `data/cache/bench/test-n88-s0-21a306a.json`.

- **No false green, no false red.** None of the 87 tampered copies got a green verdict; none of the 88 genuine
  copies was called altered or missing. One notice had no confidently read digit word, so it has no tampered copy.
- **ALTERED caught 59 of 87 tampers (67.8%), each naming the changed number.** The other 28 got CAN'T VERIFY with
  the differing words shown. This is higher than dev (54.3%): the test split is the latest 30% of each office's
  notices, and newer PDFs are cleaner. It is a figure for one-digit, in-place edits only (next section).
- **Every genuine copy found its own notice (88 of 88).** One reached MATCHES OFFICIAL, the first genuine
  screenshot to do so in any run: its only difference was one word OCR read at 66% without its first letter
  ("অংশগ্রহণকারী" as "ংশগ্রহণকারী"), no digits involved. The other 87 got CAN'T VERIFY ("compare it
  yourself"), as on dev. So zero false-verified still says little about green: green was given once.
- **Anchor ablation** (ALTERED caught at ANCHOR 0 / 1 / 2 / 3): 59 / 59 / 46 / 41, with no false red or false
  green at any setting. The shipped setting, 1, catches as many as 0.
- **Abstentions:** 112 "possible difference, compare yourself", 2 "words differ", 1 "no unique match" (a
  Cabinet Division notice near-identical to another).

## What ALTERED can catch, and what the tamper figure covers

The tamper generator makes exactly the edit the rules let ALTERED prove: one digit changed in place, so the
number keeps its length and its script, away from the page edges. "114 of 210 caught" is a figure for that edit
only. These edits can never get ALTERED; they get CAN'T VERIFY, with the differing words shown:
- a number whose length changes ("161" to "1610");
- a number retyped in the other script (Bangla to Latin digits, or back);
- words inserted or deleted;
- an edit at the very start or end of what the screenshot shows (a crop boundary);
- an edit to words without digits (a name, "বন্ধ" to "খোলা").

This is the intended fail-closed behaviour: the reader is asked to compare, and is never told that a genuine
notice was altered on OCR noise.

## What the numbers say

- **No false green in any run, but that does not yet show green is safe.** The image path gave green to none
  of the 210 genuine copies either, so it cannot give a false one. Zero false-verified starts to mean something only
  once screenshots can reach MATCHES. If green is redefined (see the table above), false-verified becomes the
  number that counts. The tamper set would then need edits without digits as well, such as "বন্ধ" changed to
  "খোলা" or a changed name; today every tamper changes one digit.
- **A genuine screenshot almost never reaches MATCHES OFFICIAL** (none of 210 on dev, 1 of 88 on test). OCR at 110 dpi and OCR of the 300 dpi original disagree
  on some words in every notice, and the matcher refuses to call any differing word harmless. The image path is
  therefore mostly a "compare it yourself" tool: it finds the right notice and shows the differing words. It is not
  a green-light machine. This is the main open problem for the image path. It will not be tuned away on test.
- **V1_NO_UNIQUE_MATCH (11 in runs 1–2, 14 in runs 3–4)** comes from Election Commission notices that are near-identical to each other.
  Abstaining is the right answer for those.
