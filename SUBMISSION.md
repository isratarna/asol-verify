# Devpost submission: Asol (আসল)

Paste-ready text for the SafeSpace Hacks project page, one section per Devpost field. Every number here comes from
a script in this repo (README, docs/asolbench.md).

---

## Name

Asol (আসল): is this notice real?

## Short pitch (tagline)

Forward a Bangladeshi government notice and see whether the office really published it, whether someone changed
it, and whether it is still in force. The proof also works offline. The AI reads the notice; it never decides.

---

## Who it helps, the situation, the improvement

- **Intended user:** someone in Bangladesh who gets a forwarded "government circular" on Facebook or WhatsApp late
  at night, such as a job seeker, a student or a civil servant, and has to decide whether to act on it or share it.
- **The situation and the risk:** fake circulars go viral before anyone can check. On 1 April 2026 a fake Ministry
  of Public Administration circular about work-from-home days spread on Facebook, and the ministry denied it the
  next day. Fake recruitment notices with made-up memo numbers cost candidates money. The official advice is
  "check the ministry's website". That does not help with a screenshot at 10 pm, a scanned PDF, a lookalike domain
  or no internet.
- **The practical improvement:** one upload returns one of six plain verdicts, together with the evidence: the
  official text, its source and when it was fetched. The six are VERIFIED, MATCHES OFFICIAL, NOT CURRENT, ALTERED,
  NOT FOUND and CAN'T VERIFY. The user compares the two versions themselves instead of trusting a black box.

## Inspiration

The April 2026 fake circular took a full day to deny. We asked a vision LLM "is this real?" about real and
doctored notices, and it judged by appearance. Appearance is exactly what forgers copy. We wanted a check based on
provenance (who published this exact text, and when) instead.

## What it does

- **Web app (Bangla first):** upload a screenshot, photo or PDF. Asol reads it with OCR and finds the matching
  official notice in its log. It then shows one verdict:
  - ✅ **VERIFIED / MATCHES OFFICIAL:** the office published this text, and the official text is shown next to
    yours.
  - 🟡 **NOT CURRENT:** the notice is genuine but was later amended or cancelled. Asol links the newer notice.
  - 🔴 **ALTERED:** a number was changed in place. The changed digits are highlighted next to the official text.
  - 🔴 **NOT FOUND:** the claimed office is monitored, and it has no such notice.
  - ⚪ **CAN'T VERIFY:** Asol gives the reason, for example "this office is not monitored" or "the image is
    unreadable". Asol never guesses.
- **Offline QR verifier:** a logged notice can carry a QR receipt. The verifier checks it in airplane mode, using
  signatures from the log and from two witnesses whose keys are pinned in the app. It shows each check step by step.
  If you change one byte, the receipt fails.
- **Also built:** an HTTP API, MCP tools for AI assistants (`verify_notice`, `lookup_memo`, `notice_status`), and
  a Telegram bot (tested against a mock, not live).

## How we built it

- A polite crawler collected 486 PDFs from five official sources (robots.txt respected, 3 s between requests).
- Tesseract OCR with pinned models turns each PDF into canonical Bangla text.
- A rule-based compiler reads the memo number, the Bangla and Gregorian dates, and phrases like "this notice
  cancels…" or "this notice amends…". It has no LLM, so injected text cannot change a verdict.
- Invariants check every notice before it enters the log, and anything that fails is held for review.
- The log is a Merkle tree in standard formats (RFC 6962/9162, C2SP signed notes and checkpoints). Every
  checkpoint is cosigned by witnesses. A Go cross-check with the Go team's `x/mod/sumdb` code agrees with all 328
  inclusion proofs.
- The web app is React + Vite. The offline verifier is a PWA that uses `@noble` for crypto and `jsQR` to read QR
  codes.

## Safer outcome: one example

We took a real Ministry of Public Administration notice and changed one number in it. The copy is watermarked
"DEMO COPY — FAKE" (`docs/demo/altered.png`). Asol finds the official notice and returns **ALTERED**, with the
changed digits highlighted. When we asked a vision LLM (Gemini 2.5 Flash) "is this real?" about the same kind of
test images, it let 16 of 87 tampered notices through and called 66 of 88 genuine notices fake. Asol showed no
fake as genuine and no genuine notice as fake on the held-out test split (88 notices, run once).

## One limitation (honestly)

- **Only some tampering is caught.** Asol catches only one kind of tampering: a number changed in place. It caught
  59 of 87 such tampers on the test split (68%). Other edits are shown side by side but not judged.
- **The diff is noisy.** Next to the real change, it also lists words that OCR misread on either side, marked
  "unclear" ([screenshot](docs/screenshots/03-altered.png)).
- **Screenshots of genuine notices almost never get a green verdict.** Only the original file can earn VERIFIED;
  a QR receipt gets its own check, which shows whether its notice is in the log.
- **The witnesses are not independent yet.** Both run on our own machine. They are not yet run by fact-checkers
  or newsrooms.
- **Coverage is small.** Five sources, with 310 notices logged and 199 held for review. A held notice gives
  CAN'T VERIFY, never NOT FOUND.

## Trust & responsible design

- **Uploads are never stored.** Each upload is checked in memory and never logged ([privacy
  review](docs/privacy-review.md)).
