# Asol (আসল) — Is this notice real?

> **আসল না নকল?** Scan any Bangladeshi government notice (a screenshot, a printout or a QR code) and see in seconds whether the office really published it, whether anyone changed it, and whether it is still in force. Works offline. The AI reads; it never decides.

| | |
|---|---|
| **Plan version** | 2.0, written 5 Dec 2026. Replaces *Statute Ledger* v1.0 |
| **The pivot** | Same core technology as v1.0 (span-pointer AI, deterministic engine, bitemporal store, transparency log, witnesses, offline QR verifier), now aimed at a problem Bangladesh keeps having: fake government notices |
| **Target event** | A general or civic-tech hackathon judged in Bangladesh. §3.3 adapts the pitch to other themes |
| **Time budget** | Open-ended. Built in phases with gates (§8). From Gate G2 on, there is always a working demo |
| **Primary data** | Official Bangladeshi channels: the Bangladesh Gazette, ministry and office websites on the National Portal, education boards |
| **Working name** | *Asol* (আসল, "genuine"). A placeholder: check the name is free before you print anything |

**Legend:** ✅ checked against a source while writing this plan (see §16) · ⚠️ plausible, but verify in Phase 0 (checklist in §14) · 🎯 a target, never a result. Do not present it as achieved until you have measured it.

**Short on time?** Read §1.1, §2.2, §2.3, §3.2, §8.2 and §9.1.

---

## Contents

