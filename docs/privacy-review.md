# Privacy review before the repo goes public

Reviewed 2026-12-07, at commit 7c0924b. The review covers every file tracked in git and every path in the history.

## What is committed

`data/fixtures/asolbench-split-v1.json` (added 2026-12-07) lists the notice_id of each of the 298 notices in the dev
log, with its AsolBench part (dev or test). A notice_id is an office slug, a memo number, an issue date and a hash.
It contains no names and no notice text. Notices about private individuals are excluded at ingest (plan §5.4), so
none of them is listed.

`data/fixtures/gazette_index.jsonl` is the other data file. It holds 3,741 rows of the 2026 index of the public
Bangladesh Gazette at dpp.gov.bd. Each row has four fields: date, title, ministry and PDF URL. No PDF and no OCR
text has ever been committed: `data/cache/` is gitignored and has never appeared in any commit.

| Section (`ministry`) | Rows | Who the titles name |
|---|---|---|
| Non Government Organization | 1,622 | Companies ("Notice of … Ltd.") and regulations of autonomous bodies (49 SRO or law titles). One title names a person: a sole proprietorship, "M/s. Md. Rakib Hasan". |
| Cabinet Division, Parliament, Election Commission | 20 | Public office-holders acting in office: appointments, MPs elected, the deputy opposition leader |
| Chittagong Hill Tracts Affairs | 1 | A district council member whose resignation was accepted |
| Law and Justice Division | 156 | Court names only. The PDFs behind these titles may name accused persons, but the titles do not. |
| Liberation War Affairs | 173 | Category headings only, such as "শ্রেণী-গ (আহত)". The lists of names are inside the PDFs. |

The titles were checked with a keyword search for personal honorifics and common name parts (মোঃ, জনাব, বেগম,
Md., Mr.) and for words that suggest notices about individuals (name change, affidavit, absconding, dismissal,
inheritance). The search found 24 titles with honorifics or name parts. All but one name public office-holders
acting in office or are company names; the exception is the proprietorship above.

## Plan §5.4 in code

`src/ingest.py` skips any PDF whose index row is in the "Non Government Organization" section or whose first
1,500 characters carry the বেসরকারি ব্যক্তি heading. Nothing about a skipped notice is stored: not its text, not a
review row, not a leaf. The skip is wider than §5.4 asks: it also drops the section's regulations of autonomous
bodies, which are not about individuals.

## Other findings

- No keys are committed. `keys/`, `*.pem`, `*.key` and `.env` are gitignored and appear in no commit.
  `tests/test_ledger.py` holds `GO_SKEY`, the public test key from the Go signed-note package (golang.org/x/mod/sumdb/note), which is not a secret.
- No email address, user name or local path appears in any tracked file.
- Every commit records the owner's personal address as the author email, so anyone can read it once the repo is
  public. The owner decided on 2026-12-08 to keep it: the same address is already public in their other repos.
- `graphify-out/` (output of a local tool) is untracked. Check it before adding it, or gitignore it.

## Decisions for the owner

1. Keep the proprietorship row as it is, since the Gazette published it, or blank its title. Blanking the title
   changes no measured number, because the row has no memo number. If you blank it, the original stays in the git
   history unless the history is rewritten as well.
2. ~~Choose the commit email.~~ Decided 2026-12-08: keep it.

## What users send

| Surface | What happens to it |
|---|---|
| Web app and HTTP API (`/api/check`) | Read into memory, size-capped, sniffed by its first bytes, OCR'd with the OCR cache off, and dropped. Nothing is written to disk or logged. |
| MCP tools (`src/api/mcp_server.py`) | The same as the API. The assistant that calls the tools keeps what it sent under its own terms. |
| Telegram bot (`src/api/telegram_bot.py`) | Asol does the same, and prints nothing about messages but errors, by type. Telegram's servers keep the chat, files included, under Telegram's terms; the bot's help says so in Bangla and English. The bot token is read from the environment only and never printed (errors are reported by type, since an HTTP error names the URL and the URL holds the token). |
