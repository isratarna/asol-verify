<div align="center">

<a href="https://isratarna.github.io/asol-verify/"><img src="docs/readme/banner.svg" alt="Asol (আসল) — Is this Bangladeshi government notice real?" width="100%"></a>

<br>

[![Live site](https://img.shields.io/badge/▶_Live_Site-isratarna.github.io%2Fasol--verify-9F2A1E?style=for-the-badge)](https://isratarna.github.io/asol-verify/)
[![Offline QR Verifier](https://img.shields.io/badge/🔐_Offline_QR_Verifier-Try_in_Browser-1E6B45?style=for-the-badge)](https://isratarna.github.io/asol-verify/verify/)
[![Overview](https://img.shields.io/badge/📘_Deep_Dive-docs%2Foverview.md-16181D?style=for-the-badge)](docs/overview.md)
[![AsolBench v1](https://img.shields.io/badge/📊_Benchmark-AsolBench_v1-5A606B?style=for-the-badge)](#benchmark)

<br>

![Python](https://img.shields.io/badge/Python_3.14-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Tesseract OCR](https://img.shields.io/badge/Tesseract_5.4-ben%2Beng-16181D)
![SQLite](https://img.shields.io/badge/SQLite-Bitemporal-003B57?logo=sqlite&logoColor=white)
![React](https://img.shields.io/badge/React_19-20232A?logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript_7-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite_8-646CFF?logo=vite&logoColor=white)
![Go](https://img.shields.io/badge/Go_1.27-sumdb_crosscheck-00ADD8?logo=go&logoColor=white)
![C2SP](https://img.shields.io/badge/C2SP-tlog--witness-9F2A1E)
![MCP](https://img.shields.io/badge/MCP-3_tools-1E6B45)
![Bangla](https://img.shields.io/badge/বাংলা_+_English-006A4E)
![License](https://img.shields.io/badge/License-AGPL--3.0-blue)

<br>

[Problem](#the-problem) ·
[Verdicts](#what-asol-tells-you) ·
[Live Demos](#live-demos) ·
[Architecture](#architecture) ·
[Tech Stack](#tech-stack) ·
[Benchmark](#benchmark) ·
[Invariants](#verification-invariants) ·
[Run It](#run-it-locally) ·
[Limitations](#honest-limitations)

</div>

<br>

## ⚡ By the numbers

<img src="docs/readme/stats.svg" alt="0 of 87 fakes shown green, 0 of 88 real notices called fake, 310 logged official notices, 488-643 byte portable QR proof, 0 LLMs in verdict path" width="100%">

> **আসল না নকল?** Forward any Bangladeshi government notice (screenshot, photo, PDF, or QR receipt) and see in seconds whether the office really published it, whether anyone changed a number, and whether a later notice amended or cancelled it. **The AI reads characters; it never decides.**

<br>

<img src="docs/readme/divider.svg" alt="" width="100%">

<a id="the-problem"></a>

## 🚨 The problem

- **Fake circulars go viral before anyone can check.** On 1 April 2026 a fake "Ministry of Public Administration" circular announcing two work-from-home days a week spread across Facebook. The ministry confirmed it was fake the next day ([Digibanglatech](https://digibanglatech.news/172619), [Dismislab](https://en.dismislab.com/?p=10995)).
- **Fake recruitment notices cost people money.** A forged notice for 161 posts used a fabricated memo number and forged signature ([bdnews24](https://bdnews24.com/bangladesh/aca0b1915bcc)); another gang handed candidates fake appointment letters with barcodes ([The Daily Star](https://www.thedailystar.net/node/3254001)).
- **"Check the ministry's website" fails when it matters.** That advice ([BSS](https://www.bssnews.net/news/262058)) doesn't help with a compressed screenshot at 10 pm, a scanned PDF, a lookalike domain, or an internet shutdown — Bangladesh's July–August 2024 shutdown was the longest in its history ([OONI](https://ooni.org/post/2025-bangladesh-report/)).

Asking a vision LLM *"is this real?"* judges **appearance** — the exact thing forgers copy. Asol checks **cryptographic and textual provenance**: *did this office publish these exact words, and when?*

<br>

<a id="what-asol-tells-you"></a>

## 🎯 What Asol tells you

Every check returns **exactly one verdict**, backed by the official text, its source URL, fetch timestamp, signed checkpoint, and witness cosignatures:

| Verdict | Meaning |
|---|---|
| ✅ **VERIFIED** | Uploaded PDF matches byte-for-byte a file in the transparency log, proven against a witnessed checkpoint with its Merkle inclusion proof. *(A QR receipt gets its own step-by-step check.)* |
| ✅ **MATCHES OFFICIAL** | Screenshot, photo, or pasted text matched one logged notice: no number differs, and any other difference is low-confidence OCR noise. Official text is shown side-by-side. |
| 🟡 **NOT CURRENT** | Genuine, but a later logged notice cancelled or amended it. Links directly to the newer notice and effective date. |
| 🔴 **ALTERED** | Matches a logged notice except for a number changed in place — the changed digits are highlighted next to the official text. |
| 🔴 **NOT FOUND** | The claimed office is monitored, and it has no such notice as of the latest signed checkpoint. |
| ⚪ **CAN'T VERIFY** | Office not monitored, image unreadable, or an OCR/invariant gate failed. The exact reason is shown; Asol never guesses. |

**Red flags** *(shown, never decisive)*: Bangla and Gregorian dates disagree, or the printed weekday doesn't match the calendar date.

> **Verified means "this office published this exact text."** It never means the content is true, lawful, or wise.

<br>

<img src="docs/readme/divider.svg" alt="" width="100%">

<a id="live-demos"></a>

## 🎬 Live demos & media

### 1. Catching a 1-digit tamper (`ALTERED`)

<img src="docs/readme/demo-altered.webp" alt="Uploading altered.png: OCR read, ALTERED verdict, green and red diff highlighting 13 changed to 14" width="100%">

<sub>Live capture: uploading a doctored notice (`docs/demo/altered.png`, watermarked `DEMO COPY — FAKE`). Asol locates the official notice and highlights the exact changed digits (`13` → `14`).</sub>

<br>

### 2. Offline QR verification in airplane mode (`6 checks pass` → `1-byte tamper refused`)

<img src="docs/readme/demo-offline-qr.webp" alt="Offline QR verifier PWA in airplane mode: scanning receipt.png passes 6 cryptographic checks, then 1-byte tampered QR is refused" width="100%">

<sub>Live capture in Chrome offline mode (`/verify/`): scanning `docs/demo/receipt.png` verifies the Ed25519 log signature, 2 witness cosignatures, and Merkle inclusion proof against pinned keys — then a 1-byte tamper is immediately **REFUSED**.</sub>

<br>

### 3. Under the hood: Merkle tree & witness cosignatures

<img src="docs/readme/demo-merkle-pipeline.webp" alt="6-step deterministic pipeline, animated Merkle tree, and 2 witness cosignatures" width="100%">

<sub>How every notice moves from polite crawl → pinned Tesseract OCR → rule-based Notice IR → invariants → bitemporal store → witnessed C2SP Merkle log.</sub>

<br>

<details>
<summary><b>📸 Screenshot gallery — Web App, Offline Verifier, and Live Site (6 screens)</b></summary>
<br>

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/gallery/01-webapp-home.png" alt="Web App Home (Bangla-first)" width="100%">
      <sub><b>Web App Home</b> — Bangla-first upload & memo lookup</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/gallery/03-demo-altered.png" alt="ALTERED verdict with digit diff" width="100%">
      <sub><b>ALTERED Verdict</b> — changed digits highlighted side-by-side</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/gallery/04-demo-not-current.png" alt="NOT CURRENT verdict" width="100%">
      <sub><b>NOT CURRENT Verdict</b> — links to the amending/cancelling notice</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/gallery/06-offline-verifier-live.png" alt="Offline QR Verifier PWA" width="100%">
      <sub><b>Offline QR Verifier PWA</b> — 6-step cryptographic trace</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/gallery/10-site-how-it-works.png" alt="How It Works scrollytelling" width="100%">
      <sub><b>Live Site</b> — interactive pipeline & Merkle tree explorer</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/gallery/13-site-landing-bangla.png" alt="Bangla landing page" width="100%">
      <sub><b>Bilingual Site</b> — full EN / বাংলা toggle</sub>
    </td>
  </tr>
</table>

</details>

<br>

<img src="docs/readme/divider.svg" alt="" width="100%">

<a id="architecture"></a>

## 🏗 Architecture

Asol is a **deterministic, fail-closed pipeline**. The only ML model in the entire system is **Tesseract OCR**, which reads characters off rendered pages. Every extraction rule, invariant check, bitemporal query, and Merkle proof is deterministic and replayable (`make reproduce` rebuilds the identical root hash `5cb2f6c9…a287` from the raw cache).

<img src="docs/readme/merkle-architecture.svg" alt="End-to-end provenance and offline verification architecture" width="100%">

```mermaid
flowchart TD
    SRC["Official Sources: Bangladesh Gazette, Ministries, Education Boards"]
    COL["1. Collector: polite crawl (3s delay), raw bytes, SHA-256 manifest"]
    NORM["2. Normaliser: PyMuPDF render + pinned Tesseract ben+eng, Unicode NFC"]
    COMP["3. Notice Compiler: ReDoS-safe grammars → typed Notice IR (no LLM)"]
    ENG["4. Engine: invariants V2, V3, V6 & OCR confidence gates (fail closed)"]
    CANT["Held for review: 199 notices never logged → CAN'T VERIFY"]
    BT["5. Bitemporal Store (SQLite): valid time × record time"]
    TLOG["6. Transparency Log: RFC 6962/9162 Merkle tree, Ed25519 checkpoints, C2SP tiles"]
    WIT["7. Witnesses: C2SP tlog-witness cosigning (2 local + Go litewitness interop)"]
    MON["8. Monitors: source re-fetch, consistency proofs"]
    ISS["13. QR Stamp: portable 488–643 B receipt strip below page 1"]

    USER["Citizen: screenshot, photo, PDF, pasted text, or memo number"]
    WEB["11. Web App (React 19 + Vite)"]
    API["10. FastAPI HTTP API · MCP Server · Telegram Bot"]
    MATCH["9. Matcher: 3-shingle candidate search, difflib + independent LCS diff-proof (V4)"]
    PWA["12. Offline Verifier PWA: @noble/curves + jsQR + pinned keys"]

    SRC -->|polite crawl + cache| COL
    COL --> NORM --> COMP -->|Notice IR| ENG
    ENG -->|gate fails| CANT
    ENG -->|accepted| BT --> TLOG
    TLOG -->|cosign checkpoint| WIT
    TLOG -->|portable receipt| ISS
    MON -.->|re-fetch & diff| SRC
    MON -.->|consistency proofs| TLOG
    USER -->|upload / memo| WEB --> API --> MATCH
    USER -->|forward circular| API
    MATCH -->|lookup + bitemporal status| BT
    TLOG -->|QR: receipt + inclusion proof| PWA
    WIT -.->|pinned witness keys| PWA
```

### Component breakdown

| # | Component | Where | Responsibility | Built with |
|---|---|---|---|---|
| 1 | **Collector** | `src/collect/` | Polite crawling (`robots.txt`, 3 s delay), raw bytes stored by SHA-256, JSONL manifest | Python, `httpx` (486 cached PDFs, 5 sources) |
| 2 | **Normaliser** | `src/normalize/` | Render every page (handles born-digital, scanned & legacy-font PDFs uniformly), canonical NFC display & match text | `PyMuPDF 2.0`, `Tesseract 5.4.0` (`ben+eng`, pinned models) |
| 3 | **Notice compiler** | `src/compiler/` | Extract memo number, dual dates, notice type, `CANCELS`/`AMENDS` relations as exact text spans | ReDoS-safe Python grammars (rules only, 0 LLM) |
| 4 | **Engine** | `src/engine/` | Enforce invariants V2, V3, V6 at ingest and V4 before `ALTERED`; fail closed | Python, token-level LCS diff |
| 5 | **Bitemporal store** | `src/ledger/` | Valid time (`valid_from`/`to`) × record time (`recorded_from`/`to`) for point-in-time status | SQLite (hash-chained rows) |
| 6 | **Transparency log** | `src/ledger/` | Canonical JSON leaves, SHA-256 Merkle tree, Ed25519 checkpoints, static tiles | Python, `cryptography` (Ed25519), C2SP formats |
| 7 | **Witnesses** | `src/witness/` | Cosign checkpoints after consistency checks to prevent split views & backdating | Python reference witness + Go `litewitness` interop |
| 8 | **Monitors** | `src/monitor/` | Re-fetch sources, classify edits/removals, verify log consistency | Python |
| 9 | **Matcher** | `src/match/` | Screenshot → OCR → candidate ranking → alignment → verdict with OCR-confidence gates | Word 3-shingles, `difflib`, independent LCS diff-proof |
| 10 | **API, MCP & Bot** | `src/api/` | HTTP API, 3 MCP tools (`verify_notice`, `lookup_memo`, `notice_status`), Telegram bot | `FastAPI`, `uvicorn`, MCP Python SDK, `httpx` |
| 11 | **Web app** | `src/web/` | Bangla-first upload, verdict cards, word-level diff, evidence panel, memo lookup | `React 19`, `TypeScript 7`, `Vite 8`, `jsQR` |
| 12 | **Offline verifier PWA** | `src/verifier-pwa/` | Scan QR stamps in airplane mode, fold inclusion proofs, verify log + witness signatures | `TypeScript`, `@noble/curves`, `@noble/hashes`, `jsQR`, Service Worker |
| 13 | **QR stamp & AKN** | `src/issuer/`, `src/ledger/akn.py` | Embed portable QR receipt strip below PDF page 1; export Akoma Ntoso 3.0 XML | `PyMuPDF`, `segno`, XML |
| 14 | **Cross-check & Bench** | `src/crosscheck/`, `src/bench/` | Reference Merkle cross-check; degraded/tampered screenshot & Vision-LLM benchmark | `Go 1.27` (`golang.org/x/mod/sumdb`), Python |

<br>

<a id="tech-stack"></a>

## 🛠 Tech stack & applied CS standards

| Domain | Technologies & Standards | Role in Asol |
|---|---|---|
| **Backend & Ingestion** | `Python 3.14`, `httpx`, `PyMuPDF 2.0`, `Tesseract 5.4.0` (`ben+eng`), `SQLite`, `FastAPI`, `uvicorn`, `segno` | Deterministic crawling, pinned-model OCR, bitemporal storage, HTTP API, PDF QR stamping |
| **Frontend & Offline PWA** | `React 19`, `TypeScript 7`, `Vite 8`, `@noble/curves`, `@noble/hashes`, `jsQR`, Service Worker, Camera API | Bilingual web UI + zero-network browser verification with pinned Ed25519 keys |
| **Transparency & Crypto** | **RFC 6962 / RFC 9162** (`0x00` leaf / `0x01` node SHA-256 Merkle), **RFC 8785** canonical JSON, **Ed25519 (RFC 8032)**, **C2SP** (`signed-note`, `tlog-checkpoint`, `tlog-cosignature`, `tlog-witness`, `tlog-tiles`) | Tamper-evident, witnessed, mirrorable log; Go `x/mod/sumdb` agrees with all **328** inclusion & **327** consistency proofs; Go `litewitness` cosigns checkpoints |
| **Compiler & Formal Checks** | Typed Notice IR (span-grounded fields), ReDoS-safe grammars, invariants V1–V8, differential Python/TS/Go test vectors, E5 injection & E7 attack suites | Zero prompt-injection surface in verdicts; proof-carrying diffs |
| **Offline Proofs & Legal XML** | **ISO/IEC 18004** QR (compact: `264–419 B` v12–16; portable with 3 signatures: `488–643 B` v17–20), **Akoma Ntoso 3.0** FRBR XML | Airplane-mode verification resistant to QR copying; machine-readable legislative export |
| **AI Tooling** | **Model Context Protocol (MCP)** (`verify_notice`, `lookup_memo`, `notice_status`) | Grounds external assistants and newsroom tools in signed provenance |

<br>

<img src="docs/readme/divider.svg" alt="" width="100%">

<a id="benchmark"></a>

## 📊 Benchmark: AsolBench v1 vs. Vision LLM

On the frozen **AsolBench v1 test split** (`88` genuine notices, `87` one-digit in-place tampered copies — run once at commit `21a306a`), we compared **Asol** against **Gemini 2.5 Flash** asked *"is this notice real?"* on the same cases ([full report & run log](docs/asolbench.md)).

<img src="docs/readme/benchmark-chart.svg" alt="AsolBench v1 Test Split comparison: Asol achieves 0% false-verified and 0% false-red vs Gemini 2.5 Flash 18.4% false-verified and 75.0% false-red" width="100%">

<details>
<summary><b>Full AsolBench v1 results table (dev & frozen test splits)</b></summary>
<br>

| Method | Split | False-Verified (fakes shown green) | False-Red (real called fake) | Tamper Caught (`ALTERED`) | Abstention |
|---|---|---:|---:|---:|---:|
| **B1 Vision LLM** (`gemini-2.5-flash`) | Dev (`n = 40`) | 6 / 40 (`15.0%`) | 31 / 40 (`77.5%`) | 34 / 40 (`85.0%`, 14 named digit) | n/a |
| **B1 Vision LLM** (`gemini-2.5-flash`) | **Test (`n = 88`)** | **16 / 87 (`18.4%`)** | **66 / 88 (`75.0%`)** | 71 / 87 (`81.6%`, 16 named digit) | n/a |
| **B3 Asol** (deterministic) | Dev (`n = 210`) | **0 / 210 (`0.0%`)** | **0 / 210 (`0.0%`)** | 114 / 210 (`54.3%`, 114/114 named) | 306 / 420 (`72.9%`) |
| **B3 Asol** (deterministic) | **Test (`n = 88`)** | **0 / 87 (`0.0%`)** | **0 / 88 (`0.0%`)** | **59 / 87 (`67.8%`, 59/59 named)** | 115 / 175 (`65.7%`) |

> **Important nuance:** Every genuine test screenshot found its official notice (`88/88`), with `1/88` reaching `MATCHES OFFICIAL` and `87/88` returning `CAN'T VERIFY` (*"Official notice found — compare it yourself"*). Tamper recall covers **in-place digit edits only**; length-changing edits or word-only edits fall back to `CAN'T VERIFY` with the diff displayed.

</details>

<br>

<a id="verification-invariants"></a>

## 🛡 Verification invariants (V1–V8) & Trust card

A check can only return **VERIFIED** or **MATCHES OFFICIAL** if the match is unique (**V1**) and the logged notice passes **V2, V3, and V6**. **V4** guards `ALTERED`, **V5** guards relations, and **V7–V8** run continuously/on rebuild:

| Invariant | Guarantee |
|---|---|
| **V1 · Unique match** | Input resolves to exactly one logged notice, or none. |
| **V2 · Structural validity** | Notice IR contains required fields and memo number parses under a known grammar. |
| **V3 · Grounded fields** | Every extracted field is an exact span of the source text — nothing is generated. |
| **V4 · Diff-proof** | `ALTERED` is emitted only when an independent LCS diff-proof equals the declared digit changes. |
| **V5 · Relation integrity** | `CANCELS` / `AMENDS` applies only if it points to one unambiguous earlier logged notice; no cycles. |
| **V6 · Temporal integrity** | Bangla and Gregorian dates agree on issue date (otherwise held for review); record time moves strictly forward. |
| **V7 · Source differential** | Monitors classify source edits and removals *(built & tested; not yet run against live sites)*. |
| **V8 · Replay determinism** | `make reproduce` rebuilds from raw cache to the exact same Merkle root. |

<details>
<summary><b>🔐 Trust card (Dev log & pinned keys)</b></summary>
<br>

| Item | Value |
|---|---|
| **Log origin** | `asol.example/log/v1` *(dev placeholder)* |
| **Log public key** | `asol.example/log/v1+c6e0c7d9+AYRTgl5oL2w8f+OwND6likBMhJXtqPR7gK19F7OV3NN6` |
| **Witness keys** | `witness.local/w1+757667b6+BGN1DGdwRXXdJaky6kupADaBo7kSSp1UVP3lIKURF7Fk` & `witness.local/w2+b1bc53f8+BAtpSU11JB32rbnGSJjM2rizoIV3decaE6p2vfTskNu8` |
| **Quorum** | 2 witness cosignatures pinned in [`src/verifier-pwa/src/pins.json`](src/verifier-pwa/src/pins.json) |
| **Reproducible root hash** | `5cb2f6c90bbe1868d9cac7bee16fe19009faacaeadbdbedf078764c32827a287` (`328` leaves) |
| **Key rotation & threat model** | [`SECURITY.md`](SECURITY.md) · [`docs/threat-model.md`](docs/threat-model.md) · [`docs/privacy-review.md`](docs/privacy-review.md) |

</details>

<br>

<img src="docs/readme/divider.svg" alt="" width="100%">

<a id="run-it-locally"></a>

## 💻 Try it & run locally

### Zero-install browser tryout
1. Open the **[Live Offline Verifier](https://isratarna.github.io/asol-verify/verify/)** (or **[Landing & Evidence Site](https://isratarna.github.io/asol-verify/)**).
2. Download [`docs/demo/receipt.png`](docs/demo/receipt.png) and select it under **"From a photo"**.
3. Turn on **airplane mode** and run it again — the service worker and pinned keys verify all 6 cryptographic checks offline.

### Full local stack
Requires **Python 3.12+**, **Node 20+**, **Tesseract 5.4+** (`ben` + `eng` models), and optionally **Go 1.21+** for `make crosscheck`.

```bash
pip install -r requirements.txt
python -I src/normalize/ocr.py fetch-models   # fetch pinned Tesseract ben+eng models

make fetch       # polite crawl of 5 official sources (~30 min, 3s between requests)
make ingest      # OCR + compile + invariants + Merkle log (310 logged, 199 held)
make demo        # start FastAPI + Web App at http://127.0.0.1:8000 (and /verify/)
```

<details>
<summary><b>More commands: rehearsal, reproducibility, Go cross-check, MCP, Bot & tests</b></summary>
<br>

```bash
make rehearse    # generate §9.1 watermarked demo inputs (docs/demo/) and verify all 5 offline
make reproduce   # rebuild log twice from raw cache & replay updates.jsonl → verify identical root
make crosscheck  # verify log signature, root, 328 inclusion & 327 consistency proofs in Go sumdb
make mcp         # run stdio MCP server (verify_notice, lookup_memo, notice_status)
make bot         # run Telegram bot interface

# Test suites
python -m unittest discover -s tests   # unit, golden, E5 prompt-injection & E7 attack tests
cd src/verifier-pwa && npm test        # TypeScript verifier tests against shared vectors
```

</details>

<br>

<a id="honest-limitations"></a>

## 🔍 What we do not prove & honest limitations

- **Provenance, not truth.** Asol proves *"this office published this exact text"*, never that the policy is true, lawful, or wise.
- **In-place digit tampers only.** `ALTERED` catches single-digit/same-length numeric edits in the same script (`59/87` on test, `114/210` on dev). Length-changing edits (`161` → `1610`), script swaps, or word-only edits are shown in the side-by-side diff under `CAN'T VERIFY`, never judged.
- **Screenshots rarely reach green.** Genuine screenshots almost always have minor OCR differences (`1/88` reached `MATCHES OFFICIAL` on test). Asol leads with *"Official notice found — compare it yourself"* rather than risking a false green.
- **Coverage & OCR.** `310` notices logged across `5` sources; `199` held for review (overlapping: `116` lack a parseable Bangla+Gregorian date pair, `60` low-confidence memos, `57` unknown memo formats, `43` no memo). Memo OCR accuracy is `93%` (`277/297` Gazette notices). Dhaka Education Board is behind a browser challenge and not monitored.
- **Local witnesses & phone testing.** Both witnesses are currently run locally by us (independent newsrooms/universities are the target). The offline PWA has been tested in desktop Chrome offline mode and unit tests, not yet on physical phones.

<br>

<details>
<summary><b>🗂 Repository structure & documentation index</b></summary>
<br>

| Path | Contents |
|---|---|
| `src/collect/`, `src/normalize/` | Polite crawler (`survey.py`, `gazette_index.py`) & pinned Tesseract OCR |
| `src/compiler/`, `src/engine/` | Memo, dual-date & relation grammars; Notice IR; invariants V2, V3, V4, V6 |
| `src/ledger/`, `src/witness/`, `src/monitor/` | Bitemporal SQLite store, RFC 9162 Merkle log, C2SP checkpoints/tiles, AKN 3.0 XML, QR receipts |
| `src/match/`, `src/api/` | Shingle + LCS matcher, FastAPI HTTP API, MCP server, Telegram bot |
| `src/web/`, `src/verifier-pwa/`, `site/` | Bangla-first React web app, offline QR verifier PWA, static landing & evidence site |
| `src/crosscheck/`, `src/bench/`, `src/issuer/` | Go `x/mod/sumdb` cross-check, AsolBench v1 + Vision-LLM baseline, PDF QR stamper |
| `tests/`, `data/fixtures/` | Unit, golden, E5 injection & E7 attack tests; frozen AsolBench split |
| `docs/overview.md`, `docs/asolbench.md` | Full code-checked technical walkthrough & benchmark run log |
| `plan.md`, `SUBMISSION.md`, `SECURITY.md` | Original blueprint, SafeSpace Hacks write-up, key rotation & security policy |

</details>

---

<div align="center">

**Built 5–9 December 2026 for SafeSpace Hacks** · **Team O(1)** (*Israt Jahan Arna*) · *Pivot from Statute Ledger*

<sub>Independent open-source project (`AGPL-3.0-or-later`). Not affiliated with or endorsed by the Government of Bangladesh. Coding assistance by Claude Code; Gemini 2.5 Flash appears only as the measured baseline in `src/bench/baseline_llm.py`.</sub>

</div>
