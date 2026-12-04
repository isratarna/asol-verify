# Statute Ledger — Verified Law: Time-Travel, Provenance, Proof

> **Law that proves itself.** What the law says today, what it said on any past date, which amendment changed it, and whether *the copy in your hand* is the real one — verifiable offline from a QR code.

| | |
|---|---|
| **Plan version** | 1.0 — written 5 Dec 2026 |
| **Built from your shortlist** | LexPatch + Receipt (core), with ideas borrowed from GuidelineLint, Regex Doctor, Disagreement Mapper, Upgrade Oracle, Flywheel, Dry-Run, Aftershock, Dotproof (see §10.2) |
| **Target event** | A 24–72 h hackathon. Written for 48 h; §7 shows how to cut to 24 h or extend to 72 h |
| **Primary dataset** | UK legislation from legislation.gov.uk (Open Government Licence v3.0). Swap in your own country's laws via the adapter in §4.2 if you can read them |

**Legend:** ✅ checked against a source while writing this plan (see §15) · ⚠️ plausible but *verify in the first two hours* (checklist in §14) · 🎯 a target, never a result — do not present it as achieved until you have measured it.

**Short on time?** Read §1.1, §2.1–2.2, §3, §7 and §9.1.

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
12. [Ethics, legal and licensing](#12-ethics-legal-and-licensing)
13. [After the hackathon](#13-after-the-hackathon)
14. [First-two-hours verification checklist](#14-first-two-hours-verification-checklist)
15. [References](#15-references)

---

## 1. The real-life problem

### 1.1 The 31 December problem (your hero scenario)

On **1 January 2027** a headline employment right changes. For dismissals whose effective date of termination (EDT) falls on or after that date, the service needed to bring an ordinary unfair-dismissal claim drops from two years to six months, and the cap on the compensatory award is removed. [S9]

> ⚠️ Confirm on the primary source before it goes in a pitch. One law-firm summary cites the commencement regulations as SI 2026/559, made 26 May 2026; another still describes the exact date as unconfirmed. That disagreement between secondary sources is itself the problem Statute Ledger solves — and if the date moves, your system will show the move live.

**Sam**, an adviser at a local advice centre, takes two calls on the same morning:

- **Caller A** — 14 months' service, employment ends **30 Dec 2026**.
- **Caller B** — 14 months' service, employment ends **2 Jan 2027**.

Under the change, A and B can get *different* answers. (This ignores automatically-unfair dismissals, which have no service requirement, and the statutory-notice extension of the EDT in ERA 1996 s.97(2) — exactly the kind of detail a headline hides.) [S9]

To answer responsibly, Sam needs three things that today live in three different places:

1. the **exact wording** of the section *as in force on each date*;
2. the **amendment and commencement instrument** that changed it;
3. confidence that the PDF the employer forwarded is the **real text**, not an old or edited one.

**Before / after:**

| Question | Today | With Statute Ledger |
|---|---|---|
| What did the section say on 30 Dec 2026? | Find the right point-in-time page, compare by eye | Date slider, instant, with a highlighted word-level diff |
| Why did it change? | Hunt through the amending Act and commencement regulations | Click the changed words → amendment clause + commencement instrument + patch + check results |
| Is the text I was sent authentic? | Trust the sender | Scan the QR or paste the text → verified or red, **offline** |
| Is any amendment not yet reflected in the official text? | Read "unapplied effects" metadata | Machine-applied preview, clearly labelled, with proof it changed nothing else |
| Is this AI answer's quotation real *and current*? | Check by hand | Cite-Check: ✅ / ⚠️ superseded / ❌ per quote, per date |

### 1.2 Four gaps that nobody closes end-to-end

| Gap | What happens today | Evidence |
|---|---|---|
| **Currency** — "is this the law *now*?" | Consolidated text is produced by editors applying amendments by hand. The official site warns that revised text may not be fully up to date, and publishes known-but-unapplied effects as metadata. Effects are only applied to certain types of legislation. | ✅ [S4][S5] |
| **Time** — "what did it say on the day that matters?" | Point-in-time pages exist, but disputes turn on dates (EDT, offence date, tax year) and each snapshot is a separate document. Changes yet to be applied are visible only on the latest/prospective view — *not* on historic point-in-time views. | ✅ [S1][S5] |
| **Authenticity** — "is this copy real?" | PDFs, printouts and screenshots carry no verifiable link to an official record. Trust is by position ("it's on the .gov site"), not by proof. *We do not claim any official publisher is untrustworthy* — the point is that proof should not require trust, and most of the world's law is published by sites with weaker guarantees. | reasoning |
| **Accountability** — "can I check the AI's citation?" | People now ask chatbots about law. Lawyers have been sanctioned for filing AI-fabricated citations (*Mata v. Avianca*, 2023 — case law rather than statute, but the same failure mode). Nothing cheaply checks a quoted statute *as at a date*. | ✅ [S15] |

### 1.3 Who it is for

| Persona | Pain today | What they get | Success metric |
|---|---|---|---|
| Advice worker / paralegal ("Sam") | Needs exact wording at a date; time-poor | Time Machine, provenance, verified printable extract | Minutes → seconds to answer "what did s.X say on D?" |
| Small employer / HR ("Priya") | Forwards PDFs; unsure what applies when | Upcoming-changes view; verified copy | Fewer wrong-date decisions |
| Journalist / watchdog ("Leo") | Cannot see who changed what, when, through which vehicle | Provenance chain; diff between any two dates | Time to trace one change |
| Law student / researcher | Reconstructs history by hand | Time Machine + open benchmark dataset | Dataset reuse |
| Official publisher / registry | Wants provable integrity; consolidation backlog | Receipts, witnessing, gap-filler | Pilot interest |
| AI developer / legal-tech | Needs grounded, citable, dated statute text | API + MCP tool + Cite-Check | Hallucinated-citation catch rate |

### 1.4 Produce one original statistic

Judges remember a number they have not seen before, and the official data lets you compute one yourself in the first hours:

- **Editorial lag** — for each effect (amendment → target), the number of days between the date the change took legal effect and the date a revised version showing it was published. ⚠️ Uses the effects feed [S2] plus the publication log [S3]; confirm the fields exist as expected.
- **Backlog** — count and age of unapplied effects in your sampled Acts, from the XML metadata element that lists them. ✅ [S4]
- **Automatable share** — the fraction of effects that are plain word-level edits (substitute / omit / insert) versus structural changes. This sets your honest headline coverage number.

> If the lag turns out to be small, say so, and make **provability** the headline instead (receipts + zero silent errors). Never round up a statistic.

---

## 2. The solution

### 2.1 Five capabilities

| # | Capability | One-line description | Demo moment |
|---|---|---|---|
| C1 | **Time Machine** | Show any provision as in force on any date, with a word-level diff between dates and an "upcoming changes" list | Drag the slider across 31 Dec → 1 Jan; the diff lights up |
| C2 | **Provenance** | Click any changed words → the exact amendment clause, commencement instrument, patch, and check results | One click from "six months" to the clause that put it there |
| C3 | **Gap-Filler** | Machine-apply amendments the editors have not applied yet, labelled honestly, with proof that nothing else changed | A pending change appears with an amber/green label and a diff-proof |
| C4 | **Receipts** | Every provision version gets a Merkle-log receipt; a QR code carries the proof; an offline verifier checks it; witnesses prevent split histories | Phone in airplane mode scans → green; one character edited → red |
| C5 | **Cite-Check** *(P1)* | Paste an AI answer; every statute quotation is checked against the ledger at a chosen date; also exposed as an API / MCP tool | A quote that was true until last year gets flagged "superseded" |

### 2.2 Trust labels (the core UX idea)

Every version the system shows carries exactly one label. This is what makes the machine-applied text honest rather than risky.

| Label | Meaning | How produced |
|---|---|---|
| **EDITORIAL** | Matches the official consolidated text at that date | Fetched from the official point-in-time version |
| **MACHINE-VERIFIED** | We applied the amendment; all invariants V1–V6 (§4.4) pass; no official text exists yet to compare against | Compiler → engine → checks |
| **MACHINE-PROPOSED** | Plausible, but at least one non-fatal check failed; a human should review | Same pipeline; routed to the review queue |
| **ABSTAINED** | Could not be applied safely; a reason code is shown (ambiguous anchor, unsupported operation, …) | Engine refused |
| **DISAGREES** | Our output differs from the official text; classified (formatting, editorial lag, our bug, upstream error) | Differential check V7 |

"Verified" means *the invariants hold*. It never means "legally authoritative" — the official publisher stays the authority.

### 2.3 Design principles

1. **The LLM never writes legal words.** It may only choose an operation and point at quoted spans that already exist in the amendment text. The engine rejects anything else (§4.3).
2. **Abstain over guess.** Fail closed. The headline metric is the **silent-error rate** — outputs that pass every check yet are wrong — and the goal is zero.
3. **Every output ships with a proof object:** invariant results, a diff-proof, and a Merkle receipt.
4. **Standards over inventions:** CLML/Akoma Ntoso for law, C2SP formats for the log, RFC 8785 for canonical JSON, RFC 9162/6962 for the tree.
5. **Verify without trusting us:** offline verifier, pinned keys, independent witnesses, and a ledger anyone can rebuild from public data and get the same root hash.
6. **Honest scope:** 5–6 operation types, UK primary legislation first.

### 2.4 Non-goals

- Not legal advice, and not a replacement for official publishers.
- Not a general legal chatbot.
- Not "blockchain": one writer, no consensus needed, far cheaper, and standard (a transparency log).
- Not all of the world's law. Three to five Acts for the demo, a few hundred effects for the benchmark.

### 2.5 Prior art and honest positioning

State this openly in the pitch; judges respect it and it pre-empts the "this already exists" question.

| Existing work | What it does well | What it does not do | What we add |
|---|---|---|---|
| legislation.gov.uk editorial consolidation, effects data, point-in-time versions [S1–S5] | Authoritative, open, structured; our data source | Application is manual; unapplied effects are only listed; no cryptographic proof | Machine-applied gap-filler with labels; receipts; provenance UI |
| Akoma Ntoso / LegalDocML, drafting tools such as LEOS | Standard markup, including amendment markup at drafting time | Not an after-the-fact applier of published amendment text | We emit/consume AKN where available (the API serves `data.akn` [S3]) |
| Rules as Code | Executable logic of rules | Solves a different problem (logic, not versioned text) | Complementary; our text layer could feed it |
| "Law in git" hobby projects ⚠️ | Version history of law texts | Survey before claiming novelty; typically no provable provenance | Bitemporal + proof |
| Transparency logs (Certificate Transparency, Go checksum database, Sigsum) [S10–S13] | Proven design for append-only, witnessed records | Applied to certificates and modules, not law | Apply the pattern to legal text |
| MTA-QR (Hurst, 2026) [S12] | QR codes carrying Merkle inclusion proofs, offline verification | Not about law, no amendment engine | Closest prior art for the QR part — cite it and build on the same ideas |
| General LLM legal assistants | Fluent answers | No verifiable provenance; may quote outdated text | Cite-Check and verified grounding |

---

## 3. Why this can win

### 3.1 Rubric map (adapt to the real judging criteria on day 1)

| Typical criterion | What judges look for | Your evidence | Artifact |
|---|---|---|---|
| Problem and impact | Real, current, personal | The 31 Dec story; two user quotes; the lag statistic | Slide 1–2, interview quotes |
| Technical depth | Hard parts actually built | Compiler + deterministic engine + bitemporal store + transparency log + witnesses + offline verifier | Architecture slide, repo |
| Novelty | Not a wrapper | Span-pointer LLM contract, "nothing else changed" proof, law-specific receipts | §2.5 table |
| Rigour | Measured, with baselines | Benchmark with LLM-only baseline, ablations, silent-error rate | Results slide |
| Execution and demo | Works live | Offline phone verification, tamper test, time slider | 3-minute demo |
| Feasibility and path to use | Could this ship? | Open data, open standards, a publisher pilot ask | Next-steps slide |
| Responsible AI | Safe failure | Abstention, labels, disclaimers, no free-text LLM output | Trust-model slide |
| Presentation | Clear story | One hero scenario from first line to last | Script §9.1 |

### 3.2 Wow moments, ranked by effort

| Moment | Wow | Effort | Priority |
|---|---|---|---|
| Time slider + word-level diff on the 31 Dec change | High | Low | P0 |
| Click-through provenance (words → clause → commencement) | High | Medium | P0 |
| Airplane-mode QR verification, then a one-character tamper turns it red | High | Medium | P0 |
| Benchmark chart: pipeline vs LLM-only, with silent errors | High (technical judges) | Medium | P0 |
| Upcoming-changes countdown ("27 days: s.108 changes") | Medium-high | Low | P1 |
| Cite-Check flags a quote as superseded | High (2026 audience) | Medium | P1 |
| Split-view attack caught by witnesses | Medium (crypto judges) | Medium | P1 |
| Flywheel chart: coverage rises as human fixes become rules | Medium | Medium | P1 |

### 3.3 Pitch angle by hackathon theme

| If the theme is… | Lead with… |
|---|---|
| Civic tech / access to justice | The 31 Dec story and Sam's two calls |
| AI trust / safety | "The LLM never writes legal words" + Cite-Check |
| Security / cryptography | Transparency log, witnesses, offline receipts |
| Open data / GovTech | Editorial-lag statistic and the pilot ask to publishers |
| Open-ended | The 31 Dec story, then show all four in 3 minutes |

### 3.4 What would sink the project, and the counter

| Failure mode | Counter |
|---|---|
| Demo breaks on stage | Pre-cached data, local fallback, recorded video (§9.4) |
| Scope explosion | P0 list is frozen at H0; cut order in §7 |
| "LLM wrapper" perception | Open with the invariants and the zero-silent-error design, not the model |
| Over-claiming legal authority | Labels, disclaimers, "not legal advice" on every screen |
| Unverifiable numbers | Reproducible benchmark script, frozen test split, published root hash |

---
## 4. Architecture

### 4.1 Diagram

```
        legislation.gov.uk  (CLML / AKN XML, effects feeds, point-in-time versions)
                          |  polite crawl + local cache  (OGL v3.0, fair-use limits)
                  +-------v--------+
                  | 1. INGEST      |  raw XML, effects, source hashes
                  +-------+--------+
   amendment text         |            target provision tree
        +-----------------+----------------------+
 +------v--------------+                         |
 | 2. PATCH COMPILER   |  rules first; LLM fallback that may ONLY point at
 |                     |  quoted spans (never writes legal words)
 +------+--------------+                         |
        |  Patch IR (JSON)                        |
 +------v-----------------------------------------v---+
 | 3. PATCH ENGINE (deterministic) + INVARIANTS V1-V8  |--> ACCEPT(label) | ABSTAIN(reason)
 +------+----------------------------------------------+
        |  versions + proof objects
 +------v--------------+          +------------------------+
 | 4. BITEMPORAL STORE |--------->| 5. TRANSPARENCY LOG    |  Merkle tree,
 +---+-------------+---+          |    signed checkpoints  |  RFC 9162 hashing
     |             |              +-----------+------------+
 +---v--------+ +--v-----------+              | add-checkpoint
 | 8. WEB UI  | | 7. API / MCP |      +-------v--------+
 | time       | | cite-check   |      | 6. WITNESSES xN|  cosign only if consistent
 | machine    | +--------------+      +----------------+
 +------------+
                         QR (record + inclusion proof)
                                  |
                          +-------v----------------+
                          | 9. OFFLINE VERIFIER    |  PWA, pinned keys, cached checkpoint
                          +------------------------+
```

### 4.2 Components and contracts

Agree these interfaces in the first hour so tracks can work in parallel.

| # | Component | In → Out | Suggested tech | Done when |
|---|---|---|---|---|
| 1 | Ingest | URIs + dates → cached XML, effects, source hashes | Python, httpx, lxml, SQLite cache | `make fetch` rebuilds the corpus from cache |
| 2 | Patch compiler | Amendment text → Patch IR | Rules (regex/Lark) + LLM fallback with JSON-schema output | Supported ops parse; IR validates against schema |
| 3 | Patch engine | Tree + IR → new tree **or** ABSTAIN(reason) | Python, lxml | Invariants run; golden tests pass |
| 4 | Bitemporal store | Accepted patches → versions | SQLite (or DuckDB) | As-of, as-known-at, history, upcoming queries |
| 5 | Transparency log | Versions → Merkle tree + signed checkpoints | Python first, using C2SP formats; Go torchwood for cross-checks [S11] | Root hash reproducible |
| 6 | Witnesses | Checkpoints → cosignatures | Small service following tlog-witness, or litewitness [S10][S11] | Two witnesses cosign; a forked checkpoint is refused |
| 7 | API / MCP | Queries → JSON + receipts | FastAPI; MCP server | Three tools: `get_provision`, `verify_quote`, `diff` |
| 8 | Web UI | API → Time Machine | React + Vite | Slider, diff, provenance, upcoming changes |
| 9 | Verifier PWA | QR payload + pinned keys → verdict + trace | TypeScript, `@noble/curves`, `@noble/hashes`, camera API, service worker | Works in airplane mode on a real phone |
| 10 | Bench | Effects → dataset + metrics | Python, pandas | `make bench` prints the tables in §6 |
| 11 | Adapter *(stretch)* | Other jurisdiction → internal tree | AKN importer | One non-UK sample loads end to end |

**Adapter interface** (so another country's laws can be swapped in): `fetch_instrument(id, date)`, `list_amendments(id)`, `parse_to_tree(xml)`, `canonical_text(node)`.

### 4.3 Patch IR and the "span-pointer" contract

The LLM's only job is to turn an amendment clause into a small JSON object. It may not produce legal wording. The prompt shows the clause with each quoted span replaced by an ID (`[[Q1]]`, `[[Q2]]`), and the output schema accepts **IDs, not strings**.

```json
{
  "ir_version": 1,
  "patch_id": "p_<hash>",
  "source": {
    "instrument": "ukpga/2025/<n>",
    "provision": "section/<n>/<subsection>",
    "text_sha256": "<hash of the amendment text>",
    "quotes": [
      { "id": "Q1", "text": "two years", "span": [112, 121] },
      { "id": "Q2", "text": "six months", "span": [133, 143] }
    ]
  },
  "target": { "instrument": "ukpga/1996/18", "path": ["section-108", "subsection-1"] },
  "op": "SUBSTITUTE_WORDS",
  "args": { "old": "Q1", "new": "Q2", "occurrence": "only" },
  "effective": {
    "valid_from": "2027-01-01",
    "commencement": { "instrument": "uksi/2026/559", "provision": "reg/<n>" },
    "extent": ["<territory codes>"]
  },
  "provenance": { "method": "rule", "rule_id": "subst_words_v1", "model": null }
}
```

> Illustrative only. Copy the real clause text, section numbers and instrument numbers from the sources on day 1 ⚠️, and confirm how quoted text is marked up in the XML.

**Why this matters:** because `old` and `new` are IDs of spans that already exist in the amendment, the engine can prove every inserted or removed word came from the law itself. A hallucinated word has nowhere to enter.

**Operation catalogue**

| Op | Typical phrasing | Engine behaviour | Priority |
|---|---|---|---|
| `SUBSTITUTE_WORDS` | "for ‘X’ substitute ‘Y’" | Replace the one occurrence of X in the target node | P0 |
| `OMIT_WORDS` | "omit ‘X’" | Remove X (one occurrence) | P0 |
| `INSERT_WORDS_AFTER` / `_BEFORE` | "after ‘X’ insert ‘Y’" | Insert Y next to the anchor X | P0 |
| `REPEAL_PROVISION` | "Section N is repealed" | End the provision's validity | P0 |
| `INSERT_PROVISION` | "after subsection (2) insert— (2A) …" | Add a node with the quoted block | P0 |
| `SUBSTITUTE_PROVISION` | "for subsection (1) substitute— …" | Replace the node's content | P1 |
| `GLOBAL_SUBSTITUTE` | "in each place where it occurs, for ‘X’ substitute ‘Y’" | Replace all occurrences; record the count | P1 |
| Heading edits | "in the heading, …" | Same ops targeting the heading node | P1 |
| `SUBSTITUTE_RANGE` | "for the words from ‘A’ to ‘B’ substitute …" | Resolve two anchors; replace the span between | P2 |
| Renumbering, savings, transitional provisions | various | **ABSTAIN** with reason code, route to review queue | — |

**Rule parser first.** Write rules for the P0 phrasings, measure coverage, and call the LLM only for what remains. Reporting "rules-only X%, with fallback Y%" is a result in itself. If you write the rules as regexes, lint them for catastrophic backtracking or use an automaton-based engine — a nice nod to the Regex Doctor idea.

**Edge cases to list on a slide as "known hard"**: several amendments to the same provision on the same day; amendments to amendments (ordering and dependencies); savings and transitional provisions; territorial extent; prospective versions; provisions commenced in stages.

### 4.4 The verification stack (invariants)

Every patch result must pass V1–V6 to be labelled MACHINE-VERIFIED. V7 and V8 run in CI and in the benchmark.

| # | Invariant | Definition | What it catches (use for ablations) |
|---|---|---|---|
| V1 | Anchor uniqueness | Target path exists; anchor occurs exactly once (or the op says "each place", and the count is recorded) | Ambiguous or misplaced edits |
| V2 | Structural validity | Result tree validates; numbering sequence consistent; no duplicate IDs | Malformed insertions |
| V3 | Verbatim words | Every inserted/removed string equals a quoted span from the amendment | LLM-invented wording |
| V4 | **Diff-proof: nothing else changed** | Token-level diff(before, after) equals exactly the declared edit — any extra changed token fails | Collateral edits, dropped text |
| V5 | Cross-reference integrity | References to changed/repealed provisions are listed; dangling ones flagged | Orphaned references |
| V6 | Temporal integrity | Per provision, version intervals are disjoint and contiguous; patches ordered by (commencement date, enactment order) | Overlaps, gaps, wrong ordering |
| V7 | Differential vs official | Where official text exists at that date, compare; classify mismatches | Systematic engine errors |
| V8 | Replay determinism | Rebuilding from the raw cache gives the same state hash and Merkle root | Hidden nondeterminism |

V4 is the same idea as "prove nothing else changed" from your Regex Doctor concept, applied to law. V7 treats the official text as a black-box oracle and classifies every disagreement — the spirit of Disagreement Mapper.

### 4.5 Bitemporal model

Two time axes: **valid time** (when the text was or will be in force) and **record time** (when the ledger learned it). This is what lets you answer both "what did s.108 say on 30 Dec 2026?" and "what did *we* believe about that on 1 Oct 2026?".

```sql
CREATE TABLE provision_version (
  version_id     TEXT PRIMARY KEY,    -- sha256 of the canonical record
  provision_id   TEXT NOT NULL,       -- e.g. 'ukpga/1996/18/section/108/1'
  text_canon     TEXT NOT NULL,
  valid_from     DATE NOT NULL,
  valid_to       DATE,                -- exclusive; NULL = open-ended
  recorded_from  TIMESTAMP NOT NULL,
  recorded_to    TIMESTAMP,           -- NULL = currently believed
  label          TEXT NOT NULL,       -- EDITORIAL | MACHINE-VERIFIED | MACHINE-PROPOSED | ABSTAINED
  patch_ids      TEXT NOT NULL,       -- JSON array
  prev_version   TEXT,                -- hash chain per provision
  log_index      INTEGER              -- position in the transparency log
);
```

| Query | Meaning | Filter |
|---|---|---|
| Q1 As-in-force | Text on date D, latest knowledge | `valid_from <= D < valid_to` and `recorded_to IS NULL` |
| Q2 As-known | Text on date D as known at time T | Q1 plus `recorded_from <= T < recorded_to` |
| Q3 History | All versions of a provision | order by `valid_from` |
| Q4 Upcoming | Changes with `valid_from` after today | drives the countdown view |

**Corrections never overwrite.** Close `recorded_to` on the old row, insert a new one, and append a new leaf to the log. The old leaf stays — that is what makes the history auditable.

### 4.6 Transparency log and receipts

**Canonical text.** Concatenate the text nodes of the provision subtree in document order, keep structural numbers, apply Unicode NFC, collapse whitespace, separate paragraphs with `\n`, and exclude editorial footnote/commentary elements. ⚠️ Define this precisely by hour 6 and freeze it — changing it later changes every hash. Commit about 20 `(input → hash)` golden vectors.

**Leaf.** The canonical JSON (RFC 8785) of:

```json
{ "v": 1, "provision_id": "...", "text_sha256": "...", "valid_from": "...", "valid_to": "...",
  "label": "...", "patch_ids_sha256": "...", "prev_version": "...", "source_hashes": ["..."] }
```

**Tree.** Hash leaves as `SHA-256(0x00 || leaf)` and interior nodes as `SHA-256(0x01 || left || right)` (RFC 6962/9162 style). Publish a **signed checkpoint** after each ingest batch, in the C2SP tlog-checkpoint format signed with Ed25519: origin line, tree size, base64 root hash. [S10]

```
statute-ledger.example/log/v1
12483
<base64 root hash>

— statute-ledger.example/log/v1 <key hash + log signature>
— witness-1.example <key hash + timestamped cosignature>
— witness-2.example <key hash + timestamped cosignature>
```

**Witnesses.** Two or three independent processes, each with its own key. A witness cosigns a checkpoint only after checking it is consistent with the last one it saw. [S10] The verifier requires the log signature plus a quorum (for example 2 of 3). Demo attack: the operator tries to present two different trees of the same size; the second never gets cosigned; the verifier rejects it.

**QR payload (compact mode).** The QR carries the record and the proof; the signed checkpoint is cached on the verifier device. [S12]

| Field | Size | Note |
|---|---|---|
| format version, mode | 2 B | mode 1 = compact (checkpoint cached); mode 0 = portable (embeds the signed checkpoint) |
| provision_id | ≤ 48 B | dictionary-code common prefixes |
| valid_from / valid_to | 2 × 3 B | days since a fixed epoch |
| text_sha256 | 32 B | hash of the canonical text |
| leaf_index, tree_size | ≤ 10 B | varints |
| inclusion proof | n × 32 B | n = ⌈log₂ tree_size⌉; a ledger under 65,536 leaves needs at most 16 hashes (512 B) |
| checkpoint reference | 8 B | root-hash prefix to select the cached checkpoint |

Compact mode lands around 600 B. QR version 40 in byte mode holds roughly 2.9 KB at level L, 2.3 KB at M, 1.7 KB at Q and 1.3 KB at H (ISO/IEC 18004; confirm with your encoder), but phones scan large codes unreliably from paper and screens — **aim for ≤ 700 B**, level M, and test on three phones. Portable mode adds a signed checkpoint with cosignatures and is a bonus; check whether the C2SP `tlog-proof` format fits and is stable before adopting it ⚠️ [S11].

**Verification algorithm (show it as a numbered trace in the UI):**

1. Parse the payload and check the format version.
2. Rebuild the leaf from the record fields; compute the leaf hash.
3. Fold the inclusion proof to a root for the stated tree size.
4. Find the checkpoint for (tree size, root) in the local cache (or in the payload, in portable mode).
5. Verify the log's Ed25519 signature on the checkpoint.
6. Verify at least *k* witness cosignatures against pinned witness keys.
7. Compute freshness from the checkpoint timestamp and show a badge.
8. If the user supplied text (paste or OCR): canonicalise it, hash it, compare with `text_sha256`. Otherwise display the cached canonical text for that hash.
9. Show verdict + the full trace; any failed step turns the result red and names the step.

**Trust bootstrap.** The log key and witness keys ship **pinned inside the PWA** and are printed on a one-page "trust card" in the README. The QR carries data, not a link to an unknown site, so a phishing page cannot impersonate a verdict without the pinned keys. Run the verifier as an installed PWA with a service worker; test camera access on HTTPS or localhost.

**Authentic is not the same as current.** Offline verification proves "this text was recorded as in force for [valid_from, valid_to) as of checkpoint time T". It cannot prove nothing newer exists. Always show T, and offer "check for a newer version" when online.

**Reproducible build.** `make reproduce` rebuilds the ledger from the cached raw data and prints the root hash. Put that hash in the README. Anyone who rebuilds from public data should get the same root — a strong trust story judges can check.

### 4.7 Threat model

| Attacker | Goal | Defence | Residual risk |
|---|---|---|---|
| Forger of printed or forwarded copies | Pass off altered text | Hash of canonical text must match the leaf; proof must fold to a witnessed root | A forger can still avoid showing a QR at all — verification is opt-in |
| Operator rewriting history | Change a past version | Append-only log; inclusion and consistency proofs; witnesses | Detection requires someone to check; run a monitor script |
| Operator split view | Show different histories to different people | Witness cosignature quorum | Fails if the quorum of witnesses collude |
| Stale-proof replay | Present an old valid receipt as current | Validity interval + checkpoint timestamp shown; online freshness check | Offline use cannot detect newer versions |
| Phishing verifier | Fake green tick | Pinned keys in an installed PWA; QR carries no URL | User uses a lookalike app |
| Compromised log key | Forge future entries | Key rotation plan; witnesses reject inconsistent histories | Entries after compromise may be forged until rotation |
| LLM hallucination in compilation | Wrong legal wording | Span-pointer contract (V3), diff-proof (V4), abstention | Mis-targeting the *right words in the wrong place* — covered by V1/V4/V7; measure it |
| Poisoned or wrong upstream data | Propagate errors | Record source hashes; differential check V7; we are a mirror, not the authority | Upstream errors can be mirrored faithfully |
| Rate-limit or block | Stop ingestion | Cache, bulk datasets, polite crawling | Mid-hackathon block — see §5.2 |

---

## 5. Data plan

### 5.1 Sources and endpoints

All ✅ from the official documentation [S1–S4], except where marked.

| Need | How |
|---|---|
| Whole instrument as XML (CLML) | Append `/data.xml` to the instrument URI, e.g. `/ukpga/1985/67/data.xml` |
| Point-in-time version | Put the date in the URI, e.g. `/ukpga/1985/67/2003-04-01/data.xml` |
| Akoma Ntoso | `data.akn` alternate links are advertised in the Atom feeds |
| Effects (changes to legislation) | The changes feeds, e.g. `/changes/affected/<type>/<year>/<number>/affecting/<type>/<year>/<number>/data.feed`; each entry is one effect |
| Unapplied effects | A metadata element in the XML lists effects not yet applied |
| Publication log | Atom feed of version publications — basis for the editorial-lag statistic |
| Bulk effects data | "Legislative Amendments" downloads on research.legislation.gov.uk (core item and core interpretation datasets) [S8] |

⚠️ One third-party client library reports that direct section-level `/data.xml` URLs return 404, while the official documentation describes section URLs. Test early and fall back to fetching the whole instrument and slicing locally.

### 5.2 Polite crawling (this can block you mid-hackathon)

- ✅ The official fair-use policy sets a limit of **1,500 requests per 5 minutes, per user (not per IP)**; the separate reuse documentation states 3,000 per 5 minutes per IP. **Design for the stricter number.** Follow robots.txt and any crawl-delay, and identify yourself with a descriptive User-Agent including a contact. [S6]
- Cache every response on disk keyed by URL; never fetch twice.
- Prefer the bulk effects datasets over crawling effects one by one. [S8]
- Plan one crawl of a fixed list of instruments, then work offline from cache.
- Check the event rules on pre-collected data before kickoff (§8.1).

### 5.3 Licensing

✅ Content is under the **Open Government Licence v3.0** with attribution. Use the site's suggested attribution ("Derived from content available under the Open Government Licence v3.0 from legislation.gov.uk") and put it in the UI footer, README and NOTICE file. Some content is dual-licensed (EU-derived material; pre-1987 secondary legislation contributed by a commercial publisher with its own attribution line) — **avoid those in the demo corpus**. [S7]

### 5.4 Corpus tiers

| Tier | Purpose | Contents |
|---|---|---|
| **G — Golden path** | The live demo | Employment Rights Act 1996: ss.92, 97, 108, 124 and the amendments to them from the Employment Rights Act 2025 and its commencement regulations (⚠️ confirm section numbers) |
| **B — Benchmark** | Numbers for the results slide | 300–1,000 effects of types "words substituted / omitted / inserted", "repealed", "inserted" across 10–20 Acts of different ages |
| **S — Stress** | "Known hard" slide | One heavily amended Act, sampled; plus a handful of multi-amendment-same-day cases |

Choose Acts only after counting their effects ⚠️: you want variety in age, drafting style and operation type, and enough amendments with official before/after text.

### 5.5 Building the benchmark ("LexPatch-Bench")

1. For each Act in tier B, list effects from the changes feeds (or the bulk dataset); keep applied effects of the supported types with known commencement dates.
2. For each effect, fetch the amending provision text, and the target provision at the day before and the day of commencement.
3. Normalise both texts with the canonicalisation rules in §4.6.
4. Store triples `(amendment text, before, after, effect metadata)`.
5. Split **by amending instrument** (not randomly) into train / test so rules are never tuned on test.
6. Mark composite cases (several effects on one provision on one day) and report them separately.

Publish the dataset and a dataset card (source, licence, build script, known gaps). It is a contribution on its own.

---

## 6. Evaluation plan

### 6.1 Metrics

| Metric | Definition | Why it matters |
|---|---|---|
| Coverage | Share of test effects that end MACHINE-VERIFIED or MACHINE-PROPOSED | How useful |
| Exact-match accuracy | Of accepted outputs, share whose normalised text equals the official after-text | Correctness |
| **Silent-error rate** | MACHINE-VERIFIED outputs that differ from the official after-text, divided by all MACHINE-VERIFIED outputs | The headline safety metric — 🎯 zero |
| Abstention precision | Of abstentions, share where a permissive run (checks off) would have been wrong or the op is genuinely unsupported | Shows abstaining is right, not lazy |
| Collateral-edit rate (baseline) | Share of LLM-only outputs that change words outside the declared edit | Quantifies the risk you remove |
| Editorial lag | Days from commencement to publication of a revised version showing it | The original statistic (§1.4) |
| Proof size / verify time | Bytes in QR; milliseconds to verify on a phone | Feasibility |
| QR scan success | Successful scans across devices, paper and screen | Demo reliability |
| Time-to-answer | Median seconds for users to find a provision's text at a date, versus the official site | Impact |

### 6.2 Experiments

| ID | Experiment | Output |
|---|---|---|
| E1 | Coverage and accuracy by operation type, rules-only vs rules + LLM fallback | Table + bar chart |
| E2 | **Baselines:** (B1) LLM-only "rewrite the section" with the same model; (B2) rules-only; (B3) full pipeline | Table incl. silent-error and collateral-edit rates |
| E3 | Ablation: disable each invariant V1–V6 in turn; count wrong outputs that would have slipped through | "What each check buys" chart |
| E4 | Abstention taxonomy and precision | Pie/bar + examples |
| E5 | Disagreement analysis vs official text (V7): formatting / editorial lag / our bug / upstream error | Table with 3 worked examples |
| E6 | Flywheel: each human-reviewed abstention becomes a rule or test; track coverage over review count | Curve (even a small one) |
| E7 | Crypto and attack tests: every tamper case (flip a proof byte, change one character, swap checkpoint, forked tree) is rejected | N/N pass table |
| E8 | Mini user test with 3–5 people on the golden path | Time-to-answer and quotes |

### 6.3 Results template (fill in; do not pre-fill numbers)

| Method | Coverage | Exact-match | Silent errors | Collateral edits |
|---|---|---|---|---|
| B1 LLM-only | TBD | TBD | TBD | TBD |
| B2 Rules-only | TBD | TBD | TBD | n/a |
| B3 Full pipeline | TBD | TBD | TBD (🎯 0) | n/a |

### 6.4 Rigour rules

- Freeze the test split at hour 36 and never tune on it. Log each experiment with a git hash and seed.
- Report all runs, not the best one. State sample sizes next to every percentage.
- If the LLM-only baseline turns out strong on simple edits, say so and **shift the claim to what it cannot give: proofs, abstention and provenance.** An honest "baseline is good, ours is provable" beats an inflated gap.
- Classify mismatches before counting them as errors; many will be formatting or editorial lag.

### 6.5 Targets 🎯 (aims, not claims)

- Silent-error rate: 0 on the test split (if not, show each case and the invariant that would close it).
- Coverage: as high as honest abstention allows; report by operation type.
- Verification: under 100 ms on a phone; QR scan success at least 95% over your test matrix.
- Reproducibility: `make reproduce` yields the published root hash on a clean machine.

---
## 7. Scope and priorities

★ = required for a 24 h version. Everything is cut from the bottom of the table upwards.

| Priority | Item | Notes |
|---|---|---|
| **P0** | ★ Ingest golden path (tier G) + point-in-time versions | Cache everything on disk |
| **P0** | ★ Rule parser for `SUBSTITUTE_WORDS`, `OMIT_WORDS`, `INSERT_WORDS_AFTER` | Then `REPEAL_PROVISION`, `INSERT_PROVISION` |
| **P0** | ★ Patch engine with V1–V4 | V4 (diff-proof) is the star |
| **P0** | ★ Bitemporal store with Q1, Q3, Q4 | Q2 if time allows |
| **P0** | ★ Time Machine UI + provenance panel | Slider, diff, click-through |
| **P0** | ★ Merkle log + signed checkpoint + QR + offline PWA verifier | Tamper test included |
| **P0** | ★ Benchmark: B1 (LLM-only) vs full pipeline, even at ~100 effects | The numbers slide |
| **P0** | ★ README, threat model, 2-minute video | Judges read these |
| **P1** | Editorial-lag statistic (§1.4) | Cheap and memorable — **do it by hour 10** |
| **P1** | LLM fallback with the span-pointer contract | Rules-only is an acceptable honest version |
| **P1** | V5 cross-reference check, V6 temporal integrity | |
| **P1** | Two or three witnesses + split-view attack script | |
| **P1** | Cite-Check (UI box + REST endpoint) | |
| **P1** | Human review queue → "flywheel" chart | Borrowed from your Flywheel idea |
| **P2** | MCP server with `get_provision` and `verify_quote` | Strong for AI-themed events |
| **P2** | Portable QR mode; `tlog-proof` compatibility | Only if the spec looks stable ⚠️ |
| **P2** | Go cross-check of the log using torchwood [S11] | Gives interop evidence |
| **P2** | Z3 check for numeric/deadline conflicts ("14 days" vs "21 days") | Your GuidelineLint idea; keep tiny |
| **P2** | Second-jurisdiction adapter | Proves it is not UK-only |
| **P3** | Dry-run of a Bill (apply a pending Bill's amendments to current law) | Needs bill text data ⚠️ |
| **P3** | Accessible export (large-print / braille-ready) of verified text | Dotproof flavour |
| **P3** | Post-quantum checkpoint signatures | Mentioned in §13 only |

**Variants.** *24 h:* ★ items only, golden path plus a ~100-effect benchmark, one witness explained rather than built, one tested phone. *48 h:* P0 + most of P1. *72 h:* add MCP, the Go cross-check and the second-jurisdiction adapter.

**Cut order when behind:** MCP → Z3 → adapter → Cite-Check → witnesses (keep one, explain the rest) → LLM fallback (ship rules-only, honestly) → V5. **Never cut:** the golden-path Time Machine, provenance, benchmark numbers, offline verification, the tamper demo.

---

## 8. Execution plan

### 8.1 Before kickoff

**Read the rules (30 minutes, highest value).** Confirm: whether pre-collected data and pre-written code are allowed; team size; AI tools allowed and disclosure requirements; required licence; judging criteria and weights; demo format and length; submission deadline and platform. Re-weight §3 accordingly. If pre-written code is forbidden, restrict yourself to learning and throwaway spikes.

**Tracer-bullet spikes (throwaway repo, ~1 h each):**

| Spike | Proves |
|---|---|
| T1 Fetch one Act and one point-in-time version; parse with lxml | Data access and parsing |
| T2 Apply one hand-written patch; print a token-level diff | The engine idea and V4 |
| T3 Tiny Merkle tree: leaves, root, inclusion proof; check against published test vectors | The crypto basics |
| T4 Static page that verifies one hard-coded proof offline in a phone browser | PWA and camera risks |
| T5 Five-minute LLM call that returns IDs, not strings | The span-pointer contract |

**User validation (do before kickoff if allowed; otherwise in the first 10 hours).** Book two or three 15-minute calls — an adviser or paralegal, a law student, a journalist or an HR generalist. Questions:

1. The last time you needed to know what a law said on a specific past date, what did you do and how long did it take?
2. How do you decide that a PDF or notice of a law is genuine?
3. When do you rely on commentary instead of the primary text, and why?
4. Have you used an AI assistant for a legal question? What would make you trust its citation?
5. What would "proof" need to look like before you would forward it to a client?

Record quotes (with permission). One real sentence from a real user is worth a slide of statistics.

**Logistics:** two phones with different OS/browser, a printer for QR test prints, an LLM API key with a spending cap, a cheap domain or hosting, and a laptop-local fallback of everything.

### 8.2 The 48-hour schedule

Assumes about 36 working hours and two sleep blocks of 5–6 hours. Teams run the three tracks in parallel; a solo builder runs them in sequence and drops P1 items first.

| Hours | Track A — Compiler, engine, bench | Track B — Ledger, crypto, verifier | Track C — UI and story | Gate |
|---|---|---|---|---|
| 0–2 | Run §14 checklist; fetch golden path | Agree canonical text and leaf formats; repo skeleton | Re-weight rubric; start interview calls; design tokens | |
| 2–8 | CLML → tree; rule parser for 3 ops; engine + diff-proof | JCS, Merkle tree, inclusion proofs, test vectors | Time Machine skeleton; confirm the 31 Dec facts on the primary source | **G1 (H8):** one real amendment applied and matches the official after-text |
| 8–20 | Benchmark builder; split; B1 baseline; first numbers; add `REPEAL` and `INSERT_PROVISION`; lag statistic | Bitemporal store and queries; signed checkpoints | Slider, diff view, provenance panel on the golden path | **G2 (H20):** ≥ 100 effects evaluated, first results table |
| 20–32 | LLM fallback; abstention taxonomy; ablations E3; review queue | QR payload; PWA verifier; offline phone test; tamper tests | Upcoming-changes view; Cite-Check prototype | **G3 (H32):** offline QR verification works on a real phone |
| 32–40 | **Freeze test split at H36**; final benchmark run; charts | Witnesses; split-view attack script; reproducible build | Integration; accessibility pass; copy and labels | **G4 (H40): feature freeze** |
| 40–46 | Benchmark card; limitations | Threat model doc; trust card | README; deck; **record backup demo video by H44**; three rehearsals; test with 3 people | **G5 (H44):** backup video exists |
| 46–48 | Fix at most the top 3 bugs | Final root hash in README | **Submit with at least 2 h of buffer**; rehearse | |

**Gate rule:** if a gate is missed by more than 3 hours, cut the next item in §7 immediately rather than sliding the schedule.

### 8.3 Team roles

| Team size | Split |
|---|---|
| 1 | Sequence A → B → C. Ship P0 only; build P1 items only after G3 |
| 2 | Person 1: Track A. Person 2: Tracks B + C, with C handled in the final third |
| 3 | A, B, C as above |
| 4 | A, B, C, plus a "research and pitch" role: interviews, lag statistic, deck, Q&A prep, submission text |

### 8.4 Stack decision rule

| Situation | Choose |
|---|---|
| Solo or 2 people | Python for compiler, engine, store, log and API; TypeScript only for the PWA verifier. Use C2SP formats from the start so a Go cross-check is possible later |
| 3+ people with a Go-comfortable member | Add Go for log and witnesses using torchwood/litewitness [S11] for interoperability evidence |
| Weak front-end skills | A simple React + Vite page; use a ready component for the diff view; spend the time on the verifier |

**Do not invent cryptographic primitives or formats.** Use Ed25519 and SHA-256 from reputable libraries and the C2SP formats; compare your Merkle code against published test vectors.

### 8.5 Repo skeleton

```
statute-ledger/
  README.md            # problem, demo GIF, how to run, root hash, trust card
  LICENSE              # code licence (check the event's requirement)
  NOTICE.md            # OGL v3.0 attribution
  docs/
    architecture.md  threat-model.md  benchmark-card.md  ethics.md  pitch/
  data/                # cache (git-ignored) + small committed fixtures
  src/
    ingest/            # fetch, cache, CLML parsing
    patchlang/         # IR schema, rules, llm_fallback, normalise
    engine/            # apply, invariants V1-V6, diffproof
    ledger/            # store, canonical, merkle, checkpoint, witness
    api/               # FastAPI app, cite-check, MCP server
    web/               # React time machine
    verifier-pwa/      # TypeScript offline verifier + pinned keys
    bench/             # dataset builder, evaluation, baselines, report
  tests/
    golden/ property/ vectors/ attacks/
  Makefile             # fetch | bench | reproduce | demo | attack
```

### 8.6 Definition of done (acceptance tests)

1. `make demo` starts everything locally with no network.
2. The golden-path change appears at the correct date in the slider and the diff shows exactly the changed words.
3. Clicking the changed words opens the amendment clause, commencement instrument, patch IR and all check results.
4. For every benchmark effect the pipeline returns a label; **no output is labelled MACHINE-VERIFIED while failing V1–V4**.
5. `make bench` prints the §6.3 tables from a clean checkout.
6. `make reproduce` prints the root hash published in the README.
7. A printed QR verifies green on two phones in airplane mode.
8. Each attack in `tests/attacks/` (flip one proof byte, change one character, swap the checkpoint, forked tree) is rejected with the failing step named.
9. README, threat model, benchmark card and limitations are committed.
10. A backup demo video exists and plays offline.

---

## 9. Demo, pitch and submission

### 9.1 The 3-minute demo script

Adapt "today" if the event falls after 1 Jan 2027: the same story works as "the law changed on 1 January — here is exactly how".

| Time | Screen | Say |
|---|---|---|
| 0:00–0:20 | Title card with Caller A / Caller B | "Two people, 14 months' service, dismissed two days apart. One may have a claim, one may not — because the law changes on 1 January. Today no one can quickly show you the exact text, the amendment, or whether the PDF in your inbox is real." |
| 0:20–0:50 | Four-gap slide + lag statistic | "Four gaps: currency, time, authenticity, accountability. We measured the first one: [your lag number]." |
| 0:50–1:30 | Time Machine on s.108 | Drag across 31 Dec → 1 Jan; diff shows "two years → six months". Click the words: amendment clause, commencement instrument, patch, green checks. "Every change traces to a clause." |
| 1:30–1:55 | Results slide | "We tested on [N] real amendments. The pipeline: [coverage], zero silent errors. LLM-only was wrong or changed other words in [x]%. Where we can't prove it, we abstain and say why." |
| 1:55–2:35 | Phone in airplane mode | Scan the printed section: green with the trace. Edit one character in pasted text: red, step 3 failed. Flash the split-view attack caught by witnesses. |
| 2:35–2:50 | Cite-Check | Paste an AI answer with a superseded quote: flagged "was true until 31 Dec 2026". |
| 2:50–3:00 | Close | "Open data, open standards, rebuildable by anyone. Law that proves itself. We're looking for a publisher to pilot it." |

### 9.2 Deck outline (8 slides)

1. The 31 December story. 2. Four gaps + your statistic. 3. What it does (five capabilities in one visual). 4. Live demo (placeholder). 5. How it works: the pipeline and "the LLM never writes legal words". 6. Results: table, silent-error highlight, baseline comparison. 7. Trust model: threats, witnesses, limits. 8. Impact, roadmap, ask (pilot with a publisher; contributors).

### 9.3 Q&A cheat sheet

| Question | Answer |
|---|---|
| Isn't legislation.gov.uk already doing this? | It's our data source and it's excellent. Editors apply amendments by hand and list the unapplied ones; we add a labelled machine-applied preview, provenance, and cryptographic receipts — complementary, and we'd love to upstream ideas. |
| Can an LLM be trusted with law? | It never writes legal words. It only points at quoted spans in the amendment; a deterministic engine applies the change and proves nothing else changed, or it abstains. |
| Why a Merkle log and not a blockchain? | One writer, no consensus needed, far cheaper, standard formats, offline proofs. Witnesses give the anti-equivocation property. |
| What if the registry or your server is compromised? | Past entries can't be rewritten without witnesses noticing; the verifier uses pinned keys. If all witnesses collude, that's a stated limit. |
| Does this create legal authority? | No. The official publisher stays the authority. We authenticate *our record* of the text and label machine-applied versions. |
| Offline means you can't tell if it's current? | Right — and we say so: the receipt shows the checkpoint time; online users get a "check for newer" button. |
| How does it scale? | The log grows logarithmically; proofs stay small; amendments compile in batch. We evaluated [N] effects, not all of UK law. |
| Other countries? | Adapter interface plus Akoma Ntoso import; UK first because open structured effects data exist. |
| What did you actually measure? | Point to §6 results, the frozen split, and `make bench`. |
| Business model? | Public-good open source; paid pilots with publishers; grounding API for AI products; grants. |

### 9.4 Fail-safe plan

- Everything cached locally; demo runs with no network (acceptance test 1).
- Backup video recorded by H44; second laptop with the same build.
- Two phones prepared; a photo-import fallback in the verifier if the live camera misbehaves; a large QR print as well as the screen QR.
- Pre-seeded tamper example so the red state is one click.
- If live LLM calls fail, Cite-Check serves cached results and says so.

### 9.5 Submission checklist

- [ ] Public repo with licence, README, architecture diagram, `make demo` instructions
- [ ] OGL attribution in the UI footer, README and NOTICE
- [ ] Demo video (≤ 2–3 min) and live URL or local-run instructions
- [ ] Benchmark card, results tables, frozen split, scripts
- [ ] Threat model and limitations page ("what we do not prove")
- [ ] Ethics note: not legal advice; labels explained; AI use disclosed
- [ ] Root hash and trust card in the README
- [ ] Team, track and theme boxes filled in; submitted ≥ 2 h early

### 9.6 Submission text template

**Inspiration** — the 31 December story, plus the lag statistic. **What it does** — the five capabilities in two sentences each. **How we built it** — the pipeline, the span-pointer contract, bitemporal store, transparency log with witnesses, offline verifier. **Challenges** — messy ground truth, ambiguous anchors, QR size, offline camera. **Accomplishments** — results table with zero silent errors; reproducible root hash. **What we learned** — the invariants matter more than the model. **What's next** — publisher pilot, other jurisdictions, standard IR, witnesses network.

---
## 10. Learning map

### 10.1 Topics, in the order you will need them

| # | Topic | Why you need it | Start here | Hours |
|---|---|---|---|---|
| 1 | Transparency logs and Merkle trees | The receipt layer | Russ Cox, *Transparent Logs for Skeptical Clients* [S13]; RFC 9162 §2 [S14] | 3 |
| 2 | C2SP formats: signed note, checkpoint, cosignature, witness | Interoperable log and verifier | C2SP repository [S10] | 3 |
| 3 | Applied crypto basics: Ed25519, SHA-256, domain separation, canonical JSON | Signing and hashing without mistakes | RFC 8032, RFC 8785 [S14]; `@noble` library docs | 2 |
| 4 | Legislation data model: CLML, URIs, effects, point-in-time, publication log | Everything depends on it | Official data docs [S1–S4] | 3 |
| 5 | Drafting conventions for amendments ("for X substitute Y") | Writing the rule parser | Read 20 real amending provisions; search the Parliamentary Counsel drafting guidance ⚠️ | 2 |
| 6 | Bitemporal data modelling | Valid time vs record time | Martin Fowler's article on bitemporal history ⚠️; SQL:2011 temporal features | 2 |
| 7 | XML trees and token-level diffs | Engine and diff-proof | lxml and XPath docs; Python `difflib` or a Myers-diff implementation | 3 |
| 8 | Structured LLM output; treating input text as untrusted data | Span-pointer fallback | Your LLM provider's structured-output docs | 2 |
| 9 | Property-based testing | V6 and V8 | Hypothesis documentation | 2 |
| 10 | Evaluation design: leakage, splits, baselines, uncertainty | Credible numbers | Any applied-ML evaluation guide; keep to §6.4 | 2 |
| 11 | PWAs, service workers, camera and QR scanning in the browser | Offline verifier | MDN guides | 3 |
| 12 | QR capacity, error correction and print/scan reliability | Payload sizing | Encoder docs + your own phone tests | 1 |
| 13 | Differential testing and disagreement analysis | V7 | Read the §4.4 notes, then build it | 1 |
| 14 | *(Stretch)* SMT solving with Z3 | Conflict checker | Z3 Python tutorial | 4 |
| 15 | *(Stretch)* Akoma Ntoso / LegalDocML | Jurisdiction adapter | OASIS LegalDocML materials | 2 |

**Minimum viable learning (about 16 h):** rows 1–4, 7 and 11. **Full map:** about 35 h. Learn each topic by building its tracer-bullet spike (§8.1) and writing a five-line "what I now understand" note — it doubles as README material.

### 10.2 How your original ideas show up

| Your idea | Where it appears | Depth |
|---|---|---|
| LexPatch | Compiler, engine, bitemporal store | Core |
| Receipt | Transparency log, QR, offline verifier | Core |
| GuidelineLint | V5 cross-reference check; stretch Z3 numeric-conflict check | Light / stretch |
| Regex Doctor | V4 "nothing else changed" diff-proof; ReDoS-safe rule regexes | Medium |
| Disagreement Mapper | V7: official text as a black-box oracle with a classified disagreement taxonomy; provision lifecycle as a small state machine with property tests | Medium |
| Upgrade Oracle | "Blast radius" of an amendment through the cross-reference graph | Light |
| Dry-Run | Prospective versions and upcoming-changes view; stretch: dry-run of a Bill | Medium / stretch |
| Flywheel | Abstain → human review → new rule or test → coverage curve | Medium |
| Aftershock | Offline-first PWA with cached checkpoints | Medium |
| Dotproof | Accessible verifier UI; stretch: accessible export of verified text | Light |
| Ring Finder, Leakwise | Not used (only a trivial graph appears in the cross-reference check) | — |

Ten of the twelve ideas touch the build, which gives you the broad learning you asked for while keeping one coherent story.

---

## 11. Risks and mitigations

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| 1 | Scope creep | High | High | P0 list frozen at H0; cut order in §7; feature freeze at H40 |
| 2 | Ground-truth mismatches (formatting, editorial lag) | High | Medium | Canonicalisation rules; classify disagreements (E5); report honestly |
| 3 | LLM variability and cost | Medium | Medium | Rules first; temperature 0; cache all outputs; spending cap; fixtures for demo |
| 4 | Subtle crypto or encoding bugs | Medium | High | Standard formats; published test vectors; optional Go cross-check; never roll your own primitives |
| 5 | Offline camera or QR scan flaky on stage | Medium | High | Backup video; photo-import fallback; larger print; two phones; test matrix in E7 |
| 6 | Rate limits or an IP block | Medium | Medium | Cache; bulk datasets; stricter-limit design; descriptive User-Agent |
| 7 | Over-claiming legal authority | Medium | High | Labels; "not legal advice" on every screen; link to the official page |
| 8 | Licensing or attribution slip | Low | Medium | OGL notice in UI, README, NOTICE; avoid dual-licensed content |
| 9 | Event rules forbid pre-collected data or code | Medium | High | Read the rules at kickoff; keep spikes throwaway |
| 10 | Team fatigue | High | Medium | Two sleep blocks; gates; the gate rule in §8.2 |
| 11 | "This already exists" objection | Medium | Medium | Prior-art table (§2.5); emphasise measured results and the combination |
| 12 | The 31 Dec facts change or are mis-stated | Medium | High | Verify on the primary source first; present them as "per the commencement regulations we ingested"; if the date moves, show the system updating live |

---

## 12. Ethics, legal and licensing

- **Not legal advice.** Say it on every screen. Show a link to the official page for every provision.
- **Labels are honesty.** Machine-applied text is never displayed as EDITORIAL. "Verified" means the invariants hold, not that the text is authoritative.
- **Data use.** Open Government Licence attribution; respect fair-use limits and robots.txt; identify your crawler; avoid dual-licensed material. [S6][S7]
- **AI use.** Disclose it as the event requires. Only public legal text is sent to the model; no personal data is processed. The verifier never phones home.
- **Neutrality.** Keep the hero scenario about *understanding* the law (an adviser serving two callers), not about timing actions to avoid obligations.
- **Accessibility.** Keyboard navigation, screen-reader labels, sufficient contrast, and never colour alone — every verdict has a text label and icon.
- **Security hygiene.** Add a `SECURITY.md`; keep signing keys out of the repo; document key rotation as future work.
- **Claims discipline.** Every number on a slide must be reproducible by a script in the repo.

---

## 13. After the hackathon

| Window | Actions |
|---|---|
| Days 0–30 | Release v0.1: library, Patch IR specification, benchmark and dataset card. Write one post with the lag statistic and results. Share systematic data gaps you found with the data publisher through its published channels |
| Days 31–60 | Add the second-jurisdiction adapter. Harden the crypto with cross-implementation tests (Go/TypeScript/Python). Explore joining an existing witness network ⚠️ instead of running your own |
| Days 61–90 | Run a pilot with a publisher, law clinic or advice charity. Submit a short paper or workshop abstract in legal informatics or applied cryptography ⚠️. Apply for civic-tech funding |

**The pilot ask (use it in the pitch):** "Mirror one publisher's consolidated text for 90 days, publish receipts alongside it, and let us run a witness that cosigns their checkpoints — read-only, no changes to your systems."

**Sustainability:** open-source core; paid pilots and hosting for publishers; a grounding API for AI products; grants.

---

## 14. First-two-hours verification checklist

Tick each box; the "if not" column is your fallback.

| ☐ | Check | If not |
|---|---|---|
| ☐ | Fetch the ERA 1996 point-in-time version for two dates (e.g. 30 Dec 2026 and 2 Jan 2027) and confirm the prospective version exists | Use an older, fully commenced amendment as the golden path |
| ☐ | Confirm on legislation.gov.uk the amending provisions and commencement regulations (SI 2026/559?) and the 1 Jan 2027 date | Demo "the system shows the date as the ingested regulations state it" |
| ☐ | Confirm section numbers for the qualifying period (s.108?), compensation cap (s.124?), EDT rule (s.97) and written reasons (s.92) | Edit Appendix A with the real numbers |
| ☐ | Inspect the effects feed for those provisions: fields for type, applied flag, dates | Fall back to the bulk dataset [S8] |
| ☐ | Check how quoted text is marked up inside amendment provisions | Parse quotes with a Unicode-quote regex |
| ☐ | Test section-level URLs (the 404 report) | Fetch whole instruments and slice locally |
| ☐ | Count effects per candidate Act; choose tier B Acts | Pick Acts with at least ~50 applied word-level effects |
| ☐ | Verify the publication log supports the lag statistic | Estimate lag from consecutive point-in-time version dates |
| ☐ | Read the event rules (§8.1) and re-weight the rubric | — |
| ☐ | Test browser camera + service worker offline on both phones | Use photo-import; note the limit |
| ☐ | Check the status of the C2SP `tlog-proof` format before adopting it | Use the compact payload in §4.6 |
| ☐ | Confirm LLM access, budget and a cached-output fallback | Ship rules-only |

---

## 15. References

Secondary sources are marked; verify anything you will state on stage against the primary source.

| Tag | Source | URL |
|---|---|---|
| S1 | legislation.gov.uk data reuse documentation: API overview, URI scheme, `/data.xml`, `/data.feed`, point-in-time | https://legislation.github.io/data-documentation/api/overview.html |
| S2 | Effects model | https://legislation.github.io/data-documentation/model/effects.html |
| S3 | Atom feeds: changes feeds, publication log, `data.akn` links | https://legislation.github.io/data-documentation/formats/atom.html |
| S4 | XML format and the unapplied-effects metadata | https://legislation.github.io/data-documentation/formats/xml.html |
| S5 | API limitations; notes on point-in-time views (e.g. Investigatory Powers Act 2016 point-in-time page) | https://www.legislation.gov.uk/developer/limitations · https://www.legislation.gov.uk/ukpga/2016/25/part/7/crossheading/further-and-supplementary-provision/2020-12-01/data.htm |
| S6 | Fair use policies (official page: 1,500 requests per 5 minutes per user; reuse docs: 3,000 per 5 minutes per IP) | https://www.legislation.gov.uk/fair-use-policy · https://legislation.github.io/data-documentation/fair-use.html |
| S7 | Licensing and attribution (Open Government Licence v3.0) | https://legislation.github.io/data-documentation/reuse-licence.html |
| S8 | "Legislative Amendments" bulk datasets | https://research.legislation.gov.uk/node/59 |
| S9 | Employment Rights Act 2025 commentary (**secondary**): BCLP; Browne Jacobson (cites SI 2026/559); JD Supra (describes the date as unconfirmed) | https://www.bclplaw.com/en-US/events-insights-news/employment-rights-act-2025-key-changes-to-unfair-dismissal-from-1-january-2027.html · https://www.brownejacobson.com/insights/era-2025-further-details-on-changes-to-unfair-dismissal-protections · https://www.jdsupra.com/legalnews/january-2027-changes-under-the-4069406/ |
| S10 | C2SP specifications: tlog-checkpoint, tlog-cosignature, tlog-witness, tlog-tiles, signed-note | https://github.com/C2SP/C2SP · https://github.com/C2SP/C2SP/blob/main/tlog-cosignature.md |
| S11 | torchwood (Go tlog client and C2SP helpers) and litewitness | https://pkg.go.dev/filippo.io/torchwood · https://pkg.go.dev/filippo.io/torchwood/cmd/litewitness |
| S12 | Hurst, *Signed, Auditable, Offline-Tolerant, PQ Secure QR Codes* (14 Mar 2026) and the MTA-QR demo | https://unmitigatedrisk.com/2026/03/signed-auditable-offline-tolerant-pq-secure-qr-codes/ · https://github.com/PeculiarVentures/mta-qr-demo |
| S13 | Russ Cox, *Transparent Logs for Skeptical Clients* | https://research.swtch.com/tlog |
| S14 | RFC 9162 (Certificate Transparency v2), RFC 6962, RFC 8785 (JSON Canonicalization), RFC 8032 (Ed25519) | https://www.rfc-editor.org/rfc/rfc9162 · https://www.rfc-editor.org/rfc/rfc6962 · https://www.rfc-editor.org/rfc/rfc8785 · https://www.rfc-editor.org/rfc/rfc8032 |
| S15 | *Mata v. Avianca, Inc.* (S.D.N.Y. 2023) — sanctions over AI-fabricated citations (search the case name for the opinion) | — |

---

## Appendix A — Golden-path worksheet (fill in on day 1)

| ID | Provision | Why it is in the demo | Before text | After text | Amending clause | Commencement | Expected label | Confirmed? |
|---|---|---|---|---|---|---|---|---|
| G1 | ERA 1996 s.108(1) — qualifying period | The 31 Dec flip: two years → six months | | | | | | ☐ |
| G2 | ERA 1996 s.124 — compensatory award limit | Cap removed for dismissals from the same date | | | | | | ☐ |
| G3 | ERA 1996 s.97(2) — effective date of termination | Cross-reference check V5: refers to the qualifying-period provision; shows why dates are subtle | | | | | | ☐ |
| G4 | ERA 1996 s.92 — written reasons for dismissal | Second provision with a reduced qualifying period | | | | | | ☐ |

All section numbers in this appendix are ⚠️ until confirmed on the primary source. If they differ, the worksheet — not this plan — is the truth.
