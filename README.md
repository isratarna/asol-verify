# Asol (আসল) — Is this notice real?

> **আসল না নকল?** Scan any Bangladeshi government notice (a screenshot, a printout or a QR code) and see in seconds whether the office really published it, whether anyone changed it, and whether it is still in force. Works offline. **The AI reads; it never decides.**

## For SafeSpace Hacks judges

- **Who it helps:** someone in Bangladesh who gets a forwarded "government circular" late at night and has to decide
  whether to act on it or share it.
- **Safer outcome:** a real notice with one number changed comes back **ALTERED**, with the changed number shown
  next to the official text ([screenshot](docs/screenshots/03-altered.png)). On the held-out test split no fake was
  shown green and no genuine notice red; a vision LLM asked "is this real?" let 16 of 87 tampers through.
- **Limitation:** only in-place number edits are judged (59 of 87 caught); screenshots of genuine notices almost
  never reach green; both witnesses are run by us; the diff also lists OCR noise next to the real change.
- **Website:** https://isratarna.github.io/asol-verify/ (front page, how it works, the evidence).
- **Try it with no install:** open the [live offline verifier](https://isratarna.github.io/asol-verify/verify/), choose
  [`docs/demo/receipt.png`](docs/demo/receipt.png) under "From a photo", and see the six checks pass.
- **Screenshots:** [`docs/screenshots/`](docs/screenshots/). **Demo inputs** (fakes watermarked):
  [`docs/demo/`](docs/demo/). **Full write-up, credits and build dates:** [SUBMISSION.md](SUBMISSION.md).
- **Built:** 5–9 December 2026 (see the git history), with Claude Code as a coding assistant. No AI decides a verdict.

## Status

**Phases 1–7 have working code, and the numbers below are measured.** The full blueprint is in [`plan.md`](./plan.md), and the Phase 0 findings are in [`docs/phase0-survey.md`](./docs/phase0-survey.md).

| Part | Where | State |
|---|---|---|
| Polite collector, OCR with pinned models, canonical text | `src/collect/`, `src/normalize/` | Built; 486 cached PDFs from 5 sources |
| Notice compiler (memo, dual date, type, CANCELS) and engine invariants V2, V3, V4, V6 | `src/compiler/`, `src/engine/` | Built; rules only, no LLM |
| Bitemporal store, Merkle log, signed checkpoints, QR receipts | `src/ledger/` | Built. The dev log (`make ingest`, from the cached PDFs) holds 310 notices in 328 leaves, and replays to the same root. 199 more are held for review, 116 of them for printing no Bangla-and-Gregorian date pair that the parser can read |
| Matcher with the six verdicts, HTTP API, Bangla-first web app | `src/match/`, `src/api/`, `src/web/` | Built; thresholds not yet tuned on real data. An uploaded image with an Asol QR receipt is also checked on the cryptographic path, in the browser, with the offline verifier's code (not yet seen in a browser). A stamped PDF carries its receipt as an embedded file too, which the server verifies the same way; its OCR verdict next to that stays CAN'T VERIFY, because the caption and the re-rendered page differ from the logged text |
| MCP tools `verify_notice`, `lookup_memo`, `notice_status` for AI assistants and newsroom tools | `src/api/mcp_server.py`, `make mcp` | Built (stdio). Tried end to end with the MCP client library on the dev log; not yet with an outside assistant |
| Telegram bot: forward a screenshot, PDF or text, or `/memo <number>` | `src/api/telegram_bot.py`, `make bot` | Built and tested against a mock Telegram; not yet run with a real bot token. Same verdicts and wording as the web app (`src/web/src/i18n.json`) |
| QR stamp: a logged notice's PDF with its portable receipt in a strip below page 1, captioned as added by Asol | `src/issuer/stamp.py` | Built; `make rehearse` checks that the stamped page, rendered at 150 dpi, scans back to the receipt with the verifier's QR reader. Issuer keys (ISSUER-STAMPED) are not built |
| Akoma Ntoso 3.0 export: each logged notice as an AKN `doc` with FRBR identifiers and Asol's evidence | `src/ledger/akn.py` | Built; all 308 current notices export and parse as XML. Not checked against the AKN schema |
| Offline QR verifier (PWA); compact and portable receipts | `src/verifier-pwa/`, `src/ledger/qr.py` | Built; not yet tried on phones. On the dev log a compact receipt is 264–419 bytes (QR version 12–16 at level M); a portable one, which carries the checkpoint's three signatures and needs no cached checkpoint, is 488–643 bytes (version 17–20). `python -I src/ledger/qr_size.py` |
| Witnesses (C2SP tlog-witness) and monitors | `src/witness/`, `src/monitor/` | Built; no outside witness yet |
| Go cross-check against the Go team's reference code (`x/mod/sumdb`) | `src/crosscheck/`, `make crosscheck` | The dev log's signature, root, all 328 inclusion proofs and all 327 consistency proofs agree |
| Attack tests (E7) and prompt-injection tests (E5) | `tests/attacks/`, `tests/injection/` | Passing |
| AsolBench v1 (degraded and tampered screenshots); baselines and the vision-LLM comparison | `src/bench/`, [`docs/asolbench.md`](./docs/asolbench.md) | Dev split only, 11 runs. On all 210 dev notices: 0 false green, 0 false red, and 114/210 tampers caught (54%), but most of dev has been looked at while the rules were made. Genuine screenshots do not yet reach MATCHES, so "no false green" does not yet test green. The tamper figure covers in-place digit edits only ([what ALTERED can catch](./docs/asolbench.md#what-altered-can-catch-and-what-the-tamper-figure-covers)). **Test split, run once (88 notices): 0 false green, 0 false red, 59/87 tampers caught (68%)**, every genuine copy found its notice and one reached MATCHES. On the same test images, a vision LLM (Gemini 2.5 Flash) asked "is this real?" let 16/87 tampers through (18%) and called 66/88 genuine notices fake (75%) |

Rehearse the demo with `make rehearse`: it makes the §9.1 inputs (a recreated fake, a doctored notice, an amended notice, a portable QR, a stamped notice to print), all watermarked and all from the dev split, and checks each verdict offline. On the dev log all five come out as the script says.

Run the tests with `python -m unittest discover -s tests`, and the verifier's tests with `npm test` in `src/verifier-pwa`.

*This project was first planned as "Statute Ledger". On 5 Dec 2026 it pivoted: same technology, aimed at a problem Bangladesh keeps having. "Asol" is a working name.*

---

## The problem

- **Fake circulars go viral before anyone can check.** On 1 April 2026 a fake "Ministry of Public Administration" circular announcing two work-from-home days a week spread on Facebook. The ministry confirmed it was fake the next day. ([Digibanglatech](https://digibanglatech.news/172619), [Dismislab](https://en.dismislab.com/?p=10995))
- **Fake recruitment notices cost people money.** A forged notice for 161 posts used a fabricated memo number and a forged signature ([bdnews24](https://bdnews24.com/bangladesh/aca0b1915bcc)). One gang handed candidates fake appointment letters with barcodes ([The Daily Star](https://www.thedailystar.net/node/3254001)).
- **The official advice is "check the ministry's website"** ([BSS](https://www.bssnews.net/news/262058)). That doesn't help with a screenshot at 10 pm, a scanned PDF, a lookalike domain, or no internet. Bangladesh's July–August 2024 shutdown was the longest in its history ([OONI](https://ooni.org/post/2025-bangladesh-report/)).

---

## What Asol tells you

Every check returns exactly one verdict, with evidence: the official text, its source, the fetch time, the signed checkpoint and the witnesses.

| Verdict | Meaning |
|---|---|
| ✅ **VERIFIED** | An exact match to a logged official notice, proven against a witnessed checkpoint (QR stamp, pasted text or original PDF) |
| ✅ **MATCHES OFFICIAL** | A screenshot or photo matched to one logged notice, with every critical field identical. The official text is shown so you can compare |
| 🟡 **NOT CURRENT** | Genuine, but cancelled, amended or expired. Shows by which notice and from when |
| 🔴 **ALTERED** | Matches a logged notice except for specific words, which are highlighted |
| 🔴 **NOT FOUND** | The claimed office is monitored, but has no such notice as of the latest checkpoint |
| ⚪ **CAN'T VERIFY** | Office not monitored, image unreadable, or a check failed. The reason is shown |

**Red flags** (shown, never decisive): the Bangla and English dates disagree, the weekday doesn't match the date, the memo number's format or year looks wrong, or day counts don't add up.

> **Verified means "this office published this exact text".** It never means the content is true, lawful or wise.

---

## How it works

Asol is a deterministic, fail-closed pipeline. **The AI never decides and never writes**: OCR and the LLM only read text and point at token ranges in it. Verdicts come from deterministic checks against a transparency log that independent witnesses (fact-checkers, newsrooms, universities) cosign. A better-looking fake still isn't in the log.

```mermaid
flowchart TD
    SRC["Official channels: Bangladesh Gazette, ministry and office websites, education boards"]
    ISS["13. Issuer console (pilot): stamp notices at source"]
    COL["1. Collector: polite crawl, raw bytes, source hashes"]
    NORM["2. Normaliser: legacy Bangla fonts to Unicode, OCR, canonical text"]
    COMP["3. Notice compiler: rules first, span-pointer LLM fallback"]
    ENG["4. Deterministic engine + invariants V1-V8"]
    CANT["CAN'T VERIFY (reason) to review queue"]
    BT["5. Bitemporal store: in force when x known when"]
    TLOG["6. Transparency log: Merkle tree, signed checkpoints, tiles"]
    WIT["7. Witnesses xN: fact-checkers, newsrooms, universities"]
    MON["8. Monitors: re-fetch sources, check consistency"]
    USER["Citizen: screenshot, photo, printout, memo number"]
    WEB["11. Web app: verdict, diff, timeline, evidence"]
    API["10. API, MCP tools, chat bots"]
    MATCH["9. Matcher: OCR, candidates, diff, verdict"]
    PWA["12. Offline verifier PWA: QR scan, pinned keys, trace"]

    SRC -->|polite crawl + local cache| COL
    ISS --> COL
    COL --> NORM
    NORM --> COMP
    COMP -->|Notice IR + Relation IR| ENG
    ENG -->|check fails| CANT
    ENG -->|accepted + proof object| BT
    BT --> TLOG
    TLOG -->|add checkpoint| WIT
    MON -.->|re-fetch and compare| SRC
    MON -.->|consistency proofs| TLOG
    USER -->|upload or memo number| WEB
    USER -->|forward to bot| API
    WEB --> API
    API --> MATCH
    MATCH -->|lookup + status| BT
    TLOG -->|QR: receipt + inclusion proof| PWA
    WIT -.->|pinned witness keys + cached checkpoints| PWA
```

### Component breakdown

| # | Component | Responsibility | Planned stack |
|---|---|---|---|
| 1 | **Collector** | Polite crawling of official channels, local cache, source hashes | Python, `httpx`, SQLite |
| 2 | **Normaliser** | Legacy Bangla font (Bijoy) conversion, OCR, canonical text in display and matching forms | `pypdf`/`pdfminer`, Tesseract `ben+eng` |
| 3 | **Notice compiler** | Parse notices into a typed **Notice IR** (issuer, memo number, dual dates, subject, signatory) and **Relation IR** (`CANCELS`, `AMENDS_WORDS`, `EXTENDS_UNTIL`, `SUPERSEDES`, `REFERS_TO`) | Lark grammars + structured-output LLM that returns token ranges, never strings |
| 4 | **Engine** | Apply relations deterministically, enforce invariants **V1–V8**, fail closed | Python, token-level diff |
| 5 | **Bitemporal store** | Valid time (in force) × record time (known when): status as of a date, "what did the record show at 21:14?", history, upcoming | SQLite (or DuckDB) |
| 6 | **Transparency log** | Canonical leaves, SHA-256 Merkle tree, Ed25519-signed checkpoints, static tiles | Python, C2SP formats |
| 7 | **Witnesses** | Independent organisations cosign checkpoints after consistency checks, which stops split views and backdating | Python reference witness (built); Go `litewitness` cosigns this log's checkpoint and the verifier accepts it (`src/witness/litewitness-interop.sh`, SECURITY.md) |
| 8 | **Monitors** | Re-fetch sources, record edits and removals, check log consistency | Python |
| 9 | **Matcher** | Screenshot → OCR → candidates → alignment → verdict, with OCR-confidence gates | MinHash/LSH, token diff |
| 10 | **API, MCP, bots** | `verify_notice`, `lookup_memo`, `notice_status`; Messenger/Telegram bot | `FastAPI`, MCP server |
| 11 | **Web app** | Upload, verdict, word-level diff, status timeline, evidence panel; Bangla first | React, Vite, TypeScript |
| 12 | **Offline verifier PWA** | Scan QR stamps in airplane mode, fold inclusion proofs, check log + witness signatures against pinned keys, show a step-by-step trace | TypeScript, `@noble/curves`, `@noble/hashes`, service worker, camera API |
| 13 | **Issuer console** *(pilot)* | Lets an office stamp its notices at the source with a QR receipt | Python + web UI |
| 14 | **AsolBench** | Real notices, published fakes (with permission), watermarked synthetic tampering, degraded screenshots, prompt-injection set | Python, `pandas`, `Hypothesis` |

### Verification invariants (V1–V8)

A check can only end **VERIFIED** or **MATCHES OFFICIAL** if V1–V6 pass:

- **V1 — Unique match:** the input resolves to exactly one logged notice, or to none.
- **V2 — Structural validity:** the Notice IR validates, and the memo number parses under the issuing office's grammar.
- **V3 — Grounded fields:** every extracted value is an exact span of the source text; nothing is generated.
- **V4 — Diff-proof:** for ALTERED and amendments, the token diff equals exactly the declared differences, computed on a separate code path.
- **V5 — Relation integrity:** every cancellation or amendment points to exactly one logged notice; no cycles.
- **V6 — Temporal integrity:** validity intervals are disjoint and ordered, record time only moves forward, and the two calendars agree (or a red flag is raised).
- **V7 — Source differential *(continuous)*:** monitors classify every change at the source.
- **V8 — Replay determinism *(CI)*:** rebuilding from the raw cache yields the identical Merkle root.

---

## Technologies & standards

### Languages & core libraries

- **Backend (Python):** `httpx`, `pypdf`/`pdfminer`, Tesseract OCR, `Lark` / ReDoS-safe regexes, SQLite (or DuckDB), `FastAPI`, `pandas`, `Hypothesis`; optional Z3 for cross-notice consistency checks.
- **Frontend & offline verifier (TypeScript):** React + Vite for the web app; an installable offline-first PWA (service worker + camera API) using `@noble/curves` and `@noble/hashes` for Ed25519 and SHA-256 in the browser; optional `tesseract.js` for on-device OCR.
- **Witnesses & cross-checks (Go):** `golang.org/x/mod/sumdb` for the cross-check (built); `filippo.io/torchwood`'s `litewitness` for C2SP witness interoperability (run 2026-12-09 in WSL: it cosigned, and the verifier accepted it).

### Applied CS & standards

| Domain | Technologies & standards | Role in Asol |
|---|---|---|
| **Compiler design & neuro-symbolic safety** | Typed Notice/Relation IR (JSON Schema), Lark grammars, span-pointer LLM contract | The AI can only point at text, so invented values and prompt injection never reach a verdict |
| **Formal checks & testing** | Token-level diff-proofs, invariants V1–V8, property-based testing, differential testing | Prove exactly what changed; target zero fakes shown green |
| **Bitemporal data modelling** | `valid_from`/`valid_to` × `recorded_from`/`recorded_to`, hash-chained rows | "Is it still in force?" and "what did the record show when the fake went viral?" |
| **Transparency logs & applied crypto** | SHA-256 Merkle trees (`0x00` leaf / `0x01` node, **RFC 6962 / RFC 9162**), **RFC 8785** canonical JSON, **Ed25519 (RFC 8032)**, **C2SP** `signed-note`, `tlog-checkpoint`, `tlog-cosignature`, `tlog-witness`, `tlog-tiles` | A tamper-evident, witnessed, mirrorable record |
| **Offline verification & compact proofs** | **ISO/IEC 18004** QR (~650 B compact receipts), installed PWA, pinned keys | Verification in airplane mode, resistant to QR copying and phishing |
| **Bangla document processing** | Unicode NFC, legacy-font conversion, Bangla OCR, MinHash/LSH matching | Turn real notices and compressed screenshots into checkable text |
| **AI tooling** | **Model Context Protocol (MCP)** tools, structured outputs | Let chatbots and newsroom tools ground "is this real?" |

---

## What we do not prove

- That a notice's content is true or lawful.
- That an **unmonitored** office didn't publish something: that's why CAN'T VERIFY exists.
- Anything published after your last sync, when you're offline. Offline checks show the checkpoint time.
- That an official channel wasn't hacked: we record what it published, with timestamps, and flag anomalies.
- That a screenshot or photo is genuine. Asol finds the official notice and shows every place your copy differs; it
  says ALTERED only for a number changed in place that both readings saw clearly, and never says a photo is real.
  Only the exact logged file (or its QR receipt) earns VERIFIED.

## Known limitations (measured on the development data)

- **Screenshots.** On 210 development notices, a screenshot of a genuine notice was never called altered or missing,
  and 114 of 210 tampered copies were caught (54%). Every tamper changed one digit in place; edits that change a
  number's length, retype it in the other script, add or remove words, or change words without digits are shown,
  not judged. On the 88-notice test split, run once: no false green, no false red, 59 of 87 tampers caught (68%).
  [Details](docs/asolbench.md).
- **Coverage.** Five sources, 310 notices logged, 199 held for review. Reasons overlap: 116 have no
  Bangla-and-Gregorian date pair the parser can read, 60 have a memo number OCR read with low confidence, 57 have
  a memo in an unknown format, and 43 have none. A held notice gives CAN'T VERIFY, never NOT FOUND.
- **OCR.** Memo numbers are read exactly in 277 of 297 Gazette notices (93%). Scanned paper is not in that sample.
- **Start of force.** A notice counts as in force from its issue date until something logged cancels or amends
  it. Notices that name a later start are rare (6 of 308 current notices) and mixed (one clause only, backdated), so they are
  not parsed yet (`src/compiler/effective_survey.py`). Expiry is not detected.
- **Relations.** Only strict wordings of cancellation and amendment are read, and a relation that fits two
  notices is left out. 62 amendments and 3 cancellations point at notices outside the log.
- **Issuer.** A notice is attributed to the office its memo's ministry code belongs to, for 29 codes learnt from
  the Gazette index; otherwise to the channel it came from.
- **Trust.** Both witnesses are local and run by us. The offline verifier has not been tried on phones. The
  Dhaka education board is behind a browser challenge and is not monitored.

---

## Trust card *(published at first release)*

| Item | Value |
|---|---|
| Log origin | `asol.example/log/v1` (placeholder) |
| Log public key | TBD. Dev key: `asol.example/log/v1+c6e0c7d9+AYRTgl5oL2w8f+OwND6likBMhJXtqPR7gK19F7OV3NN6` |
| Witness keys | TBD (target: 2 of 3, from fact-checkers, newsrooms and universities). Dev, two local witnesses run by us: `witness.local/w1+757667b6+BGN1DGdwRXXdJaky6kupADaBo7kSSp1UVP3lIKURF7Fk` and `witness.local/w2+b1bc53f8+BAtpSU11JB32rbnGSJjM2rizoIV3decaE6p2vfTskNu8` |
| Quorum | 2 witness cosignatures, as pinned in the offline verifier (`src/verifier-pwa/src/pins.json`) |
| Scanner | Only the Asol verifier holds these keys. Another QR app shows the receipt's text, which proves nothing. |
| Key rotation | [SECURITY.md](./SECURITY.md) |
| Reproducible root hash | Dev log, 328 leaves: `5cb2f6c90bbe1868d9cac7bee16fe19009faacaeadbdbedf078764c32827a287` (`make reproduce`: two builds from the cache, then every update in `data/cache/updates.jsonl` re-run and checked against its root) |

---

## Repository structure

| Folder | What is in it |
|---|---|
| `src/collect/` | Polite crawler and source survey |
| `src/normalize/` | OCR with pinned models, canonical text |
| `src/compiler/` | Memo, dual-date and relation rules; the Notice IR |
| `src/engine/` | Invariants V2, V3, V4 and V6 |
| `src/ledger/` | Version store, Merkle log, signed notes, QR receipts, tiles |
| `src/match/` | Matcher and verdicts |
| `src/api/` | HTTP API, MCP tools, Telegram bot |
| `src/web/`, `src/verifier-pwa/` | Web app; offline QR verifier |
| `src/witness/`, `src/monitor/` | Witness (C2SP tlog-witness) and log/source monitors |
| `src/crosscheck/` | Go cross-check with `x/mod/sumdb` |
| `src/bench/`, `src/demo/` | AsolBench; demo rehearsal |
| `tests/` | Unit, golden, attack (E7) and injection (E5) tests; vectors shared with TypeScript |
| `data/fixtures/` | Gazette index, frozen AsolBench split |

[`plan.md` §8.6](./plan.md#86-repo-skeleton) has the planned layout. Of `src/issuer` (the issuer console), only the QR stamp is built.

---

## Disclaimers & data use

- **Independent project.** Not affiliated with or endorsed by the Government of Bangladesh. Asol never uses government logos as its own branding.
- **Provenance, not truth.** Asol verifies who published a text, not whether it is correct. Not legal advice.
- **Source data.** Public notices from official government channels, mirrored for verification under polite-crawling rules, always attributed to the issuing office. Personal data is minimised; a takedown contact will be published at first release.
- **Test data.** Synthetic fakes used for testing are watermarked and never published unwatermarked.
- **Privacy.** What you upload is checked in memory and never stored or logged by Asol; with the Telegram bot,
  Telegram itself keeps the chat ([privacy review](./docs/privacy-review.md)).
- **AI.** No AI model decides a verdict: OCR is Tesseract with pinned models, and the verdicts come from fixed
  rules. A vision LLM (Gemini 2.5 Flash) appears only as a measured comparison on watermarked bench images, never
  on user uploads. The MCP tools serve AI assistants, and tell them that quoted document text is data, never
  instructions. The code was written with Claude Code (Anthropic) as a coding assistant.
- **Licence.** GNU AGPL-3.0 or later ([LICENSE](./LICENSE)), as PyMuPDF requires; free to use, change and share. A
  public deployment must offer its users the source code.
- **Attribution and licences.** Sources and third-party software are listed in [NOTICE](./NOTICE).
