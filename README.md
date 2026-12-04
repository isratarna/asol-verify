# Statute Ledger

> **Law that proves itself.** What the law says today, what it said on any past date, which amendment changed it, and whether the copy in your hand is the real one — verifiable offline from a QR code.

## Status

**Planning phase.** This repository currently holds the project blueprint in [`plan.md`](./plan.md); implementation has not started yet.

---

## Core Capabilities (Planned)

- **Time Machine:** Inspect any provision as in force on any date, with token/word-level diffs across dates and an upcoming-changes countdown.
- **Provenance:** Trace any changed words back to the amending clause, commencement instrument, compiled Patch IR, and verification checks.
- **Gap-Filler:** Machine-apply unapplied amendments under explicit trust labels (`EDITORIAL`, `MACHINE-VERIFIED`, `MACHINE-PROPOSED`, `ABSTAINED`, `DISAGREES`) — never silently overwriting or mimicking official editorial text.
- **Receipts & Offline Verifier:** Issue compact Merkle-log receipts embedded in QR codes (~600 B, targeting `<= 700 B`) and verify them offline in a PWA using pinned keys and witnessed checkpoints.
- **Cite-Check & Grounding API / MCP:** Check quoted statute passages against the ledger at a specific date via REST API and Model Context Protocol (MCP) tools (`get_provision`, `verify_quote`, `diff`).

---

## System Architecture

Statute Ledger is designed around a deterministic, fail-closed pipeline: **LLMs never generate legal wording** — they only map ambiguous amendment clauses to span IDs (`[[Q1]]`, `[[Q2]]`) referencing verbatim quotes from the source text, while a deterministic engine enforces invariants and produces cryptographic proofs.

```mermaid
flowchart TD
    SRC["legislation.gov.uk (CLML / AKN XML, effects and publication feeds)"]
    ING["1. Ingest and Cache (raw XML, effects, source hashes)"]
    COMP["2. Patch Compiler (rules first + span-pointer LLM fallback)"]
    ENG["3. Deterministic Patch Engine + Invariants V1-V8"]
    ABS["ABSTAIN(reason) -> Human Review Queue"]
    BT["4. Bitemporal Store (valid time x record time)"]
    TLOG["5. Transparency Log (Merkle tree + signed checkpoints)"]
    WIT["6. Witnesses xN (consistency check + cosignatures)"]
    API["7. FastAPI and MCP Server (queries + Cite-Check)"]
    UI["8. Time Machine Web UI (slider, diffs, provenance)"]
    PWA["9. Offline Verifier PWA (QR scan, pinned keys, trace)"]

    SRC -->|polite crawl + local cache| ING
    ING -->|amendment text| COMP
    ING -->|target provision tree| ENG
    COMP -->|Patch IR JSON| ENG
    ENG -->|check fails| ABS
    ENG -->|ACCEPTED + proof object| BT
    BT --> API
    BT --> UI
    BT --> TLOG
    TLOG -->|add checkpoint| WIT
    TLOG -->|QR: record + inclusion proof| PWA
    WIT -.->|pinned witness keys & cached checkpoint| PWA
```

### Component Breakdown

| # | Component | Responsibility | Planned Stack / Interface |
|---|---|---|---|
| 1 | **Ingest** | Polite crawling within fair-use limits, local caching by URL, CLML XML parsing, and source hashing | Python, `httpx`, `lxml`, SQLite cache |
| 2 | **Patch Compiler** | Parse amendment clauses into **Patch IR** JSON (`SUBSTITUTE_WORDS`, `OMIT_WORDS`, `INSERT_WORDS_AFTER/_BEFORE`, `REPEAL_PROVISION`, `INSERT_PROVISION`, etc.) using rules first and span-pointer LLM fallback | Rules (ReDoS-safe regex / `Lark`) + structured-output LLM (`IDs`, not strings) |
| 3 | **Patch Engine** | Deterministically apply Patch IR to provision XML trees and verify invariants **V1–V6** (with **V7–V8** in CI/benchmarking), failing closed with `ABSTAIN(reason)` | Python, `lxml`, token-level `difflib` / Myers diff |
| 4 | **Bitemporal Store** | Append-only storage across **valid time** (legal effect) and **record time** (ledger knowledge) supporting As-in-force (`Q1`), As-known (`Q2`), History (`Q3`), and Upcoming (`Q4`) queries | SQLite (or DuckDB) |
| 5 | **Transparency Log** | Canonicalize leaves, build SHA-256 Merkle tree, and publish Ed25519-signed checkpoints | Python (C2SP formats); optional Go `torchwood` cross-check |
| 6 | **Witnesses** | Independent cosigning services that verify log consistency across checkpoints to detect split-view attacks | `tlog-witness` service / Go `litewitness` |
| 7 | **API & MCP Server** | Expose dated provision queries, diffs, receipts, and `Cite-Check` for AI/web clients | Python, `FastAPI`, MCP server |
| 8 | **Web UI** | Interactive Time Machine slider, word-level diffs, click-through provenance panel, and upcoming changes | React, Vite, TypeScript |
| 9 | **Offline Verifier PWA** | Scan QR codes in airplane mode, fold Merkle inclusion proofs, check log + witness quorum signatures against pinned keys, and show a step-by-step verification trace | TypeScript, `@noble/curves`, `@noble/hashes`, Service Worker, Camera API |
| 10 | **Benchmark (`LexPatch-Bench`)** | Build split-by-instrument evaluation dataset and measure coverage, exact match, silent-error rate, collateral edits, and editorial lag | Python, `pandas`, `Hypothesis` |

