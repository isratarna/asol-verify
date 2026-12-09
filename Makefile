# Plan §8.6. Each target is one documented command; on Windows without make, run the command itself.
PY ?= python

.PHONY: fetch ingest update crosscheck test attack bench reproduce web demo mcp bot rehearse pages

fetch:      ## polite crawl of the five sources into data/cache (robots.txt, 3 s apart, no retries)
	$(PY) -I src/collect/survey.py

ingest:     ## OCR, compile, check and log every cached PDF; writes data/cache/asol.sqlite and the checkpoint
	$(PY) -I src/ingest.py

update:     ## append to the log: new cached PDFs, then re-readings; the only way once published (plan 4.7)
	$(PY) -I src/ingest.py update

test:       ## every unit, golden, attack and injection test, Python and TypeScript
	$(PY) -m unittest discover -s tests
	cd src/verifier-pwa && npm test

attack:     ## E5 and E7 only
	$(PY) -m unittest discover -s tests/attacks -t .
	$(PY) -m unittest discover -s tests/injection -t .

bench:      ## AsolBench on the dev split (tune here; run the test split once, at the end)
	$(PY) -I src/bench/asolbench.py dev 40 0

crosscheck: ## check the log with the Go team's reference code (x/mod/sumdb tlog and note); needs Go
	$(PY) -I src/crosscheck/export.py
	cd src/crosscheck/go && go run . ../../../data/cache/crosscheck.json

reproduce:  ## build the log twice from the cache, print its root, then re-run each journalled update against its root (V8)
	$(PY) -I src/ingest.py replay

web:        ## build the web app and the offline verifier that the API serves
	cd src/verifier-pwa && npm ci && npm run build
	cd src/web && npm ci && npm run build  # after: it imports the verifier's code and packages

demo: web   ## everything local: http://127.0.0.1:8000 (web app) and /verify/ (offline verifier)
	$(PY) -I src/api/app.py

mcp:        ## MCP server on stdio (verify_notice, lookup_memo, notice_status), for an assistant's MCP config
	$(PY) -I src/api/mcp_server.py

bot:        ## Telegram bot, long polling; needs TELEGRAM_BOT_TOKEN in the environment (from @BotFather)
	$(PY) -I src/api/telegram_bot.py

rehearse:   ## make the demo's inputs (watermarked) from the dev log and check each verdict, offline (plan 9.1, 9.4)
	$(PY) -I src/demo/rehearse.py

pages:      ## the GitHub Pages site in site/dist: the pages and demo files at the root, the offline verifier under verify/
	rm -rf site/dist && mkdir -p site/dist/img site/dist/demo
	cp site/*.html site/*.css site/*.js site/dist/ && touch site/dist/.nojekyll
	cp docs/screenshots/*.png site/dist/img/ && cp docs/demo/* site/dist/demo/ && cp docs/demo/receipt.png site/dist/
	cd src/verifier-pwa && npx vite build --base=/asol-verify/verify/ --outDir ../../site/dist/verify
