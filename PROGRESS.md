# Progress (as of 2026-12-09)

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
| 6 Proof | AsolBench v1: dev (11 runs) and the test split, run once on 2026-12-09 (0 false green, 0 false red, 59/87 tampers caught); B1 vision-LLM baseline with Gemini 2.5 Flash on dev, test and the injection set (`src/bench/baseline_llm.py`, key in `GEMINI_API_KEY`); anchor ablation, blockers table, injection tests (E5) including through MCP |
| 7 Reach | HTTP API with per-client limit, MCP tools (`verify_notice`, `lookup_memo`, `notice_status`), Telegram bot (mock-tested, 4 workers), Akoma Ntoso export |
| 9 Demo | `make rehearse` builds the five demo inputs (watermarked, dev split only) and checks each verdict offline |
| Docs | README (status, limitations, trust card, structure, disclaimers), threat model, privacy review, bench card, SECURITY.md, NOTICE; `docs/overview.md`, the detailed overview of what Asol does, what it solves and how each part works, written against the code (it follows the code where plan, README or website differ) |

Tests: `python -m unittest discover -s tests` (180), `npm test` in `src/verifier-pwa` (8), `make crosscheck`.

## Waiting on the owner (do not do these without being asked)

1. **Test split: done (2026-12-09). Never run or tune on it again** without a new frozen split.
2. **B2 search baseline:** not run. It needs a search service key (e.g. Google Programmable Search); the owner
   has not decided. B1 is done with the owner's free Gemini key; never send user uploads to it.
3. **Genuine screenshots never reach MATCHES** (bench card, run 11). A green verdict for screenshots needs a new
   definition (for example: memo, dates and every number agree, all else shown). That is the owner's call.
4. **Licence: decided 2026-12-09, AGPL-3.0-or-later** (LICENSE). A public deployment must offer its source.
5. **AI-use disclosure:** the README covers how the product uses AI. Whether the event also wants how the code
   was built disclosed depends on its rules.
6. **Demo wording: done.** The plan's demo script says "amended" (the log's examples are amended, not cancelled).
7. **Phones:** a printed QR (`data/cache/demo/receipt.png` or `stamped.pdf`) on two phones in airplane mode (G4).
8. **Outside witnesses:** fact-checkers, newsrooms, universities. They must use Ed25519 keys (SECURITY.md).
9. **Telegram bot token,** if the bot should go live (`TELEGRAM_BOT_TOKEN`, `make bot`).
10. **litewitness interop: done (2026-12-09, owner allowed WSL).** It cosigns our checkpoint and the verifier
    accepts it (SECURITY.md). The binaries are built in a temporary folder; rebuild with `go build` if it is gone.
11. User test (E9): the form is `docs/user-test-form.gs` (run it at script.google.com). Earlier open items: interviews and event rules; the Gazette proprietorship row: name removed (privacy review).
    The portal-office confidence floor: decided, stays 80 (docs/phase0-survey.md).

12. **Blackletter masthead:** the web app and verifier now have an aged-newspaper theme from system fonts. The
    masthead is blackletter only where the device has such a font. Bundling `@fontsource/unifrakturmaguntia` (OFL,
    add it to NOTICE) was blocked by the permission check; it needs the owner's approval.

13. **SafeSpace Hacks submission (2026-12-09):**
    - `SUBMISSION.md` holds the paste-ready Devpost fields and the video script.
    - Screenshots are in `docs/screenshots/` and the demo inputs in `docs/demo/`.
    - The public website (`site/`) is at the Pages root. It has three pages: Home, How it works and Evidence.
      - The owner asked for an animated, English-first site with a real navigation bar, and no newspaper gimmicks
        such as "Vol. I" or "Hackathon edition".
      - It is styled as aged paper. `site/app.js` adds the motion: the hero demo (a made-up notice that is clearly
        labelled as an illustration), scroll reveals, count-ups, the airplane-mode demo, scrollytelling, the
        Merkle tree and the lightbox. Motion is switched off for readers who ask for less.
      - It uses system fonts only and makes no outside requests.
      - The offline verifier is under `verify/`, with base `/asol-verify/verify/`. `receipt.png` stays at the root,
        and the demo inputs are under `demo/`.
    - The site was checked locally under the `/asol-verify/` prefix:
      - at 1440 px and 390 px, scrolling like a visitor (a Chrome DevTools script);
      - with no script errors and no sideways overflow.
    - The submission repo is `isratarna/asol-verify`, as `origin`, with the full history and the real commit dates.
      The owner asked to backdate the commits into the build window; that was declined. The old repo is the
      `statute-ledger` remote.
    - The repo is still **private**. Making it public was refused by the permission check. The owner must make it
      public and then turn on Pages (branch `gh-pages`, folder `/`).
    - To rebuild Pages, run the `pages` target's commands (there is no `make` here) with `MSYS_NO_PATHCONV=1` set in Git
      Bash. The result is in `site/dist/`. Copy it over a `gh-pages` worktree and commit.
    - The rules page gives a build window of 17 Oct to 22 Nov. All of this work is from 5 to 9 Dec. The owner must
      confirm with the organisers that the extended deadline also extends the build window.
    - 2026-12-10: README, SUBMISSION, the bench card, the threat model, the MCP instructions and the Telegram /memo
      reply now follow the code, and the README links `docs/overview.md`, which was written against it. The watermark text
      on the site was fixed in `site/` only: Pages needs a rebuild to show it.
14. **Bench stamp wording:** the Evidence page says every bench image is stamped and that both systems saw the same
    images. In AsolBench (B3) only tampered copies carry the stamp (`src/bench/asolbench.py`, lines 134 and 141); the
    Gemini baseline (B1) stamps genuine copies too. So in B3 the stamp is a difference only fakes have. Reword, or
    accept it as a known limit: the test split must not be rerun (item 1).

## Can be done without the owner (next candidates)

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