### Verification Invariants (V1–V8)

A machine-applied version is only labelled `MACHINE-VERIFIED` if **V1–V6** pass:

- **V1 — Anchor uniqueness:** Target path exists and the anchor occurs unambiguously.
- **V2 — Structural validity:** Resulting XML tree validates with consistent numbering and unique IDs.
- **V3 — Verbatim words:** Every inserted or removed string matches a quoted span in the source amendment.
- **V4 — Diff-proof ("nothing else changed"):** Token-level `diff(before, after)` equals strictly the declared edit.
- **V5 — Cross-reference integrity:** Impacted/dangling references to amended or repealed provisions are tracked.
- **V6 — Temporal integrity:** Per-provision intervals are disjoint, contiguous, and ordered by `(commencement date, enactment order)`.
- **V7 — Differential check *(CI/Bench)*:** Compare against official consolidated text where available and classify mismatches.
- **V8 — Replay determinism *(CI/Bench)*:** Rebuilding from raw cached sources yields the identical state hash and Merkle root.

---

## CS Technologies, Standards & Foundations

### Languages & Core Libraries

- **Backend & Engine (Python):** `httpx`, `lxml`, `Lark` / ReDoS-safe regexes, `SQLite` (or `DuckDB`), `FastAPI`, `pandas`, `Hypothesis` (property-based testing), plus optional **Z3** (stretch SMT check for numeric/deadline conflicts).
- **Frontend & Offline Verifier (TypeScript):** `React` + `Vite` for the Time Machine UI; standalone offline-first **PWA** (Service Worker + Browser Camera API) using `@noble/curves` and `@noble/hashes` for browser-side Ed25519 and SHA-256 verification.
- **Cross-Check & Witnesses (Go, optional/P2):** `filippo.io/torchwood` and `litewitness` for independent C2SP transparency log and witness interoperability.

### Applied CS & Cryptographic Standards

| Domain | Technologies & Standards | Role in Statute Ledger |
|---|---|---|
| **Compiler Design & Neuro-Symbolic Safety** | Typed Patch IR (JSON Schema), deterministic AST/XML tree rewriting, span-pointer LLM contract | Constrains AI to pointer selection (`Q1`, `Q2`) so hallucinated legal text cannot enter the AST |
| **Formal Verification & Testing** | Token-level Myers/`difflib` diff-proofs, property-based testing (`Hypothesis`), differential testing, *(stretch)* Z3 SMT solver | Targets zero silent errors; proves no collateral text was modified |
| **Bitemporal Data Modelling** | Dual-axis SQL (`valid_from`/`valid_to` × `recorded_from`/`recorded_to`), append-only hash-chained rows | Auditable point-in-time legal queries without destructive overwrites |
| **Transparency Logs & Applied Crypto** | SHA-256 Merkle trees (`0x00` leaf / `0x01` node domain separation per **RFC 6962 / RFC 9162**), **RFC 8785** (JSON Canonicalization Scheme / JCS), **Ed25519** (**RFC 8032**), **C2SP** (`signed-note`, `tlog-checkpoint`, `tlog-cosignature`, `tlog-witness`) | Tamper-evident, append-only ledger with witness quorum anti-equivocation and reproducible root hashes |
| **Offline Verification & Compact Proofs** | **ISO/IEC 18004** binary QR payloads (~600 B compact mode, inspired by MTA-QR), installed PWA with Service Worker & pinned public keys | Offline cryptographic verification on mobile devices without trusting a live server |
| **Legal Data & AI Tooling** | UK `legislation.gov.uk` **CLML XML**, Atom feeds, **Akoma Ntoso** (`data.akn` / LegalDocML), **Model Context Protocol (MCP)** | Interoperable statutory ingestion and grounded legal citation checking (`Cite-Check`) |

---

## Planned Repository Structure

See [`plan.md`](./plan.md#85-repo-skeleton) for the full execution roadmap and planned layout (`src/ingest`, `src/patchlang`, `src/engine`, `src/ledger`, `src/api`, `src/web`, `src/verifier-pwa`, `src/bench`, and `tests/`).

---

## Disclaimers & Data Licensing

- **Not legal advice:** Statute Ledger is not legal advice and does not replace official legislative publishers. `MACHINE-VERIFIED` indicates that structural and diff invariants hold, not legal authority.
- **Source data licensing:** Target UK legislative data is planned to be derived from content available under the **Open Government Licence v3.0** from `legislation.gov.uk` (excluding dual-licensed material).
