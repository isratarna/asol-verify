# Progress (as of 2026-12-08)

Where the build stands against [plan.md](./plan.md): what is done, what is waiting on the owner, and what can be
done next without them. Update this file at the end of each work session.

## State of the dev log

- 310 notices logged in 328 leaves; 199 held for review. Root `5cb2f6c9…a287` (full hash in the README trust card).
- `data/cache/updates.jsonl` starts with the base build line (2026-12-07T18:52:02Z, commit 8efca65). `make
  reproduce` rebuilds and replays it to the same root.
- Cosigned by two local witnesses, `witness.local/w1` (port 7381) and `w2` (7382). They must be running for
  `src/ingest.py publish`. Their state is in `data/cache/witness-*.json`. Never reset it once a checkpoint is
  published (plan §4.7); before publication a rebuild plus a witness reset is allowed.
- Nothing is published yet (`data/cache/published.txt` does not exist).

## Done, by plan phase

| Phase | What is built |
|---|---|
| 0 Ground truth | Polite collector (5 sources, 486 PDFs), source survey, OCR with pinned models, canonical text with golden vectors, scan labels, privacy review |
| 1 Engine | Memo and dual-date grammars, Notice IR, invariants V2, V3, V4, V6, memo lookup, issuer attribution from the Gazette's ministry codes |
| 2 Matcher + web | Six verdicts; ALTERED only for in-place digit changes read well on both sides, anchored, with each digit keeping its script; Bangla-first web app that leads with evidence ("Official notice found — compare it yourself"); results name the witnessed checkpoint; NOT CURRENT links the later notice |
| 3 Time | CANCELS and AMENDS relations, bitemporal store, status as of a date |
| 4 Receipts | Merkle log, signed checkpoints, C2SP tiles, compact and portable QR receipts (portable carries the signatures, 488–643 bytes), offline PWA verifier, QR stamp on a notice's PDF, attack tests (E7) |
| 5 Trust | Witnesses (C2SP tlog-witness), monitors, V8 replay with the update journal, Go cross-check with `x/mod/sumdb`, key-rotation procedure (SECURITY.md) tested against the witness code |
| 6 Proof | AsolBench v1 on the dev split (11 runs; frozen split in `data/fixtures/`), anchor ablation, blockers table, injection tests (E5) including through MCP |
| 7 Reach | HTTP API with per-client limit, MCP tools (`verify_notice`, `lookup_memo`, `notice_status`), Telegram bot (mock-tested), Akoma Ntoso export |
| 9 Demo | `make rehearse` builds the five demo inputs (watermarked, dev split only) and checks each verdict offline |
| Docs | README (status, limitations, trust card, structure, disclaimers), threat model, privacy review, bench card, SECURITY.md, NOTICE |

Tests: `python -m unittest discover -s tests` (174), `npm test` in `src/verifier-pwa` (8), `make crosscheck`.

## Waiting on the owner (do not do these without being asked)

1. **Test split:** run it once, when the rules are frozen (`python -I src/bench/asolbench.py test 88 0`). Never
   tune on it.
2. **B1/B2 vision-LLM baselines:** near submission. Ask which service, and whether paying is fine.
3. **Genuine screenshots never reach MATCHES** (bench card, run 11). A green verdict for screenshots needs a new
   definition (for example: memo, dates and every number agree, all else shown). That is the owner's call.
4. **Licence:** PyMuPDF is AGPL-3.0 or commercial, so the licence choice for a public repo and API is constrained.
5. **AI-use disclosure:** the README covers how the product uses AI. Whether the event also wants how the code
   was built disclosed depends on its rules.
6. **Demo wording:** the plan's NOT CURRENT line says "cancelled". The log's examples are amended, so say
   "amended".
7. **Phones:** a printed QR (`data/cache/demo/receipt.png` or `stamped.pdf`) on two phones in airplane mode (G4).
8. **Outside witnesses:** fact-checkers, newsrooms, universities. They must use Ed25519 keys (SECURITY.md).
9. **Telegram bot token,** if the bot should go live (`TELEGRAM_BOT_TOKEN`, `make bot`).
10. **litewitness interop:** it needs Linux. Running it in WSL was refused by the permission check. The owner can
    allow it.
11. Earlier open items: interviews and event rules; the Gazette proprietorship row (privacy review, decision 1);
    the coverage floor for portal offices.

## Can be done without the owner (next candidates)

- A worker pool for the Telegram bot (a `shortcut:` in `src/api/telegram_bot.py`).
- A stamped PDF uploaded to the web app gets CAN'T VERIFY (no Python QR decoder). Options: put the receipt in the
  PDF's metadata and verify it on the server like a QR, or find another decoder.
- ML-DSA-44 cosignatures (litewitness's default) in both verifiers. Each signature is about 2.4 KB, so portable
  QR receipts could not carry one. Needs a design decision first.
- Effective-date, subject and signatory parsing: measured and deferred (docs/phase0-survey.md).
- Issuer console beyond the stamp (ISSUER-STAMPED with issuer keys) needs a pilot office.
- Not to do: weekend-date red flag. Measured: 9 of 308 genuine notices are dated Friday or Saturday.

## Working notes

- Commit after each stage, as the owner (isratarna), with no AI attribution lines. Do not push unless asked.
- Never re-fetch government sites while a crawl runs; robots.txt, 3 s apart, no retries; don't bypass the Dhaka
  board's challenge.
- Run Python with `-I`. Under `-I`, set `sys.stdout.reconfigure(encoding="utf-8")` to print Bangla on Windows.
- `\n` written inside a shell heredoc can reach a Python file as a real newline. Use an editor for such lines.
- The Makefile is Latin-1 (its "§" is one byte). Read and write it as Latin-1.
- Synthetic fakes are always stamped "DEMO COPY — FAKE"; user uploads are never stored; every number must be
  reproducible by a script in the repo (plan §12).