- **Notices about private individuals are not logged.**
- **Every synthetic fake is watermarked** "DEMO COPY — FAKE".
- **Verified means provenance, not truth.** It means "this office published this exact text", never "this is
  true". Asol is not affiliated with the Government of Bangladesh and uses no government logos.
- **A threat model is included** ([threat model](docs/threat-model.md)), as are attack tests and prompt-injection
  tests.

## Challenges we ran into

- Legacy Bangla fonts and scanned PDFs.
- OCR misreading digits in compressed screenshots.
- Bangla and Gregorian dates on the same notice.
- Fitting a signed proof into a QR code: a portable receipt is 488–643 bytes.
- Deciding when *not* to give a verdict, so that the system never shows a fake as genuine.

## Accomplishments we're proud of

- **Zero fakes shown as genuine and zero genuine notices called fake** on a frozen test split that we ran only
  once.
- **A reproducible log.** Rebuilding it from the raw cache gives the same root hash, `5cb2f6c9…a287`.
- **An independent check of the log format.** The Go team's own reference code agrees with our log.

## What we learned

Checking provenance works better than detecting fakes. If a fake is not in the log, a better-looking fake is not
in the log either. Saying "can't verify" honestly is a safety feature.

## What's next

- A pilot with one ministry, so that offices stamp their own notices with a QR receipt.
- Outside witnesses: fact-checkers, newsrooms and universities.
- More offices.
- Testing on real phones.

## Built with

Python, Tesseract, PyMuPDF, FastAPI, SQLite, React, Vite, TypeScript, @noble/curves, @noble/hashes, jsQR, Go
(x/mod/sumdb), C2SP formats, MCP.

---

## Screenshots (upload these to Devpost's image gallery)

`docs/screenshots/`:
- `01-home.png`: the home screen.
- `02-not-found.png`: NOT FOUND.
- `03-altered.png`: ALTERED.
- `04-not-current.png`: NOT CURRENT.
- `05-offline-verifier.png`: the offline QR check.

## Try it

- **Website:** https://isratarna.github.io/asol-verify/ (front page, how it works, the evidence, with every limitation)
- **Live offline verifier (no install):** https://isratarna.github.io/asol-verify/verify/
  1. Download the demo receipt: https://isratarna.github.io/asol-verify/receipt.png
  2. Open the verifier and choose that image under "photo". You get a green, step-by-step trace.
  3. Turn on airplane mode and try again: it still works once the page has been opened.
- **Full web app (local):** Python 3.12+, Node 20+ and Tesseract 5 with the Bengali language data.
  ```
  pip install -r requirements.txt
  make fetch     # polite crawl, about 30 min (3 s between requests)
  make ingest    # OCR + log
  make demo      # http://127.0.0.1:8000 (web app) and /verify/ (offline verifier)
  ```
  Upload any file from `docs/demo/` to see the verdicts.
- **Source:** https://github.com/isratarna/asol-verify (AGPL-3.0-or-later)

## Work done during the event, and pre-existing work

- **Everything in this repository was written from 5 to 9 December 2026.** The git history shows this, starting
  with the first commit on 5 Dec 2026, which holds the plan. There is no pre-existing code of ours.
- **Pre-existing third-party work:** the open-source libraries and OCR models listed in [NOTICE](NOTICE), and the
  public notices of the five government sources listed there.

## Credits

- **Libraries, models and data sources:** see [NOTICE](NOTICE).
- **AI assistance:** the code and docs were written with Claude Code (Anthropic) as a coding assistant. Gemini 2.5
  Flash appears only as a measured baseline (`src/bench/baseline_llm.py`). No AI model decides a verdict in Asol.
- **Example fakes:** made by us from public notices and watermarked. No real person's data is used.

---

## Demo video script (about 2:45, English narration over the Bangla UI)

| Time | Screen | Say |
|---|---|---|
| 0:00–0:20 | Phone: a forwarded "circular" in a chat | "It's 10 pm. A 'ministry circular' lands in your family group. In April 2026 one like this went viral, and the ministry needed a day to deny it." |
| 0:20–0:50 | Web app: upload `not-found.png` → 🔴 NOT FOUND | "Asol logs notices from the offices it monitors. This office is monitored, and there is no such notice. Asol says so, and shows the time of the signed checkpoint behind that answer." |
| 0:50–1:20 | Upload `altered.png` → 🔴 ALTERED, digits highlighted | "This one is a real notice with one number changed. Asol finds the official notice and highlights exactly what differs." |
| 1:20–1:40 | Upload `not-current.pdf` → 🟡 NOT CURRENT | "This one is genuine but was amended later. Asol links the newer notice." |
| 1:40–2:10 | Phone in airplane mode, verifier, `receipt.png` → ✅ step-by-step trace | "With no internet, the QR receipt carries its own proof, and the keys are pinned in the app. Change one byte and it fails." |
| 2:10–2:30 | Results table | "On a held-out test set, Asol showed no fake as genuine and called no genuine notice fake. A vision LLM let 16 of 87 fakes through and called 66 of 88 real notices fake." |
| 2:30–2:45 | Limitations | "What it can't do yet: it covers only 310 notices from five sources, it judges only number edits, and its witnesses are run by us. It verifies who published a notice, not whether the notice is true." |
