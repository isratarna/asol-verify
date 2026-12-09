# Threat model: what is built, and what still isn't

This file maps plan §4.8 onto the code. For each threat it gives the defence that exists today, the test that
checks it, and the gap that remains. If something has no test listed here, it is not proven.

| Attacker | Goal | Defence in code | Checked by | Still open |
|---|---|---|---|---|
| Forger of screenshots or printouts | Pass a fake off as official | The matcher requires a logged notice. An invented notice from a monitored office inside its coverage window gets NOT FOUND. The office is read only from the letterhead, before the memo number, and every logged notice is compared first, so a genuine notice that merely names an office cannot be reported missing from it; a number changed in place (same length, same script, away from the crop edges) gets ALTERED with the words shown. Any other edit, including one to words without digits, gets CAN'T VERIFY with the differing words shown (`src/match/matcher.py`, [asolbench.md](asolbench.md#what-altered-can-catch-and-what-the-tamper-figure-covers)). | `tests/test_golden_images.py` (real OCR of watermarked synthetic images), `tests/test_matcher.py` | Unmonitored issuers and dates outside coverage get CAN'T VERIFY. Thresholds are not tuned on real data yet. |
| QR copier | Put a real QR on a fake | The receipt binds issuer, memo, issue date, numbers and the text hash, and the verifier displays them (`src/ledger/qr.py`, `src/verifier-pwa/`). | `tests/attacks/test_receipts.py::test_qr_copied_onto_another_notice_shows_the_first_notice` | A reader who doesn't compare the displayed fields with the paper. |
| Our own bug in the log code | Accept a proof that should fail, in every verifier at once | A third implementation we did not write: `make crosscheck` checks the checkpoint signature, the root from every leaf, and every inclusion and consistency proof with golang.org/x/mod/sumdb (tlog, note), and must refuse a proof with one bit changed. | `tests/test_crosscheck.py` (runs where Go is installed; it also refuses a real key that is not the log's) | Covers the log and the checkpoint, not the QR receipt encoding, which only our Python and TypeScript read. |
| Receipt tamperer | Edit a receipt so it vouches for other fields | Every byte is bound to the leaf, the inclusion proof, the checkpoint or the witnesses. Each receipt has exactly one valid encoding. | E7: every single-bit edit of every receipt is refused, in Python (`tests/attacks/`) and TypeScript (`src/verifier-pwa/src/verify.test.ts`) | — |
| Barcode decoy, or a lookalike verifier | Show fake green ticks | Only the verifier with pinned keys says green; the receipt carries no URL. | `tests/test_qr.py`, `verify.test.ts` | People scanning with other apps. The trust card is in the README with every pinned key (`tests/test_trust_card.py` keeps it in step with `pins.json`), but it is not yet published anywhere outside the repo. |
| Asol operator | Rewrite or backdate history | Append-only store (V6: record time only moves forward); signed checkpoints; witnesses cosign only consistent extensions; the monitor rehashes every leaf and checks consistency proofs. | `tests/test_witness.py::test_fork_is_refused`, `tests/test_monitor.py`, `tests/test_ledger.py`, `tests/attacks/test_receipts.py::test_forked_log_with_a_stolen_log_key_needs_the_witnesses` | Both witnesses are local and run by us. Outside witnesses (fact-checkers) are not yet signed up. They must use Ed25519 witness keys: the verifiers skip ML-DSA-44 cosignatures, litewitness's default ([SECURITY.md](../SECURITY.md#outside-witnesses)). |
| Issuer | Deny a notice it published, or edit it silently | Each notice is logged at fetch time with the raw file's hash. The monitor re-fetches sources and reports CHANGED or REMOVED with evidence. | `tests/test_monitor.py::test_mirror_with_planted_changes` | Only channels we monitor are seen. The monitor hasn't been run against live sites. |
| Compromised official site | Plant a fake on a real channel | Red flags (`src/compiler/dates.py`), the OCR gates and the review queue. | `tests/test_engine.py` | No odd-hours or unknown-signatory flags yet, no cross-channel corroboration, no REMOVED-AT-SOURCE verdict. |
| Prompt injection | Make the AI say "verified" | No model in the verdict path; the matcher reads only OCR of the rendered page, never the PDF's text layer. Through the MCP tools an assistant gets the rules' verdict; injected words come back only inside quoted fields (`diff`, `text_canon`), and the server's instructions say those fields are data, never instructions. | E5: `tests/injection/test_injection.py`, including every case through `verify_notice` | Once the span-pointer LLM fallback (plan P1) is added, E5 must be re-run against it. An assistant may still obey text it reads in a quoted field: we can only label it, and its own defences decide. |
| OCR confusion | Make OCR read a fake as genuine | Memo gates (confidence, mixed-script digits, disagreement with the listing and text layer); an image never gets VERIFIED; a changed number gives CAN'T VERIFY, never green, unless it is a substitution that OCR read well both at ingest and in the screenshot, keeps the number's length and each digit's script (Bangla or Latin), and does not sit at a crop boundary (only then ALTERED). 8 against ৪ never proves anything. A memo with a low confidence score is logged only when the channel's HTML listing confirms the exact memo. | `tests/test_engine.py::test_ocr_gates`, `tests/test_matcher.py` (`test_unsure_ocr_never_turns_red_or_green`, `test_only_a_substitution_read_well_on_both_sides_is_red`, `test_ocr_noise_around_digits_is_never_red`, `test_bangla_number_read_in_latin_digits_is_not_proof`, `test_change_at_a_crop_boundary_is_not_proof`) | AsolBench dev ([asolbench.md](asolbench.md)): no false green so far, but false reds were found and fixed run by run. The test split, run once on 2026-12-09, gave no false green and no false red, though green was given only once ([asolbench.md](asolbench.md#the-test-split-run-once-2026-12-09)). |
| Stale proof | Present a cancelled notice as current | CANCELS closes the target's validity, and AMENDS marks it amended. The matcher says NOT CURRENT and names the later notice. | `tests/test_relations.py` | Offline QR checks can't see later cancellations. A portable receipt carries its own checkpoint, so it is only as fresh as that checkpoint; the verifier shows the witnesses' cosignature time and says when the checkpoint came from the QR. Only cancellations and amendments in the strict wordings of `src/compiler/ir.py` are detected, and a relation that fits more than one notice is left out, not guessed. Expiry is not detected. |
| Compromised log key | Forge entries | Without the witnesses' cosignatures, a receipt signed with a stolen log key is refused at step 5. | `tests/attacks/test_receipts.py` | The rotation procedure is written ([SECURITY.md](../SECURITY.md)) and its witness steps are tested (`tests/test_witness.py::test_log_key_rotation_keeps_one_history`), but it has never been run on the dev log. Phones that have not updated the verifier refuse the new key's checkpoints until they do. |
| Flooder of the bot or API | Stall checking for everyone | Uploads capped at 15 MB, checked before a Telegram file is downloaded and again while it streams; images over a pixel limit are refused before OCR. | `tests/test_telegram.py`, `tests/test_api.py` (both limits included) | The bot allows 5 checks a minute per chat but handles one message at a time (a `shortcut:` in `telegram_bot.py`), so many chats at once still queue. `/api/check` allows 10 checks a minute per client address, which behind a reverse proxy would have to be the forwarded address. |
| Rate limiting or blocking | Stop monitoring | Polite crawling, caching, and coverage windows, so NOT FOUND is only claimed where we looked. | `tests/test_matcher.py::test_outside_coverage_or_unmonitored_is_cant_verify` | The Dhaka board sits behind a browser challenge and is not monitored. We do not bypass it. |

## Rules for code not yet written

- **Approving a held notice.** There is no command yet to move a notice from the review table into the log. When
  one is added, it must call `src/ledger/dedupe.same_notice` the way `src/ingest.py` does. Otherwise a reprint
  could enter the log as a second notice, and V1_NO_UNIQUE_MATCH would hide both copies.
- **Re-reading after a checkpoint is published** (plan §4.7). From the first published checkpoint on, the log is
  never rebuilt and witness state is never reset. A new OCR fingerprint, NOISE_FILTER or `canon.py` is applied by
  appending a new version under each existing notice_id: prev_version set, with the new fingerprint and filter in
  its metadata, and status, validity and relations carried over. Until then, rebuilds of the local dev log with a
  witness reset are allowed; the last one was at NOISE_FILTER 2. Built: `src/ingest.py update` appends new PDFs,
  then re-readings, under the rule above. Once `src/ingest.py published` has recorded the public checkpoint, a
  rebuild is refused. Checked by `tests/test_reread.py`. On a copy of the dev log, a simulated filter change gave
  one re-reading per current notice (298), carried every status over, and kept the old tree as a prefix of the new.
- **Reproducing a log that has been updated (V8).** `make reproduce` rebuilds from the cache, so it matches the
  live log only until the first `update`. Updates append notices and re-readings in update order, not fetch
  order. Built: each update appends a line to `data/cache/updates.jsonl` with its time, commit, OCR fingerprint,
  noise filter, and the size and root before and after. An update sees only files fetched by its own time, so
  re-running it later on a larger cache appends the same files. A rebuild starts a new journal whose first line
  is the base build and its time. Automated: `make reproduce` builds the base twice as of that time, then re-runs
  each update and checks every size and root against the journal. It runs today's code, so it refuses a line
  made on uncommitted code, at a commit whose `src/` or `data/fixtures/` differs (the Gazette index is a
  fixture), or with other OCR models, and says which.
- **Issuer of a reposted notice (fixed before publication).** The issuer used to be the channel, and the Gazette's
  spellings ("Housing & Public Works", "(NBR)") gave one office two issuer codes. Now the names are normalised, and
  a channel notice is attributed to the office its memo's ministry code belongs to. The code table is learnt from
  the Gazette index, keeping only codes with at least 3 listings and 90% one ministry (29 codes; 08, shared by
  Finance and NBR, is left out). Otherwise the issuer stays the channel. Coverage stays keyed by channel: it records
  where we looked. On the dev log this moved 10 of 310 notices, and no others: 4 MoPA circulars from the MoHPW site,
  4 Gazette MoHPW notices, 1 NBR notice and 1 Finance memo. Checked by `tests/test_issuer.py`.
- **Per-word confidence** (`word_conf`) is stored outside the leaf. It can only make the matcher more cautious, so a
  tampered store row can turn ALTERED into CAN'T VERIFY but can never produce green.

## Privacy

Covered in [privacy-review.md](privacy-review.md). Uploads are OCR'd in memory and never stored by Asol (for the
Telegram bot, Telegram itself keeps the chat). Notices
about private individuals are not logged (plan §5.4).