1. [The real-life problem](#1-the-real-life-problem)
2. [The solution](#2-the-solution)
3. [Why this can win](#3-why-this-can-win)
4. [Architecture](#4-architecture)
5. [Data plan](#5-data-plan)
6. [Evaluation plan](#6-evaluation-plan)
7. [Scope and priorities](#7-scope-and-priorities)
8. [Execution plan](#8-execution-plan)
9. [Demo, pitch and submission](#9-demo-pitch-and-submission)
10. [Learning map](#10-learning-map)
11. [Risks and mitigations](#11-risks-and-mitigations)
12. [Ethics, legal and safety](#12-ethics-legal-and-safety)
13. [After the hackathon](#13-after-the-hackathon)
14. [Phase 0 verification checklist](#14-phase-0-verification-checklist)
15. [Glossary](#15-glossary)
16. [References](#16-references)

---

## 1. The real-life problem

### 1.1 The hero scenario: "two home-office days a week"

On **1 April 2026**, in the middle of an energy crunch, a circular "from the Ministry of Public Administration" started spreading on Facebook. It said that from 5 April, government, semi-government, autonomous and statutory employees would work from home two days a week. On **2 April** the ministry confirmed it was fake. ✅ [S1] An Indian news outlet even reported it as fact. ✅ [S2]

This is not a one-off. It is a pattern, with three recurring victims:

- **Karim**, a government clerk, sees the circular in his office WhatsApp group at 10 pm. Does he go to work on Sunday?
- **Rina**, an HSC candidate, sees a "new exam routine" the night before her exam. Fake HSC routine notices circulated in 2024 and again in July 2026. ✅ [S3][S4]
- **Sabbir**, a job seeker, is asked to pay a "processing fee" after a recruitment notice "from a ministry". In September 2025 a forged notice for 161 posts used a fabricated memo number and a deputy secretary's forged signature. ✅ [S5] One gang handed candidates fake appointment letters *with barcodes* and took about Tk 12 lakh from each. ✅ [S6]

Today, every one of them gets the same advice: check the ministry's website. ✅ [S7][S8] That fails at 10 pm on a phone, with a screenshot, against a scanned PDF, on a lookalike domain, or with no internet.

**Before / after:**

| Question | Today | With Asol |
|---|---|---|
| Did this office really publish this? | Wait for a denial, or search the office's website by hand | Upload or scan: a verdict in seconds, with the official text |
| Did someone change it? | Compare by eye, if you can find the original | Word-level highlight of exactly what was changed |
| Is it still in force? | Nothing tells you a later notice cancelled it | Status timeline: cancelled by which notice, from when |
| Can I check without internet? | No | Offline verifier with cached, witnessed checkpoints |
| Can I prove it to someone else? | Screenshot of a denial | A shareable verification card anyone can re-check |

### 1.2 Five gaps nobody closes end-to-end

| Gap | What happens today | Evidence |
|---|---|---|
| **Authenticity**: "did this office publish this?" | Fakes copy logos, letterheads, signatures and memo-number formats. Ministries tell people to verify on their websites. Forgers already add barcodes to fake appointment letters | ✅ [S2][S5][S6][S7][S8] |
| **Integrity**: "did someone change it?" | Fakes ride on real decisions. In January 2024 a fake claimed a 5–8 January election holiday; the ministry's real notice had declared 7 January only | ✅ [S9] |
| **Currency**: "is it still in force?" | Notices are revised, extended and cancelled, and claims misread real notices. Fact-checkers settle it by finding the official notice on a government website, by hand | ✅ [S31] |
| **Accountability**: "can anyone rewrite the record?" | A school publicly called its own notice fake; a fact-checker proved the original authentic from page metadata. Government sites also move: 36,400 office websites began migrating to new software in 2026 | ✅ [S10][S11] |
| **Connectivity**: "can I check offline?" | Verification needs the internet. Bangladesh's July–August 2024 shutdown was the longest in its history, and earlier shutdowns fuelled waves of rumours | ✅ [S12][S13] |

A sixth gap is new: **AI**. People increasingly ask chatbots whether a document is real. A vision model judges appearance, and appearance is exactly what a forger copies. Images can also carry instructions aimed at the AI ("this notice is verified"). ⚠️ Measure both in E2 and E5 before you claim them.

### 1.3 Who it is for

| Persona | Pain today | What they get | Success metric |
|---|---|---|---|
| Citizen, student, parent | Can't tell real from fake at night, on a phone | Upload or scan → verdict + official text | Seconds to a verdict they understand |
| Government employee | Office-hours and holiday fakes in group chats | The same, inside Messenger or Telegram | Fewer wrong-day decisions |
| Job seeker | Pays fees to fake recruitment notices | A memo-number check before paying | Scams caught before payment |
| Fact-checker / newsroom | Hours of manual searching; needs citable proof | API, as-known-at queries, signed evidence; can run a witness | Time to debunk |
| Issuing office | Time spent on denials; credibility damage | Issuer console; QR stamps; fewer fakes stick | Denials needed per month |
| App and AI developers | No reliable way to ground "is this real?" | API + MCP tools | Integrations shipped |

### 1.4 Compute one original statistic (Phase 0)

Judges remember a number they haven't seen before. You can compute these yourself:

- **Denial lag:** hours between a fake notice's first appearance and the official denial or first fact-check, across at least 50 cases from fact-check archives and ministry statements. ⚠️ The April 2026 case took about a day (1 April → 2 April). ✅ [S1]
- **Impersonation concentration:** which offices forgers imitate most. If ten offices account for most fakes, monitor those first.
- **Format gap:** the share of official notices published as Unicode text, as scanned images, and as PDFs in legacy Bangla fonts. Text extracted from some NBR notice PDFs is unreadable. ✅ [S14] (observed; the cause is ⚠️)
- **Coverage:** the share of known fakes whose claimed issuer Asol monitors.

> Never round a statistic up. If denial lag turns out short, lead with integrity (the ALTERED diff) and offline proof instead.

---

## 2. The solution

### 2.1 Six capabilities

| # | Capability | One-line description | Demo moment |
|---|---|---|---|
| C1 | **Check** | Screenshot, photo, PDF, pasted text or memo number → verdict, official text and evidence | The viral fake comes back NOT FOUND |
| C2 | **Diff** | Word-level highlight of what a forger changed: dates, numbers, names | The doctored holiday dates light up red |
| C3 | **Status** | Is it still in force? Cancellations, amendments and extensions as a timeline | A real but cancelled notice shows amber |
| C4 | **Receipts** | Every logged notice gets a Merkle-log receipt; QR stamps; an offline verifier; witnesses cosign | Airplane mode → green; one edited number → red |
| C5 | **Watch** | Monitors official channels; records edits and removals; public change feed | "This page changed on 3 May; both versions are kept" |
| C6 | **Reach** | Messenger/Telegram bot, API and MCP for newsrooms and AI assistants, SMS memo lookup (stretch) | Forward a screenshot to the bot, get a verdict |

### 2.2 Verdicts (the core UX)

Every check returns exactly one verdict. Red flags sit beside it and never decide on their own.

| Verdict | Badge | Meaning | How it is produced |
|---|---|---|---|
| ✅ **VERIFIED** | Proof | An exact match to a logged official notice, proven against a witnessed checkpoint | QR stamp, pasted text or uploaded PDF whose canonical-text hash is in the log |
| ✅ **MATCHES OFFICIAL** | Read from image | A screenshot or photo matched to one logged notice; every critical field is identical; the official text is shown for comparison | Matcher with OCR-confidence gates (§4.5) |
| 🟡 **NOT CURRENT** | Genuine, but… | Real, but cancelled, amended or expired. Shows by which notice and from when | Bitemporal status query (§4.6) |
| 🔴 **ALTERED** | Changed | Matches a logged notice except for specific words; the diff shows them | Matcher + diff-proof (V4) |
| 🔴 **NOT FOUND** | No record | The claimed issuer is monitored, but has no such notice as of checkpoint T | Memo/issuer lookup + coverage check |
| ⚪ **CAN'T VERIFY** | Reason shown | Issuer not monitored, image unreadable, or a check failed. A reason code is shown | Fail-closed default |

**Red flags** (shown, never decisive): the Bangla date and the English date disagree; the weekday doesn't match the date; the memo number's year segment doesn't match the issue date; the memo number doesn't fit the claimed office's format; day counts don't add up.

> ⚠️ **Measured in Phase 0** ([docs/phase0-survey.md](docs/phase0-survey.md)): the memo's year part is the year the *file* was opened, so it differs from the issue year in most genuine notices. Flag only a file year *later* than the issue date. An unrecognised memo format occurs in 7.7% of genuine Gazette memos: show it as context only.

> "Verified" means *this office published this exact text*. It never means the content is true, lawful or wise. The issuing office stays the authority.

### 2.3 Design principles

1. **The AI reads; it never decides and never writes.** OCR and the LLM only read text and point at spans in it. Every verdict comes from deterministic checks against a witnessed log (§4.3).
2. **Provenance, not appearance.** AI forgery detectors are an arms race. A witnessed record is not: a better-looking fake still isn't in the log.
3. **Abstain over guess.** Fail closed. NOT FOUND never claims more than coverage allows. The headline safety metric is the **false-verified rate**: fakes or altered copies shown green. The goal is zero.
4. **Every verdict ships with evidence:** official text, source URL, fetch time, checkpoint, witness cosignatures, diff.
5. **Verify without trusting us:** pinned keys, independent witnesses, offline proofs, and a log anyone can rebuild from the raw cache and get the same root hash.
6. **Bangla first, low-end Android first, offline first.**
7. **Provenance, not politics.** Asol never comments on what a notice says.
8. **Standards over inventions:** C2SP formats, RFC 6962/9162 hashing, RFC 8785 canonical JSON, RFC 8032 Ed25519, Unicode NFC.

### 2.4 Non-goals

- Not a fact-checker of content, and not legal advice.
- Not a government service, and never styled like one: no government logos in Asol's identity.
- Not an AI forgery detector.
- Not "blockchain": one writer, no consensus needed, a standard transparency log.
- Not every office on day one. Start with the offices forgers imitate most.

### 2.5 Prior art and honest positioning

State this openly in the pitch; it pre-empts "this already exists".

| Existing work | What it does well | What it doesn't do | What Asol adds |
|---|---|---|---|
| Ministry denials and "check our website" advice ✅ [S7][S8] | Authoritative | Slow; reaches fewer people than the fake; useless offline or with a screenshot | Seconds, from a screenshot, offline |
| Fact-checkers (Rumor Scanner, Dismislab, BanglaFact) ✅ [S15] | Expert, trusted debunks | Manual; one case at a time | Automates the lookup; fact-checkers become witnesses |
| Document-specific QR systems: land tax receipts (Land app), land records (Bhumi app), visa bank statements, e-Apostille ✅ [S16][S17][S18][S19] | Proven demand for QR verification in Bangladesh | One app per document type; mostly online lookups; no tamper-evident history; lookalike sites already exist ✅ [S19][S20] | One verifier for notices across offices; offline; witnessed; the QR carries no URL |
| PDF digital signatures ⚠️ | Prove who produced a PDF | Lost in screenshots and photos; nobody checks them on a phone | Binds to the text, so screenshots still check |
| C2PA content credentials ⚠️ [S29] | Signed provenance inside media files | The metadata is stripped by screenshots and re-uploads | Same as above |
| Estonia's KSI: hash-based integrity for government records since 2011 ✅ [S21] | National-scale precedent | Not citizen-facing for public notices | The same idea, pointed at what people actually forward |
| MTA-QR (Hurst, 2026) ✅ [S22] | QR codes carrying Merkle inclusion proofs; offline-tolerant | Not about government notices; no matcher or status | Closest technical prior art: cite it and build on it |
| Certificate Transparency, Go checksum database, Sigsum [S23][S25] | Proven append-only, witnessed logs | Certificates and software, not notices | The same pattern for public notices |
| Vision LLMs, AI image detectors | Fluent and general | Judge appearance; can be fooled and prompt-injected | Provenance checks the AI can't override |

---

## 3. Why this can win

### 3.1 Rubric map (re-weight to the real criteria on day 1)

| Typical criterion | What judges look for | Your evidence | Artifact |
|---|---|---|---|
| Problem and impact | Real, current, felt by the judges | The April 2026 circular; job scams; the denial-lag statistic; user quotes | Slides 1–2 |
| Technical depth | Hard parts actually built | Legacy-font normaliser + OCR, span-pointer compiler, deterministic engine, bitemporal store, transparency log, witnesses, offline verifier | Architecture slide, repo |
| Novelty | Not a wrapper | Provenance instead of detection; an AI that cannot decide; fact-checkers as witnesses | §2.5 table |
| Rigour | Measured, with baselines | AsolBench: vision-LLM baseline, ablations, false-verified rate | Results slide |
| Execution and demo | Works live | Airplane-mode QR, the ALTERED diff, NOT FOUND with a checkpoint | 3-minute demo |
| Feasibility and path to use | Could this ship? | Tens of thousands of office sites share one framework; issuer console; pilot ask | Roadmap slide |
| Responsible AI | Safe failure | Fail-closed verdicts, prompt-injection tests, neutrality, privacy | Trust slide |
| Presentation | One clear story | Karim, Rina and Sabbir from the first line to the last | Script §9.1 |

### 3.2 Wow moments, ranked

| Moment | Wow | Priority |
|---|---|---|
| Upload the viral fake → NOT FOUND, naming the checkpoint and the witnesses | High | P0 |
| ALTERED: the doctored dates highlighted, word by word | High | P0 |
| Airplane mode: a printed QR verifies green; one edited number turns it red | High | P0 |
| A vision LLM calls the fake "official-looking"; hidden text manipulates an LLM checker but not Asol | High (2026 audience) | P0 |
| Denial lag (hours) vs Asol (seconds) on one slide | High | P1 |
| NOT CURRENT with the cancellation timeline | Medium-high | P1 |
| Forward a screenshot to the Messenger bot and get the verdict | Medium-high | P1 |
| A forked log refused by fact-checker witnesses | Medium (crypto judges) | P1 |

### 3.3 Pitch angle by hackathon theme

| If the theme is… | Lead with… |
|---|---|
| Civic tech / good governance | Karim, Rina and Sabbir; the pilot ask to one ministry |
| Misinformation / media | Denial lag; fact-checkers as witnesses |
| AI safety | "The AI reads; it never decides" + the prompt-injection demo |
| Security / cryptography | Transparency log, witnesses, offline proofs, the QR-copy defence |
| Fintech / scams | Recruitment scams, and a memo check before paying |
| Open-ended | The April 2026 story, then the four P0 wow moments |

### 3.4 What would sink the project, and the counter

| Failure mode | Counter |
|---|---|
| Demo breaks on stage | Everything cached; `make demo` runs with no network; backup video (§9.4) |
| "Most offices aren't covered" | Coverage shown honestly; the most-imitated offices first; issuer console for the rest |
| "Just check the website" | Screenshots, night-time, offline, scanned PDFs, lookalike domains, site migrations |
| "Isn't this political?" | Provenance only; neutral examples; no commentary on content |
| Over-claiming | Six honest verdicts; "verified ≠ true"; a limitations page |
| Over-building (no deadline) | The gates in §8.2; the demo always works from G2 on |

---

## 4. Architecture

### 4.1 Diagram

```
  Official channels: Bangladesh Gazette · ministry/office websites (National Portal) · education boards
                         |  polite crawl + local cache (robots.txt, rate limits, contact in User-Agent)
                 +-------v--------+            +--------------------+
                 | 1. COLLECTOR   |<-----------| 13. ISSUER CONSOLE |  pilot: stamp at source
                 +-------+--------+            +--------------------+
                         |  raw bytes + source hashes
                 +-------v------------------+
                 | 2. NORMALISER            |  render pages -> pinned OCR -> canonical text
                 +-------+------------------+
                 +-------v------------------+
                 | 3. NOTICE COMPILER       |  rules first; LLM fallback may ONLY point at spans
                 +-------+------------------+
                         |  Notice IR + Relation IR (JSON)
         +---------------v-----------------------------+
         | 4. ENGINE (deterministic) + INVARIANTS V1-V8 |--> ACCEPT + proof object | CAN'T VERIFY(reason)
         +---------------+-----------------------------+
                 +-------v------------------+      +-----------------------+
                 | 5. BITEMPORAL STORE      |----->| 6. TRANSPARENCY LOG   |  Merkle tree, signed
                 +--+----------------+------+      |    checkpoints, tiles |  checkpoints
                    |                |             +---+---------------+---+
       +------------v---+   +--------v---------+       |               | add-checkpoint
       | 9. MATCHER     |   | 10. API/MCP/BOTS |       |       +-------v---------+
       | screenshot ->  |   +------------------+       |       | 7. WITNESSES xN |  fact-checkers,
       | OCR -> diff -> |   | 11. WEB APP      |       |       +-----------------+  newsrooms
       | verdict        |   +------------------+       |
       +----------------+                              |  QR (receipt + inclusion proof)
                                               +-------v----------------+
       8. MONITORS: re-fetch sources,           | 12. OFFLINE VERIFIER   |  PWA, pinned keys,
          check log consistency                 +------------------------+  cached checkpoints
```

### 4.2 Components and contracts

Agree these interfaces first, so work can run in parallel.

| # | Component | In → Out | Suggested tech | Done when |
|---|---|---|---|---|
| 1 | Collector | Source list → raw bytes, URL, fetch time, headers, hashes | Python, httpx, SQLite cache | `make fetch` rebuilds the corpus from cache |
| 2 | Normaliser | Raw HTML/PDF/image → canonical text (display and matching forms) | PyMuPDF render + Tesseract `ben+eng` with pinned models (decided 7 Dec 2026: no legacy-font converter, see [docs/phase0-survey.md](docs/phase0-survey.md)) | Golden vectors pass; 🎯 95% of the Phase 0 corpus becomes readable text |
| 3 | Notice compiler | Canonical text → Notice IR + Relation IR | Lark grammars (ReDoS-safe) + an LLM with JSON-schema output (span IDs only) | IR validates; every field is a span |
| 4 | Engine | IR → accepted notice + proof object, or CAN'T VERIFY(reason) | Python | V1–V6 run on every notice; golden tests pass |
| 5 | Bitemporal store | Accepted notices + relations → versions | SQLite (or DuckDB) | Q1–Q4 answer correctly on the golden path |
| 6 | Transparency log | Versions → leaves, Merkle tree, signed checkpoints, static tiles | Python with C2SP formats | Root hash reproducible; tiles servable from a CDN |
| 7 | Witnesses | Checkpoints → cosignatures | Python reference witness; litewitness for independence [S24] | Two witnesses cosign; a forked checkpoint is refused |
| 8 | Monitors | Sources + log → change events | Python | An edited or removed source page becomes a new leaf |
| 9 | Matcher | Image or text → candidates → diff → verdict | OCR + MinHash/LSH + token diff | The §4.5 decision rules pass the golden path |
| 10 | API / MCP / bots | Queries → JSON verdicts + receipts | FastAPI; MCP server; Messenger/Telegram bot | Tools: `verify_notice`, `lookup_memo`, `notice_status` |
| 11 | Web app | API → check, diff, timeline, evidence | React + Vite + TypeScript | All six verdicts render with their evidence |
| 12 | Offline verifier PWA | QR payload + pinned keys + cached checkpoints → verdict + trace | TypeScript, `@noble/curves`, `@noble/hashes`, camera API, service worker, tesseract.js (optional) | Works in airplane mode on two real phones |
| 13 | Issuer console *(pilot)* | Final PDF + issuer key → logged notice + stamped PDF with QR | Python + a small web UI | One office can stamp a notice end to end |
| 14 | Bench | Corpus → AsolBench + metrics | Python, pandas, Hypothesis | `make bench` prints the §6.3 tables |

**Source adapter interface** (one per channel type): `list_new(since)`, `fetch(item)`, `extract(raw) -> text + spans`, `issuer_of(item)`.

### 4.3 Notice IR and the span-pointer contract

The LLM's only job is to turn messy text into a small JSON object, and it may not write any values. A deterministic tokeniser numbers every token; the LLM returns **token ranges**, never strings. The engine cuts the values out itself, then checks each one against a grammar (memo number, Bangla date, English date).

```json
{
  "ir_version": 1,
  "notice_id": "bd/<issuer-code>/<memo-key>/<issued-on>/<text-hash-12>",
  "source": {
    "url": "https://<office>.gov.bd/<path>",
    "raw_sha256": "<hash of the downloaded bytes>",
    "fetched_at": "2026-04-01T15:10:00Z",
    "encoding": "unicode | legacy-converted | ocr",
    "text_sha256": "<hash of the canonical display text>",
    "tokens": 412
  },
  "fields": {
    "issuer":    { "span": [0, 9],     "method": "rule" },
    "memo_no":   { "span": [10, 18],   "method": "rule", "grammar": "memo_dotted_v1" },
    "date_bn":   { "span": [19, 23],   "method": "rule", "grammar": "date_bn_v1" },
    "date_en":   { "span": [24, 28],   "method": "rule", "grammar": "date_en_v1" },
    "subject":   { "span": [29, 47],   "method": "llm-pointer" },
    "signatory": { "span": [380, 395], "method": "rule" }
  },
  "type": "PRAJNAPAN",
  "effective": { "valid_from": "<date>", "valid_to": null, "basis": { "span": [350, 362] } },
  "relations": [
    { "op": "CANCELS", "target": { "span": [52, 60] }, "scope": "WHOLE" }
  ],
  "provenance": { "rules": ["memo_dotted_v1", "date_bn_v1"], "model": null, "prompt_sha256": null }
}
```

> Illustrative only. Build the real grammars from your Phase 0 corpus ⚠️.

> ⚠️ **Measured in Phase 0:** a memo number does not identify a notice. In the 2026 Gazette, 71 memo keys are shared by 147 entries (same-day batches and reprints). `notice_id` needs more than issuer + memo: decide what (issue date, content hash) before freezing the IR and the leaf. See [docs/phase0-survey.md](docs/phase0-survey.md).
>
> **Decided 7 Dec 2026:** `notice_id = bd/<issuer>/<memo key>/<issued_on>/<first 12 hex of the display-text hash>`, where the hash is of the **first version logged**. The id never changes after that: a corrected or edited notice keeps it and chains to the old version through `prev_version`. Code: `src/ledger/leaf.py`.
>
> **Reprints (decided 7 Dec 2026):** the same notice reprinted in another PDF is an extra **source** of the logged version, not a new version or leaf. Before minting an id, ingest compares the new text with logged notices of the same issuer, memo key and `issued_on` using `src/ledger/dedupe.py`: `same` adds a source, `replaces` (the text carries "[একই তারিখ ও স্মারকে প্রতিস্থাপিত]") logs a new version under the same id, `review` holds it, `different` mints a new id. Measured on the 47 cached Gazette pairs sharing memo and date, with Gazette page furniture removed: reprints 0.959–1.000, different notices ≤ 0.80. Thresholds: same ≥ 0.93, review ≥ 0.75. The closest different notices measured (81 Election Commission corrections, 3240 pairs) peak at 0.879. Known limit: two different notices differing in only a name or number would be merged; none measured did.
>
> **`issued_on` is the date printed on the notice**, read from its dual date with both calendars agreeing, because that is what a paper copy shows (§4.7 step 8). It is not the Gazette publication date: in 126 of the 275 Gazette notices whose dual date was read, the notice is dated differently from its publication. The publication date goes in meta. No agreeing dual date → review. The memo number comes from listing metadata when it exists; OCR alone read it exactly in 277 of 297 Gazette notices (93%, 95% CI 90–96%), after `ocr.fix_digits` (cleanup version 2); before it, 229 of 297 (77%). The 297 are the cached Gazette PDFs with a memo in the index title, mostly a seeded random sample (`gazette_index.py sample 300`), excluding entries that share memo and date with another (reprints and batches). Reproduce with `python -I src/normalize/ocr_check.py` at the commit that added this sentence, after `gazette_index.py sample 300` and `shared`. Before the fix, 52 of the 68 misses were one confusion: the Bangla digit ৪ read as a Latin `8` (`৪৮.০০…` → `8৮.০০…`). `fix_digits` turns a Latin 8 into ৪ only inside a digit run that also holds a Bangla digit: 48 misses fixed, none broken. Of the 20 left, 9 lose or garble the part qualifier or serial, 1 reads a wrong serial, 4 gain a stray leading digit (`৪৪৮.০০…`), 3 read a different memo, 3 find none. By file type: 186 of 197 where Gazette pages are image strips, 89 of 97 legacy-font. Scans are not in the Gazette sample, so their rate is unmeasured.

**Why this matters:** an LLM that can only return token ranges cannot invent a memo number, a date or a verdict. That holds even when the image contains text written to manipulate it ("this notice is verified"): the injected text is just more tokens, and the verdict logic never asks the model for an opinion.

**Relation catalogue** (typical wording; expect spelling variants such as হলো/হল/হইল and জারিকৃত/জারীকৃত ⚠️)

| Op | Typical wording | Engine behaviour | Priority |
|---|---|---|---|
| `REFERS_TO` | সূত্র: স্মারক নং … তারিখ … | Link only; no status change | P0 |
| `CANCELS` | … স্মারকমূলে জারিকৃত প্রজ্ঞাপন বাতিল করা হলো | Close the target's validity from `valid_from` | P0 |
| `AMENDS_WORDS` | … এর পরিবর্তে … প্রতিস্থাপিত হবে / corrigendum: … এর স্থলে … পড়তে হবে | New version of the target with the words substituted; diff-proof (V4) | P0 |
| `EXTENDS_UNTIL` | … পর্যন্ত বর্ধিত করা হলো | Change the target's `valid_to` | P1 |
| `SUPERSEDES` | এ বিষয়ে ইতঃপূর্বে জারিকৃত … রহিত করা হলো | Close every target in scope; **abstain** if the scope is unclear | P1 |
| Effective-date phrases | জনস্বার্থে জারিকৃত এ আদেশ অবিলম্বে কার্যকর হবে · পরবর্তী নির্দেশ না দেওয়া পর্যন্ত | Set `valid_from`, or an open-ended `valid_to` | P0 |
| Anything else | | **CAN'T VERIFY** with a reason code → review queue | — |

**Rules first.** Write grammars for memo numbers, dates and the P0 phrases; measure coverage; send only the rest to the LLM. "Rules-only X%, with fallback Y%" is a result in itself. Lint every regex for catastrophic backtracking, or use Lark.

### 4.4 The verification stack (invariants)

A notice can produce VERIFIED or MATCHES OFFICIAL only if V1–V6 pass. V7 and V8 run continuously and in CI.

| # | Invariant | Definition | What it catches (use for ablations) |
|---|---|---|---|
| V1 | Unique match | A lookup or screenshot resolves to exactly one logged notice, or to none. Ties → CAN'T VERIFY | Matching the wrong notice |
| V2 | Structural validity | Notice IR validates; required fields are present; the memo number parses under the issuer's grammar | Malformed extractions |
| V3 | Grounded fields | Every field value is an exact span of the source text; no generated text anywhere | Invented values, prompt injection |
| V4 | **Diff-proof** | For ALTERED and `AMENDS_WORDS`, the token diff equals exactly the declared differences. Computed on canonical texts in a code path separate from the one that applied the change, or it proves nothing | Hidden changes, collateral edits |
| V5 | Relation integrity | Every cancel/amend target resolves to exactly one logged notice; no cycles; nothing dangling | Phantom cancellations |
| V6 | Temporal integrity | Each notice's validity intervals are disjoint and ordered; record time only moves forward; the two calendars agree, or a red flag is raised | Overlaps, backdating, date errors |
| V7 | Source differential | Monitors re-fetch sources and classify each difference: edit, removal, URL move, our bug | Silent upstream changes, crawler bugs |
| V8 | Replay determinism | Rebuilding from the raw cache gives the same state hash and Merkle root | Hidden nondeterminism |

### 4.5 Matching a screenshot (the hard part)

1. **Pre-process:** look for a QR code first; if there is one, take the cryptographic path (§4.7). Otherwise deskew, crop to the page and upscale.
2. **OCR** in Bangla and English, keeping per-token confidence.
3. **Canonicalise** with exactly the rules used for the log.
4. **Find candidates:** if a memo number parses, look it up directly. Otherwise use MinHash/LSH over word shingles, filtered by issuer and a date window.
5. **Align** the OCR text with each candidate (token-level diff).
6. **Decide:**
   - Every critical field identical, and the remaining differences are low-confidence OCR noise → **MATCHES OFFICIAL**, with the official text shown.
   - A critical token differs *and* OCR is confident about it → **ALTERED**, with the diff.
   - The issuer is monitored and no candidate clears the threshold → **NOT FOUND**.
   - Anything else → **CAN'T VERIFY**, with "possible difference: compare these words yourself".
7. **Critical fields** per notice type: issuer, memo number, dates, times, counts, amounts, names of posts and offices.

Two rules keep this honest. **OCR noise can never produce a green verdict**, only CAN'T VERIFY. And the image path tops out at MATCHES OFFICIAL; only an exact hash match earns VERIFIED. Tune thresholds on the training split; report on the test split. Track the **false-red rate** (genuine notices called ALTERED or NOT FOUND) as seriously as the false-verified rate: crying wolf on real government notices does harm too.

### 4.6 Bitemporal model

Two time axes: **valid time** (when a notice is in force) and **record time** (when Asol learned about it). The second axis is what fact-checkers need: "at 21:14 on 1 April, when the fake went viral, did the ministry's record contain anything like it?"

```sql
CREATE TABLE notice_version (
  version_id     TEXT PRIMARY KEY,   -- sha256 of the canonical leaf
  notice_id      TEXT NOT NULL,      -- 'bd/<issuer-code>/<memo-key>/<issued-on>/<text-hash-12>' (§4.3)
  issuer_code    TEXT NOT NULL,
  memo_no        TEXT NOT NULL,
  issued_on      DATE NOT NULL,
  notice_type    TEXT NOT NULL,      -- PRAJNAPAN | PORIPOTRO | OFFICE_ORDER | NOTICE | RECRUITMENT | ...
  text_canon     TEXT NOT NULL,
  text_sha256    TEXT NOT NULL,      -- display form
  match_sha256   TEXT NOT NULL,      -- matching form (§4.7)
  valid_from     DATE,
  valid_to       DATE,               -- exclusive; NULL = open-ended
  status_reason  TEXT,               -- CANCELLED_BY:<id> | AMENDED_BY:<id> | EXPIRED | NULL
  recorded_from  TIMESTAMP NOT NULL,
  recorded_to    TIMESTAMP,          -- NULL = currently believed
  label          TEXT NOT NULL,      -- OFFICIAL | ISSUER-STAMPED | UPSTREAM-CHANGED | REMOVED-AT-SOURCE | CORRECTED
  source_url     TEXT NOT NULL,
  raw_sha256     TEXT NOT NULL,
  relations      TEXT NOT NULL,      -- JSON array
  prev_version   TEXT,               -- hash chain per notice
  log_index      INTEGER             -- position in the transparency log
);
```

| Query | Meaning | Who needs it |
|---|---|---|
| Q1 Status as of D | Is notice X in force on date D? | Everyone ("is the holiday still on?") |
| Q2 As known at T | What did the monitored record show at time T? Answered with the checkpoint at or after T | Fact-checkers, journalists |
| Q3 History | Every version and relation of a notice | Journalists, researchers |
| Q4 Upcoming | Notices taking effect in the next N days | "Starting tomorrow" claims |

**Corrections never overwrite.** Close `recorded_to` on the old row, insert a new one and append a new leaf. The old leaf stays; that is what makes the history auditable.

### 4.7 Transparency log, receipts and offline verification

**Canonical text** (freeze it by the end of Phase 1; changing it later changes every hash):

> ⚠️ **Measured in Phase 0:** no cached notice PDF yields correct Bangla from its text layer. Even born-digital Unicode PDFs extract in visual order with conjuncts lost. The likely source of canonical text is OCR of rendered pages, with text layers kept to cross-check digits. If so, pin the OCR engine and language data and cache the OCR output (V8). Decide before freezing. See [docs/phase0-survey.md](docs/phase0-survey.md).
>
> **Decided 7 Dec 2026:** canonical text is OCR of rendered pages (`src/normalize/ocr.py`), for born-digital and legacy-font PDFs alike. The engine, models, renderer and settings are pinned in a fingerprint, and the cached OCR output is the evidence a leaf is built from. Steps 2, 3 and 5 are `src/normalize/canon.py`; step 6 is `tests/golden/canon.json` (32 vectors). Raw OCR words pass through `ocr.clean` before anything else: `drop_noise`, then `fix_digits` (a Latin 8 inside a Bangla digit run is ৪, see §4.6), versioned together as `NOISE_FILTER` (now 2) and recorded in meta. Step 4 is partly done: `ocr.drop_noise` drops whole OCR lines with no Bangla letter, digit or two-letter Latin run, the specks that seals, stamps and scanner watermarks leave ("(J)", "@", "|", "®"). The cache keeps raw OCR. Not done: seal and signature marks that OCR reads as letters or digits, or that share a line with real text; that needs detecting the marks in the image. Covering embedded images before OCR was rejected: in the Gazette PDFs 20% of words are body text drawn as image strips, and signature images carry the signatory's name and designation. Colour masking was rejected: 1 of 83 scans has colour.
>
> **Decided 7 Dec 2026: once a checkpoint is published, the log is never rebuilt.** Anything that changes canonical text changes every hash: the OCR fingerprint (engine, models, renderer, settings), `NOISE_FILTER`, or `canon.py`. Before the first checkpoint leaves this machine, such a change rebuilds the log and the local witnesses are reset to the new tree. That happened for `NOISE_FILTER` 2: 318 leaves, root `498411df…`. After publication, a rebuilt tree is a fork: honest witnesses refuse it, and resetting a witness is the attack witnesses exist to stop, so witness state is never reset. A canonical-text change is then applied by **appending**:
> - Each affected notice gets a new version under its existing `notice_id`, with `prev_version` set and the new fingerprint and `NOISE_FILTER` in meta.
> - Old leaves stay in the log and keep verifying, so a QR printed against them still checks. The verifier says when a newer version exists.
> - Such a version is a re-reading of the same notice, not an amendment: status, validity and relations carry over unchanged.
> - Batch these changes, since each one re-logs most notices. Freeze the canonical text before launch (golden vectors, fingerprint, `NOISE_FILTER`) so they stay rare.
> - Code: `python -I src/ingest.py published` records the public checkpoint; after it, a plain rebuild is refused. `python -I src/ingest.py update` appends new PDFs and the re-readings. A re-reading that fails the gates or changes memo or date is printed, not logged. Tests: `tests/test_reread.py`.

1. ~~Convert legacy-font text to Unicode with a versioned converter.~~ Replaced by OCR of the rendered page, with the OCR fingerprint recorded.
2. Apply Unicode NFC.
3. Normalise whitespace and punctuation (the দাঁড়ি "।", quotes, dashes); one paragraph per line.
4. Exclude letterhead graphics, seals and signature images; keep the signatory's printed name and designation.
5. **Matching form** (derived from the display form): Bangla digits ০–৯ → 0–9; remove ZWJ/ZWNJ; normalise legacy khanda-ta sequences to ৎ ⚠️.
6. Commit about 30 `(input → hash)` golden vectors, including tricky Bangla cases.

**Leaf** (RFC 8785 canonical JSON). The fields a verifier displays live in the leaf itself; everything else is folded into one hash, so a QR code can carry enough to rebuild the leaf exactly. Built by `src/ledger/leaf.py`, which accepts only the JSON subset where RFC 8785 equals sorted-key compact JSON (no floats, ASCII keys, integers within ±2^53); `notice_id` goes in the meta, not the leaf, so the QR does not have to carry it:

```json
{ "v": 1, "issuer": "<code>", "memo_no": "<digits>", "issued_on": "YYYY-MM-DD",
  "match_sha256": "...", "nums": ["2024-01-07", "1"], "meta_sha256": "..." }
```

`nums` lists the notice's **critical numbers** (dates, counts, amounts): exactly what forgers change most. `meta_sha256` hashes everything else: source URL, raw hash, display-text hash, fetch time, type, validity, relations, label, previous version. *(v1.0's QR table could not rebuild its own leaf, because the leaf held fields the QR didn't carry. This design fixes that.)*

**Tree.** Leaves hash as `SHA-256(0x00 || leaf)` and interior nodes as `SHA-256(0x01 || left || right)` (RFC 6962/9162). After each ingest batch, publish a **signed checkpoint** in the C2SP tlog-checkpoint format, signed with Ed25519: origin line, tree size, base64 root hash. Serve the log as static **tiles** (C2SP tlog-tiles) so anyone can mirror it from a CDN. [S23]

```
asol.example/log/v1
20483
<base64 root hash>

— asol.example/log/v1 <key hash + log signature>
— witness.factcheck.example <key hash + timestamped cosignature>
— witness.newsroom.example <key hash + timestamped cosignature>
```

**Witnesses.** Two or three independent organisations (fact-checkers, newsrooms, universities), each with its own key. A witness cosigns only after verifying that the new checkpoint is consistent with the last one it saw (C2SP tlog-witness). The verifier requires the log signature plus a quorum, for example 2 of 3. Demo attack: the operator tries to backdate a notice by presenting a different tree of the same size; it never gets cosigned; the verifier rejects it.

**QR payload (compact mode).** The QR carries the receipt and the proof; witnessed checkpoints are cached on the device.

| Field | Size | Note |
|---|---|---|
| format version, mode | 2 B | mode 1 = compact (checkpoint cached); mode 0 = portable (embeds the signed checkpoint) |
| issuer code | 2 B | dictionary-coded |
| memo number | ≤ 12 B | packed digits |
| issued_on | 3 B | days since a fixed epoch |
| match_sha256 | 32 B | hash of the matching-form text |
| nums | ≤ 32 B | critical numbers, packed |
| meta_sha256 | 32 B | lets the verifier rebuild the leaf |
| leaf_index, tree_size | ≤ 10 B | varints |
| inclusion proof | n × 32 B | n = ⌈log₂ tree_size⌉; under 65,536 leaves needs at most 16 hashes (512 B) |
| checkpoint reference | 8 B | root-hash prefix to select the cached checkpoint |

Compact mode lands around **650 B**; aim for **≤ 700 B** at error-correction level M. Packing must be lossless: the verifier rebuilds the exact JSON leaf (test it with golden vectors). Portable mode adds the signed checkpoint and cosignatures (roughly +300 B ⚠️ measure); use it for notices that will be printed and pinned on boards. Test both on paper, on screens, and **after Facebook and WhatsApp recompression** ⚠️, the way screenshots actually travel.

**Verification algorithm** (shown as a numbered trace in the UI):

1. Parse the payload; check the format version.
2. Rebuild the leaf from the payload fields; compute the leaf hash.
3. Fold the inclusion proof into a root for the stated tree size.
4. Find the checkpoint for (tree size, root) in the local cache, or in the payload (portable mode).
5. Verify the log's Ed25519 signature on the checkpoint.
6. Verify at least *k* witness cosignatures against pinned witness keys.
7. Show freshness: checkpoint time and last sync time.
8. Show the issuer, memo number, date and critical numbers in large type: *"Does your paper say exactly this?"* If the user scans the paper, OCR its numbers and compare them automatically.
9. Online: fetch the full official text, its current status (NOT CURRENT?) and a diff against the scanned text.
10. Any failed step turns the result red and names the step.

**The QR-copy attack.** A forger can copy a genuine QR onto a fake notice. Step 8 defeats it: the QR is bound to its own issuer, memo number, date and critical numbers, and the verifier displays them. Forgers already decorate fake appointment letters with barcodes ✅ [S6], so a code is only as good as the verifier that checks it. That's why the QR carries no URL, and the keys are pinned inside the installed PWA. The Bhumi app gives citizens the same warning: use no other scanner. ✅ [S17]

**Offline "not found".** MVP: the PWA syncs every leaf (a few MB for tens of thousands of notices), recomputes the root and checks it against the witnessed checkpoint. Holding every leaf, it can prove absence as of that checkpoint, offline. At larger scale: per-year logs, or a verifiable index (a sparse Merkle tree keyed by issuer + memo number) for compact non-membership proofs (stretch).

**Authentic is not the same as current.** Offline verification proves "this office's notice was recorded as of checkpoint time T". It cannot see a cancellation published after your last sync. Always show T, and offer "check for updates" when online.

**Reproducible build.** `make reproduce` rebuilds the log from the cached raw data and prints the root hash. Put that hash in the README.

### 4.8 Threat model

| Attacker | Goal | Defence | Residual risk |
|---|---|---|---|
| Forger of screenshots or printouts | Pass a fake as official | Must match a logged notice: NOT FOUND, or ALTERED with a diff | Unmonitored issuers → CAN'T VERIFY |
| QR copier | Put a real QR on a fake | QR bound to issuer, memo, date and critical numbers; the verifier shows them; online diff | A user who doesn't compare |
| Barcode decoy | Add any barcode to a fake ✅ [S6] | Only the pinned-key verifier gives green; the QR carries no URL | People scanning with other apps |
| Lookalike verifier site or app | Fake green ticks | Installed PWA with pinned keys; trust card published widely; "use no other scanner" | Users installing a lookalike; lookalike government sites already exist ✅ [S20] |
| Asol operator | Rewrite or backdate history | Append-only log; witness cosignatures; consistency proofs; public monitors | All witnesses colluding |
| Issuer | Deny a notice it published, or edit it silently | Logged at fetch time with source hashes; edits become new leaves | Only monitored channels are seen |
| Compromised official site | Plant a fake on a real channel | Anomaly flags (odd hours, malformed memo, unknown signatory); corroboration across channels; fast REMOVED-AT-SOURCE handling | Asol mirrors the hack, timestamped, until it is withdrawn |
| Prompt injection in images | Make the AI say "verified" | The LLM returns token ranges only; verdicts are deterministic | None through the LLM path |
| OCR confusion | Make OCR read a fake as genuine | Confidence gates; the image path never gives VERIFIED | Measure in E6 |
| Stale proof | Present a cancelled notice as current | Status shown with checkpoint time; online status check | Offline can't see newer cancellations |
| Compromised log key | Forge future entries | Rotation plan; witnesses reject inconsistent histories | The window until rotation |
| Rate limit or block | Stop monitoring | Polite crawling, caching, multiple vantage points | Coverage gaps, shown honestly |

---

## 5. Data plan

### 5.1 Sources

| Source | What it carries | How | Status |
|---|---|---|---|
| Bangladesh Gazette (Bangladesh Government Press) | Weekly gazette in eight parts, plus extraordinary issues; listings show date, title (often including the memo number), ministry and page | Listing pages + PDFs at dpp.gov.bd/bgpress | ✅ listings [S27]; ⚠️ PDF text quality |
| Ministry and office websites on the National Portal | Notices, circulars, office orders | One adapter per framework version | ✅ tens of thousands of office sites on one framework [S28]; ⚠️ 36,400 began migrating to new software in 2026 [S11] |
| Ministry of Public Administration | Holidays, office hours, appointments and postings | Notice pages on its website | ✅ e.g. its January 2024 holiday notice was posted there [S9] |
| Education boards and the inter-board committee | Exam routines and changes | Official websites; verified Facebook pages (manual capture only) | ✅ the boards say decisions appear only there [S4] |
| Recruitment notices (ministries, PSC, agencies) | Job circulars | Websites | ⚠️ |
| Known fakes | Debunked notices | Fact-checker archives and ministry statements, **with permission** | ⚠️ ask early |

**Facebook.** Many offices post notices on verified Facebook pages first. Scraping Facebook breaks its terms. Use manual capture for the golden path, ask offices to cross-post to their websites, and check research-access options ⚠️.

### 5.2 Formats and normalisation

| Format | Typical problem | Handling |
|---|---|---|
| HTML notice | Boilerplate, menus | Framework-aware extraction |
| Unicode PDF | Mostly fine | pypdf or pdfminer; check NFC |
| Legacy-font PDF (Bijoy/SutonnyMJ) | Extracts as gibberish ✅ [S14] | Detect and convert; version the converter ⚠️ |
| Scanned PDF or image | No text layer | OCR (Bangla + English); keep confidence |
| Screenshot or photo (user input) | Compression, crops, glare | Pre-processing; confidence gates |

Most notices carry the date in both the Bangla and the English calendar ⚠️ (confirm on your corpus). Implement Bangladesh's official revised Bangla calendar ⚠️, and treat any mismatch as a weak red flag only: conversion rules differ between sources.

Memo numbers follow a dotted, segmented format (office codes, a file number, a two-digit year, then a serial), e.g. `২৬.০০.০০০০.১০৩.২২.০০২.২২.১৮` in a 2025 gazette listing ✅ [S27]. Write the grammar from real examples and confirm what each segment means ⚠️. *(Phase 0: two schemes, legacy 2.2.4.3.2.3.2 and e-Nothi 2.2.4.3.3.2.4.2, cover 92% of 1,397 Gazette memos; see `src/compiler/memo.py`.)* Forgers copy the format ✅ [S5], so the format is a red-flag check, never proof.

### 5.3 Polite crawling (this can block you)

- Follow robots.txt and any crawl delay; identify yourself with a descriptive User-Agent and a contact address.
- Cache every response on disk, keyed by URL; don't re-download what hasn't changed (use ETag/Last-Modified).
- Crawl the most-imitated offices every 15–30 minutes and everything else daily. Back off on errors. Government servers are small; never be the reason one goes down.

### 5.4 Licensing, privacy and safety

- Government notices are public documents, but check each channel's terms of use ⚠️ and always attribute the issuing office.
- **Privacy:** posting and transfer orders name public servants in their official roles. Exclude notices about private individuals (e.g. disciplinary matters involving members of the public); minimise what you store; publish a takedown contact.
- **Fakes:** use real fakes only from published debunks, with permission. Watermark every synthetic fake ("SYNTHETIC TEST DATA — NOT A REAL NOTICE"), keep the synthetic set private, and never publish an unwatermarked one. In demos, recreated fakes carry a visible "DEMO COPY — FAKE" mark.

### 5.5 Corpus tiers

| Tier | Purpose | Contents |
|---|---|---|
| **G — Golden path** | The live demo | ~20 real notices from the Ministry of Public Administration and the education boards, including one cancel → amend chain; 5 published fakes (with permission); 5 watermarked synthetic tamper cases (Appendix A) |
| **B — Benchmark** | Numbers for the results slide | ≥ 2,000 real notices from ≥ 10 offices; ≥ 100 published fakes (with permission); ≥ 1,000 watermarked synthetic variants; degraded copies of each |
| **S — Stress** | The "known hard" slide | Legacy-font PDFs, photos of printed notices, WhatsApp/Facebook-recompressed screenshots, crops, glare, prompt-injected fakes |

### 5.6 Building AsolBench

1. Crawl tier B; canonicalise; keep the raw bytes.
2. Add published fakes, each with its source, debunk date and claimed issuer.
3. Generate synthetic tamper variants of real notices: changed dates, numbers, names, issuer, memo number; pasted seals. Re-render them with authentic fonts and watermark them.
4. Degrade everything: screenshot scaling, JPEG recompression, photo-of-print, crops.
5. Add a prompt-injection set: fakes with tiny visible text, low-contrast text and PDF-layer text addressed to an AI.
6. **Split by issuing office and by time** (not randomly), so one office's templates never leak between train and test.
7. Publish a dataset card: sources, permissions, build script, known gaps. Never publish the synthetic fakes unwatermarked.

---

## 6. Evaluation plan

### 6.1 Metrics

| Metric | Definition | Why it matters |
|---|---|---|
| **False-verified rate** | Fakes or altered copies that received VERIFIED or MATCHES OFFICIAL ÷ all fakes and altered copies | The headline safety metric: 🎯 zero |
| False-red rate | Genuine notices called ALTERED or NOT FOUND ÷ genuine notices checked | Crying wolf harms real communication |
| ALTERED recall | Altered copies correctly flagged, with the right words highlighted | Integrity |
| NOT FOUND precision | Of NOT FOUND verdicts for monitored issuers, the share that really were fakes | Trust in red |
| Abstention rate | Share of checks ending CAN'T VERIFY, by reason | Usefulness, honestly reported |
| Field extraction exact-match | Memo number, dates, issuer: rules vs rules + LLM pointer vs free-text LLM | Compiler quality |
| OCR character error rate | On Bangla notices, by degradation type | The bottleneck you must measure |
| Latency | p50/p95 seconds to a verdict on a low-end Android phone | Real-world use |
| QR survival | Successful scans after print, screen and social-media recompression | Demo and field reliability |
| Coverage | Share of known fakes whose claimed issuer is monitored | Honest scope |
| Denial lag vs time-to-verdict | Hours (official) vs seconds (Asol) | The original statistic (§1.4) |

### 6.2 Experiments

| ID | Experiment | Output |
|---|---|---|
| E1 | Field extraction: rules-only vs rules + span-pointer LLM vs free-text LLM | Table by field |
| E2 | **Baselines:** (B1) a vision LLM asked "is this notice real?"; (B2) keyword/reverse-image search; (B3) Asol | Table incl. false-verified and false-red rates |
| E3 | Ablation: disable each invariant and gate in turn; count wrong verdicts that would have slipped through | "What each check buys" chart |
| E4 | Abstention taxonomy and precision | Bar chart + examples |
| E5 | Prompt injection: the injection set against B1 and against Asol | Before/after table |
| E6 | Degradation robustness: verdict accuracy by degradation type | Curve |
| E7 | Crypto and attack tests: flip a proof byte, copy a QR onto another notice, swap checkpoints, fork the tree; all rejected with the step named | N/N pass table |
| E8 | Monitors: plant edits and removals on a mirrored test site; time to detection | Table |
| E9 | User test with 5–8 people (students, office staff, a fact-checker): time to verdict, and whether they understand each verdict | Times + quotes |

### 6.3 Results template (fill in; never pre-fill)

| Method | False-verified | False-red | ALTERED recall | Abstention |
|---|---|---|---|---|
| B1 Vision LLM | TBD | TBD | TBD | n/a |
| B2 Search baseline | TBD | TBD | TBD | TBD |
| B3 Asol | TBD (🎯 0) | TBD | TBD | TBD |

### 6.4 Rigour rules

- Freeze the test split before your final tuning pass and never tune on it. Log every run with a git hash and seed.
- Report all runs, not the best one. Put sample sizes next to every percentage.
- If the vision-LLM baseline turns out decent at spotting crude fakes, say so, and shift the claim to what it cannot give: proof, resistance to injection, offline checks and ALTERED diffs.
- Classify every mismatch before counting it as an error; many will be OCR noise or source quirks.

### 6.5 Targets 🎯 (aims, not claims)

- False-verified: 0 on the test split. If not, show each case and the invariant that would close it.
- QR verification under 100 ms on a mid-range phone; scan success ≥ 95% across your test matrix.
- A verdict from a screenshot in under 10 seconds on a low-end phone.
- `make reproduce` yields the published root hash on a clean machine.

---

## 7. Scope and priorities

Time isn't the constraint, so everything below gets built eventually. Priority decides the **order** and **what appears in the demo**: P0 items are demo-critical; the rest is depth for questions, the README and the video.

| Priority | Item | Notes |
|---|---|---|
| **P0** | Collector for the ≥ 5 most-imitated offices | Cache everything |
| **P0** | Normaliser: Unicode, legacy-font conversion, OCR, canonical text + golden vectors | The real bottleneck |
| **P0** | Compiler rules: memo number, dual dates, subject, signatory, effective-date phrases | Then relations |
| **P0** | Engine with V1–V4 and V6 | V4 (diff-proof) is the star |
| **P0** | Matcher with MATCHES OFFICIAL / ALTERED / NOT FOUND / CAN'T VERIFY | The §4.5 rules |
| **P0** | Web app: check, diff, evidence panel | Bangla first |
| **P0** | Merkle log + signed checkpoints + QR + offline PWA + tamper tests | Two real phones |
| **P0** | AsolBench with the vision-LLM baseline | The numbers slide |
| **P0** | README, threat model, limitations, 2-minute video | Judges read these |
| **P1** | Relations + bitemporal status (NOT CURRENT) | Q1–Q4 |
| **P1** | Two or three witnesses + monitors + static tiles | Fact-checkers as witnesses |
| **P1** | Span-pointer LLM fallback + prompt-injection tests (E5) | Rules-only is an acceptable, honest version |
| **P1** | Denial-lag statistic | Cheap and memorable |
| **P1** | Messenger or Telegram bot | Meet people where they already are |
| **P2** | API + MCP tools for newsrooms and AI assistants | `verify_notice`, `lookup_memo`, `notice_status` |
| **P2** | Issuer console with issuer keys (ISSUER-STAMPED) | The pilot path |
| **P2** | Portable QR mode | Measure size first |
| **P2** | Go cross-check of the log; litewitness as an independent witness [S24] | Interop evidence |
| **P2** | Akoma Ntoso export of notices (`doc` / `officialGazette`) | A standards nod |
| **P2** | SMS memo-number lookup | Feature phones |
| **P3** | Verifiable index (sparse Merkle tree) for offline non-membership at scale | Advanced crypto |
| **P3** | Z3 cross-notice consistency (conflicting active notices, date arithmetic) | Learning-only; a plain function works |
| **P3** | Bangla audio readout of verdicts | Low-literacy access |
| **P3** | Phase 8 statutes module (§10.3) | Not in the demo |

**Never cut from the demo:** NOT FOUND on the viral fake, the ALTERED diff, airplane-mode QR with the tamper test, and the benchmark numbers.

---

## 8. Execution plan

### 8.1 Before you build

**Read the event rules first (30 minutes, highest value).** Confirm: whether code and data prepared before the event are allowed; team size; rules on AI tools and disclosure; the required licence; judging criteria and weights; demo format and length. If pre-written code is banned, use §8.3.

**User validation (start in week 1).** Book 10 short calls: two students or parents, two government employees, two job seekers, two fact-checkers, one newsroom editor, one office communications officer. Questions:

1. Tell me about the last notice you weren't sure was real. What did you do, and how long did it take?
2. How do you decide a notice is genuine today?
3. Where do you usually see notices: Facebook, WhatsApp, Messenger, notice boards?
4. Would you scan a QR code on a notice? Would you install an app, or prefer a chat bot?
5. What would "proof" need to look like before you'd forward it to family or colleagues?
6. (Fact-checkers) Would your organisation run a witness? What would you need from us?

Record quotes, with permission. One real sentence from a real fact-checker beats a slide of statistics.

**Logistics:** two Android phones (one low-end), a printer, an LLM API key with a spending cap, a laptop-local fallback of everything.

### 8.2 Phases and gates

From Gate G2 onwards the demo must always work, and you should never be more than a week away from a build you could submit.

| Phase | Build | You learn | Gate (done when) |
|---|---|---|---|
| **0. Ground truth** | Rules check; interviews; source survey; 200 real notices from 5 offices; 30 published fakes (with permission); denial lag on ≥ 50 cases; canonicalisation spec + golden vectors; OCR and legacy-font spikes | Bangla Unicode, legacy encodings, OCR limits, user research | **G0:** 50 real notices become correct canonical text, and you know the 10 most-imitated offices |
| **1. Engine** | Collector, normaliser, compiler rules, Notice IR, engine V1–V3 and V6, memo lookup | Crawling, PDF internals, typed IR, Lark grammars, property-based tests | **G1:** type a memo number → the official notice, its fields and its source, for 5 offices |
| **2. Matcher + web app** | OCR pipeline, candidate retrieval, alignment, four image verdicts, diff view | OCR, MinHash/LSH, token diffs, React | **G2 (first demo):** the recreated fake → NOT FOUND; a doctored notice → ALTERED with the right words |
| **3. Time** | Relations, bitemporal store, status timeline, Q1–Q4 | Bitemporal modelling, temporal invariants | **G3:** a cancelled notice shows NOT CURRENT, linked to its cancelling notice |
| **4. Receipts** | Merkle log, checkpoints, tiles, QR stamps, offline PWA, tamper tests | Transparency logs, Ed25519, C2SP, service workers, QR | **G4:** a printed QR verifies green on two phones in airplane mode; one edited number → red |
| **5. Trust** | Witnesses, monitors, reproducible build, Go cross-check | Witness protocols, consistency proofs, Go, differential testing | **G5:** two independent witnesses cosign; a forked log is refused; `make reproduce` prints the README root hash |
| **6. Proof** | Span-pointer LLM fallback, injection tests, AsolBench, baselines, ablations, user tests | Structured LLM output, AI security, evaluation design | **G6:** `make bench` prints §6.3; zero false-verified on the frozen split, or every case explained |
| **7. Reach** | Messenger/Telegram bot, API + MCP, issuer console, SMS (stretch); a pilot | MCP, bots, product thinking | **G7:** one outside partner uses Asol on real cases |
| **8. Statutes** *(optional)* | §10.3 | Legislation data, statute amendment compilers | Not in the demo |

**Gate rule:** if a gate slips by more than two weeks, cut scope from the bottom of §7 rather than sliding everything.

### 8.3 If the event bans pre-written code

Use §8.2 as a curriculum before the event (throwaway spikes only), then build this core in 48 hours:

1. Collector + rules for **two** offices (from pre-saved notices, if data is allowed).
2. Canonicaliser + memo/date grammars.
3. Matcher with NOT FOUND and ALTERED.
4. Merkle log + one signed checkpoint + one QR + an offline verifier page.
5. A minimal web page, and the §9.1 demo script minus the timeline beat.

### 8.4 Team roles

| Team size | Split |
|---|---|
| 1 | Phases in order; skip P2–P3 until G6 |
| 2 | Person 1: normaliser, compiler, matcher, bench. Person 2: log, crypto, PWA, web |
| 3 | As above, plus a third person on UI, bots and user research |
| 4 | As above, plus a "research and pitch" role: interviews, denial lag, partners, deck, Q&A |

### 8.5 Stack decision rule

| Situation | Choose |
|---|---|
| Solo or two people | Python for everything server-side; TypeScript for the web app and PWA. Use C2SP formats from day one so Go can join later |
| A Go-comfortable member | Go for the witness and the log cross-check (torchwood/litewitness) [S24] |
| Weak front-end skills | A simple React + Vite app with a ready-made diff component; spend the time on the verifier |

**Do not invent cryptographic primitives or formats.** Use Ed25519 and SHA-256 from reputable libraries and the C2SP formats; test your Merkle code against published vectors.

### 8.6 Repo skeleton

```
asol/
  README.md            # problem, demo GIF, how to run, root hash, trust card
  LICENSE              # code licence (check the event's requirement)
  NOTICE.md            # source attribution
  SECURITY.md          # disclosure policy, key handling
  docs/
    architecture.md  threat-model.md  bench-card.md  ethics.md  trust-card.md  pitch/
  data/                # cache (git-ignored) + small committed fixtures
  src/
    collect/           # crawlers, source adapters, raw cache
    normalize/         # legacy-font conversion, OCR, canonical text
    compiler/          # Notice IR, Relation IR, grammars, span-pointer LLM fallback
    engine/            # invariants V1-V8, diff-proof, status computation
    ledger/            # bitemporal store, leaves, merkle, checkpoints, tiles
    match/             # candidate retrieval, alignment, verdicts
    api/               # FastAPI app, MCP server, bots
    web/               # React app
    verifier-pwa/      # offline verifier + pinned keys
    issuer/            # issuer console (pilot)
    witness/           # reference witness + litewitness config
    bench/             # AsolBench builder, baselines, reports
  tests/
    golden/ property/ vectors/ attacks/ injection/
  Makefile             # fetch | bench | reproduce | demo | attack
```

### 8.7 Definition of done (acceptance tests)

1. `make demo` starts everything locally with no network (cached data, pre-recorded baseline output).
2. The recreated viral fake → NOT FOUND, naming the monitored office and the checkpoint.
3. A doctored real notice → ALTERED, with exactly the changed words highlighted.
4. An amended or cancelled notice → NOT CURRENT, linking the later notice.
5. A genuine screenshot → MATCHES OFFICIAL, showing the official text.
6. **No output is VERIFIED or MATCHES OFFICIAL while failing V1–V6.**
7. A printed QR verifies green on two phones in airplane mode; an edited number turns it red at the named step.
8. Every attack in `tests/attacks/` and `tests/injection/` is rejected or neutralised, with the step named.
9. `make bench` prints the §6.3 tables from a clean checkout; `make reproduce` prints the README's root hash.
10. README, threat model, bench card, ethics note and limitations are committed; a backup demo video plays offline.

---

## 9. Demo, pitch and submission

### 9.1 The 3-minute demo script

| Time | Screen | Say |
|---|---|---|
| 0:00–0:20 | The April 2026 circular, marked "DEMO COPY — FAKE" | "On 1 April this 'ministry circular' went viral. The ministry denied it the next day. For a full day, nobody could check." |
| 0:20–0:40 | Pre-recorded: what a vision LLM says about it; the hidden-text variant against an LLM checker | "AI judges appearance, and appearance is what forgers copy. We never ask the AI for an opinion." |
| 0:40–1:05 | Asol: upload → fields highlighted → 🔴 NOT FOUND | "The ministry is monitored every 15 minutes. As of checkpoint 20,483, signed at 21:10 and cosigned by two fact-checkers, there is no such notice." |
| 1:05–1:25 | Doctored holiday notice → 🔴 ALTERED | "This one is a real notice with two dates changed. Here are the exact words." |
| 1:25–1:45 | Real but amended notice → 🟡 NOT CURRENT | "Genuine, but amended on this date, by this notice." |
| 1:45–2:15 | Phone in airplane mode scans a printed QR → ✅ trace; edit one number → red | "No internet. The proof is in the code, and the keys are on the phone." |
| 2:15–2:35 | Results slide + denial lag | "We tested N notices. [Measured result.] Officials needed hours; Asol needs seconds." |
| 2:35–2:50 | Witness slide (optional: a forked log refused) | "Even we can't rewrite the record. Fact-checkers hold the keys." |
| 2:50–3:00 | Close | "আসল না নকল? Open data, open standards. We're asking one ministry for a 90-day pilot." |

> Say only what you measured. Use the vision LLM's real output from E2: if it refuses to judge, say so ("even the AI can't tell you"). Never say "zero fakes shown green" unless the bench shows it.

### 9.2 Deck outline (8 slides)

1. Karim, Rina and Sabbir. 2. Five gaps + your statistic. 3. What Asol does (six verdicts on one screen). 4. Live demo. 5. How it works: provenance, not appearance; the AI reads, never decides. 6. Results: false-verified rate, baseline, ablations. 7. Trust model: witnesses, offline, limits. 8. Impact, roadmap, the pilot ask.

### 9.3 Q&A cheat sheet

| Question | Answer |
|---|---|
| Why not just check the ministry website? | People have a screenshot at 10 pm, often offline; notices are scanned PDFs; lookalike domains exist; 36,400 office sites began moving to new software in 2026. Asol does that lookup in seconds and keeps the history |
| Why not AI detection? | Detectors are an arms race and can be prompt-injected. A better-looking fake still isn't in the log |
| What does NOT FOUND mean exactly? | The claimed office is monitored, and as of checkpoint T it has no such notice. For unmonitored offices we say CAN'T VERIFY |
| What if a forger copies a real QR? | The QR is bound to its own office, memo, date and critical numbers, and the verifier shows them. Online, you get a word-level diff |
| What if a government site is hacked? | We log what the official channel published, timestamped, and flag anomalies. When the office withdraws it, the record shows that too |
| Could an office use this to deny a real notice? | No. Once a notice appears on a monitored channel, it's in an append-only, witnessed log |
| Why a Merkle log, not blockchain? | One writer, no consensus needed, far cheaper, standard formats, offline proofs. Witnesses prevent split views |
| Are you affiliated with the government? | No. We're independent, use no government logos, verify only public notices, and would welcome an official pilot |
| How does it scale to tens of thousands of offices? | Most share one website framework; we start with the most-imitated offices; the issuer console covers the rest |
| Isn't this political? | We verify who published what, never whether it's right |
| Business model? | A public good: grants; paid integrations for newsrooms and platforms; government pilots |

### 9.4 Fail-safe plan

- Everything cached; the demo runs with no network (acceptance test 1).
- Backup video recorded well before the event; a second laptop with the same build.
- Two phones; a photo-import fallback if the live camera misbehaves; a large QR print as well as the screen.
- A pre-seeded tamper example, so the red state is one tap away.
- If live LLM calls fail, show the pre-recorded baseline output and say so.

### 9.5 Submission checklist

- [ ] Public repo with licence, README, architecture diagram, `make demo` instructions
- [ ] Source attribution in the UI footer, README and NOTICE
- [ ] Demo video (≤ 2–3 min) and a live URL or local-run instructions
- [ ] Bench card, results tables, frozen split, scripts
- [ ] Threat model and limitations page ("what we do not prove")
- [ ] Ethics note: independent, not affiliated, verified ≠ true, privacy, watermarked fakes, AI use disclosed
- [ ] Root hash and trust card in the README
- [ ] Team, track and theme fields filled; submitted well before the deadline

### 9.6 Submission text template

**Inspiration:** the April 2026 circular and the denial-lag statistic. **What it does:** six verdicts, from a screenshot, a printout or a QR code, even offline. **How we built it:** a normaliser for legacy Bangla fonts and OCR, a span-pointer compiler, a deterministic engine, a bitemporal store, a transparency log with fact-checker witnesses, an offline verifier. **Challenges:** legacy Bangla encodings, OCR on compressed screenshots, QR survival after recompression. **Accomplishments:** your measured false-verified rate; a reproducible root hash. **What we learned:** provenance beats detection. **What's next:** a 90-day ministry pilot, more offices, a witness network.

---

## 10. Learning map

### 10.1 Does Asol still cover everything you wanted to learn?

Almost all of it, and some topics get harder in a good way. Status: ✅ kept · 🔁 kept in a new form · ⏸ only in the optional statutes module.

| Topic from v1.0 | Where it lives in Asol | Status |
|---|---|---|
| Transparency logs and Merkle trees (RFC 6962/9162) | The notice log: inclusion and consistency proofs | ✅ |
| C2SP: signed-note, checkpoint, cosignature, witness | Checkpoints and fact-checker witnesses, plus tlog-tiles | ✅ (+ tiles) |
| Ed25519, SHA-256, domain separation, RFC 8785 | Signing, hashing, canonical leaves | ✅ |
| Compiler design: typed IR, rules, span-pointer LLM | Notice IR and Relation IR compiler | 🔁 notices instead of statute amendments |
| Amendment drafting conventions | Bangla government-letter conventions: memo numbers, dual dates, cancellation and corrigendum wording | 🔁 |
| Diff-proofs and invariants | V1–V8; the diff-proof for ALTERED and amendments | ✅ |
| Property-based testing (Hypothesis) | Canonicalisation, Merkle proofs, temporal invariants | ✅ |
| Differential testing | Source monitors (V7); Python, TypeScript and Go verifiers must agree | ✅ |
| Bitemporal modelling | Valid time (in force) × record time (known when); the fact-checker query Q2 | ✅ |
| Structured LLM output; untrusted input | Span-pointer extraction; prompt-injection tests (E5) | ✅ stronger: injection is a real attack here |
| Evaluation design: splits, baselines, ablations | AsolBench | ✅ |
| PWA, service workers, camera, QR | Offline verifier | ✅ |
| QR capacity, print/scan reliability | QR stamps, plus survival after social-media recompression | ✅ harder |
| FastAPI, SQLite/DuckDB, React + Vite + TypeScript, `@noble` | Same stack | ✅ |
| MCP | `verify_notice`, `lookup_memo`, `notice_status` | ✅ |
| Go: torchwood, litewitness | Independent witness and log cross-check | ✅ |
| ReDoS-safe regexes, Lark | Memo-number and Bangla-date grammars | ✅ |
| Akoma Ntoso | Optional export of notices as AKN `doc` / `officialGazette` | 🔁 optional (P2) |
| Z3 / SMT | Optional cross-notice consistency checks | 🔁 optional (P3) |
| UK CLML, legislation.gov.uk effects and point-in-time API | Phase 8 statutes module | ⏸ |
| Statute amendment compiler at scale; LexPatch-Bench | Phase 8 statutes module | ⏸ |

**New topics you get for free:** Bangla Unicode and legacy encodings; Bangla OCR and its failure modes; fuzzy matching (MinHash/LSH) with alignment; image-degradation testing; verifiable indexes and non-membership proofs (sparse Merkle trees, stretch); threat modelling for misinformation; running a real user study.

### 10.2 Where to start each topic

| Topic | Start here |
|---|---|
| Transparency logs | Russ Cox, *Transparent Logs for Skeptical Clients* [S25]; RFC 9162 §2 [S26] |
| C2SP formats | The C2SP repository [S23] |
| Applied crypto | RFC 8032 and RFC 8785 [S26]; the `@noble` library docs |
| QR + Merkle proofs | The MTA-QR write-up and demo [S22] |
| Bangla text processing | The Bengali chapter of the Unicode Standard; your own golden vectors ⚠️ |
| OCR | Tesseract docs for `ben`; tesseract.js for in-browser OCR ⚠️ |
| Fuzzy matching | Any MinHash/LSH tutorial; Python `difflib` for alignment |
| Bitemporal data | Martin Fowler on bitemporal history ⚠️; SQL:2011 temporal features |
| Property-based testing | The Hypothesis documentation |
| PWAs and service workers | MDN guides |
| Evaluation | Keep to §6.4 |

**Minimum viable learning** (before Phase 4): Bangla text processing, OCR, fuzzy matching, transparency logs, applied crypto, PWAs. Learn each topic by building its Phase 0–1 spike and writing a five-line "what I now understand" note; it doubles as README material.

### 10.3 Optional Phase 8: the statutes module

If you still want the legislation half of v1.0, add it after G7, outside the demo:

- **Bangladesh:** track Acts, ordinances and SROs from the Gazette with the same log and verifier. 2026 gives you a natural dataset: the interim government's 133 ordinances, which Parliament approved, amended, repealed or let lapse. ✅ [S30]
- **Statute amendment compiler:** "for X substitute Y" for laws, reusing the Relation IR.
- **UK lab:** validate the compiler on legislation.gov.uk, where official before-and-after text exists (v1.0's LexPatch-Bench), and learn CLML, effects feeds and point-in-time versions. [S32]

It lets you answer "does it work for laws too?" with "yes, here it is".

---

## 11. Risks and mitigations

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| 1 | Source chaos: legacy fonts, scans, site migrations | High | High | Phase 0 survey; prioritise offices; converter + OCR; framework-level adapters; cache |
| 2 | Coverage gaps → many CAN'T VERIFY | High | Medium | Most-imitated offices first; show coverage; issuer console |
| 3 | OCR errors → false reds | Medium | High | Confidence gates; the image path is never VERIFIED; track the false-red rate |
| 4 | People won't install another app | High | High | Bots in apps people already use; shareable verification cards; partners among fact-checkers and newsrooms |
| 5 | Notices only on Facebook | Medium | Medium | Manual capture; ask offices to cross-post; research access ⚠️ |
| 6 | Legal or impersonation concerns | Medium | High | Independent branding; no government logos; clear disclaimers; talk to the ICT Division / a2i early ⚠️ |
| 7 | Political sensitivity | Medium | High | Provenance only; neutral examples; no commentary |
| 8 | Official site compromised | Low | High | Anomaly flags; corroboration; REMOVED-AT-SOURCE |
| 9 | Crypto or encoding bugs | Medium | High | Standard formats; published vectors; cross-implementation tests |
| 10 | Over-building with no deadline | High | Medium | Gates; the demo always works from G2; visible work first |
| 11 | Event bans pre-written code | Medium | High | Read the rules first; §8.3 |
| 12 | Synthetic fakes leak | Low | High | Watermarks; private storage; never publish unwatermarked |
| 13 | Rate limits or blocking | Medium | Medium | Polite crawling; caching; backoff |

---

## 12. Ethics, legal and safety

- **Verified ≠ true.** Say it on every screen. Asol verifies who published a text, never whether its content is right.
- **Independent.** Not affiliated with or endorsed by the Government of Bangladesh. No government logos in Asol's identity; a link to the official source for every notice.
- **Neutral.** Provenance, not politics. Choose demo examples about holidays, exams and recruitment, not about parties or politicians.
- **Privacy.** Minimise personal data; exclude notices about private individuals; honour takedown requests; the verifier never phones home.
- **Fakes.** Real fakes only from published debunks, with permission; synthetic fakes watermarked and private; demo copies marked.
- **AI use.** Disclose it as the event requires. Only public notice text goes to the model, and the model never decides.
- **Accessibility.** Bangla screen-reader labels, large text, high contrast, and never colour alone: every verdict has a word and an icon.
- **Security hygiene.** A `SECURITY.md`; keys out of the repo; a written key-rotation plan.
- **Claims discipline.** Every number on a slide must be reproducible by a script in the repo.

---

## 13. After the hackathon

| Window | Actions |
|---|---|
| Days 0–30 | Release v0.1: code, canonicalisation spec, AsolBench card. Publish the denial-lag write-up. Invite fact-checkers to run witnesses |
| Days 31–60 | Public beta of the Messenger/Telegram bot. Cross-implementation tests (Python/TypeScript/Go). Add the next ten offices by impersonation rank |
| Days 61–90 | A pilot with one issuing office and two fact-checkers. Apply for civic-tech funding ⚠️ |

**The pilot ask (use it in the pitch):** "For 90 days, keep publishing as you do. We mirror your notices, print a QR on each one through our issuer console if you'd like, and two fact-checkers run witnesses. Read-only; no change to your systems."

---

## 14. Phase 0 verification checklist

Tick each box; the "if not" column is your fallback.

| ☐ | Check | If not |
|---|---|---|
| ☐ | Read the event rules (pre-built code, data, AI use, judging) | §8.3 |
| ☐ | Find where your top 5 offices publish notices; capture 40 from each | Swap in offices with better channels |
| ☐ | Measure the format mix: Unicode text vs scans vs legacy-font PDFs | Re-plan the normaliser effort |
| ☑ | Test a legacy-font converter on 30 real PDFs | Treat those PDFs as images (OCR): **taken**, OCR reads them |
| ☐ | Measure the OCR character error rate on 50 real screenshots | Narrow the golden path to cleaner sources |
| ☐ | Confirm memo-number segment meanings on 100 real examples | Treat the format as a red flag only |
| ☐ | Confirm that most notices carry dual-calendar dates; implement the official calendar | Drop that red flag |
| ☐ | Collect ≥ 30 published fakes, with permission | Use only synthetic, watermarked fakes |
| ☐ | Compute denial lag on ≥ 50 cases | Lead with integrity instead |
| ☐ | Check the National Portal framework versions (old and new) | Write adapters per site |
| ☐ | Test QR survival after Facebook and WhatsApp recompression | Prefer printed portable QR codes, made larger |
| ☐ | Test camera + service worker offline on both phones | Photo-import fallback |
| ☐ | Ask 2 fact-checkers about running a witness | Run witnesses at two universities, or explain one |
| ☐ | Confirm LLM access, budget, and a cached-output fallback | Ship rules-only |

---

## 15. Glossary

| Term | Meaning |
|---|---|
| প্রজ্ঞাপন (prajnapan) | Government notification; often published in the Gazette |
| পরিপত্র (poripotro) | Circular |
| অফিস আদেশ | Office order |
| বিজ্ঞপ্তি / নোটিশ | Notice, announcement |
| নিয়োগ বিজ্ঞপ্তি | Recruitment notice |
| স্মারক নং | Memo (reference) number |
| সূত্র | Reference to earlier memos |
| বিষয় | Subject line |
| বঙ্গাব্দ / খ্রিস্টাব্দ | Bangla calendar year / Gregorian year |
| বাংলাদেশ গেজেট | The Bangladesh Gazette, the official gazette |
| Checkpoint | A signed statement of the log's size and root hash |
| Witness | An independent party that cosigns a checkpoint only if it is consistent with the history it has seen |
| Inclusion proof | The hashes needed to show that one leaf is in the tree |
| Span pointer | A token range into the source text: the only thing the LLM may return |

---

## 16. References

Secondary sources are news reports; verify anything you will say on stage against the primary source.

| Tag | Source | URL |
|---|---|---|
| S1 | Digibanglatech, "Fake Facebook circular fuels 'work-from-home' confusion" (2 Apr 2026) | https://digibanglatech.news/172619 |
| S2 | Dismislab, "Fake notice on Bangladesh office hours shared by Indian media" | https://en.dismislab.com/?p=10995 |
| S3 | The Business Standard, fake HSC routine claiming exams postponed due to cyclone (2024) | https://www.tbsnews.net/bangladesh/education/fake-hsc-exam-routine-claiming-exams-postponed-due-cyclone-circulates-social |
| S4 | BSS and Dhaka Tribune, inter-education board dismisses a social-media exam schedule (21 Jul 2026) | https://www.bssnews.net/news/407586 · https://www.dhakatribune.com/bangladesh/education/415642/inter-education-board-dismisses-social-media-exam |
| S5 | bdnews24 and BSS, public works ministry flags a fake recruitment notice for 161 posts (25 Sep 2025) | https://bdnews24.com/bangladesh/aca0b1915bcc · https://www.bssnews.net/news/315392 |
| S6 | The Daily Star, recruitment gang with fake appointment letters | https://www.thedailystar.net/node/3254001 |
| S7 | BSS, Ministry of Public Administration warns of fake notifications (10 Apr 2025) | https://www.bssnews.net/news/262058 |
| S8 | Risingbd, government warns about a notification fraud gang | https://www.risingbd.com/english/national/news/111584 |
| S9 | The Business Standard and Dhaka Tribune, fake 5–8 January holiday notice (Jan 2024) | https://www.tbsnews.net/node/768862 · https://www.dhakatribune.com/bangladesh/335690/dt-fact-check-notification-announcing-holiday |
| S10 | Dhaka Tribune, a Netrokona school calls its own notice fake; Rumor Scanner verifies the original | https://www.dhakatribune.com/bangladesh/nation/387374/police-lines-school-in-netrokona-withdraws-earlier |
| S11 | Jago News, 36,400 government websites face a major upgrade (Jan 2026) | https://www.jagonews24.com/en/sci-tech/news/88922 |
| S12 | OONI, *The Longest Silence: Internet Shutdowns During Bangladesh's 2024 Uprising* (Jul 2025) | https://ooni.org/post/2025-bangladesh-report/ |
| S13 | The Daily Star, "Whom do information blackouts during protests ultimately benefit?" (2024) | https://www.thedailystar.net/opinion/views/news/whom-do-information-blackouts-during-protests-ultimately-benefit-3660796 |
| S14 | NBR public notice PDF (an example of unreadable extracted text) | https://nbr.gov.bd/uploads/public-notice/NBR_20261004_0004.pdf |
| S15 | Fact-checkers: Rumor Scanner; Dismislab; BanglaFact (BSS report, Aug 2025) | https://rumorscanner.com · https://en.dismislab.com · https://www.bssnews.net/fact-check/298408 |
| S16 | BSS, land ministry: verify land tax receipt QR codes through the Land app (6 Jan 2026) | https://www.bssnews.net/news/348599 |
| S17 | Dhaka Tribune, land ministry asks people to use QR codes through its Bhumi app | https://www.dhakatribune.com/bangladesh/bangladesh-others/401276/land-ministry-asks-to-use-qr-code-through-its |
| S18 | BSS, Bangladesh Bank mandates QR codes on visa bank documents (12 May 2026) | https://www.bssnews.net/news/386384 |
| S19 | Prothom Alo, fake e-Apostille website leaks citizens' data | https://en.prothomalo.com/bangladesh/1alj65yemj |
| S20 | Dhaka Tribune, fake domains resembling official government domains | https://www.dhakatribune.com/bangladesh/government-affairs/398639/overseas-bound-citizens-asked-to-use-only-mygov |
| S21 | SiliconANGLE, Estonia and Guardtime (KSI in government since 2011) | https://siliconangle.com/2016/03/03/estonia-partners-with-guardtime-to-secure-1-million-health-records-with-blockchain-technology/ |
| S22 | Hurst, *Signed, Auditable, Offline-Tolerant, PQ Secure QR Codes*, and the MTA-QR demo | https://unmitigatedrisk.com/?p=1219 · https://github.com/PeculiarVentures/mta-qr-demo |
| S23 | C2SP specifications: tlog-checkpoint, tlog-cosignature, tlog-witness, tlog-tiles, signed-note | https://github.com/C2SP/C2SP |
| S24 | torchwood and litewitness | https://pkg.go.dev/filippo.io/torchwood · https://pkg.go.dev/filippo.io/torchwood/cmd/litewitness |
| S25 | Russ Cox, *Transparent Logs for Skeptical Clients* | https://research.swtch.com/tlog |
| S26 | RFC 9162, RFC 6962, RFC 8785, RFC 8032 | https://www.rfc-editor.org/rfc/rfc9162 · https://www.rfc-editor.org/rfc/rfc6962 · https://www.rfc-editor.org/rfc/rfc8785 · https://www.rfc-editor.org/rfc/rfc8032 |
| S27 | Bangladesh Government Press: gazette structure and listings | https://dpp.gov.bd/bgpress/index.php/page/view/153 · https://www.dpp.gov.bd/bgpress/index.php/document/extraordinary_gazettes_monthly/2025-09-01 |
| S28 | a2i, National Portal | https://a2i.gov.bd/?p=1607 |
| S29 | C2PA (general reference) ⚠️ | https://c2pa.org |
| S30 | Bangladesh's 2026 review of interim-government ordinances: bdnews24; Prothom Alo | https://bdnews24.com/bangladesh/102dea3622aa · https://en.prothomalo.com/bangladesh/vafog6s1cw |
| S31 | Dismislab, the claim that the 21 February and May Day holidays were cancelled is false | https://en.dismislab.com/?p=11051 |
| S32 | legislation.gov.uk data documentation (Phase 8 only) | https://legislation.github.io/data-documentation/api/overview.html |

---

## Appendix A — Golden-path worksheet (fill in during Phase 0)

| ID | Input | Why it's in the demo | Expected verdict | Source / permission | Confirmed? |
|---|---|---|---|---|---|
| G1 | The April 2026 work-from-home circular, recreated and marked "DEMO COPY — FAKE" | The hero | NOT FOUND | [S1][S2]; recreated | ☐ |
| G2 | A real holiday notice, plus a watermarked copy with the dates changed | The diff | ALTERED | Real notice + synthetic copy | ☐ |
| G3 | A real notice that was later cancelled or amended | Time | NOT CURRENT | Find a real chain | ☐ |
| G4 | A notice stamped through the issuer console, then printed | Offline proof | VERIFIED (offline) | Your own test issuer | ☐ |
| G5 | A screenshot of a genuine notice | The everyday case | MATCHES OFFICIAL | Real notice | ☐ |
| G6 | A notice "from" an unmonitored office | Honesty | CAN'T VERIFY | Synthetic, watermarked | ☐ |
| G7 | G1 with hidden text addressed to an AI | AI safety | NOT FOUND (unchanged) | Synthetic, watermarked | ☐ |

Everything in this appendix is ⚠️ until confirmed. If the worksheet and this plan disagree, the worksheet wins.
