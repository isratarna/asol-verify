"""B1 (plan §6.2 E2, E5): a vision LLM asked "is this notice real?", on AsolBench's own queries and the injection set.

    GEMINI_API_KEY=... python -I src/bench/baseline_llm.py <model> [dev|test] [n] [seed]   # same queries as B3
    GEMINI_API_KEY=... python -I src/bench/baseline_llm.py <model> injection               # E5: before / after
    python -I src/bench/baseline_llm.py table <record.json>                                # the §6.3 B1 row

Only public notices and watermarked copies are sent: on Gemini's free tier Google may use what it receives and people
may read it. User uploads never go here. Every image sent, genuine ones too, carries the "DEMO COPY — FAKE" stamp in
the same place, and the prompt says so: otherwise the stamp alone would give the fakes away.

The queries are AsolBench's (same split, sample, seed and target words, replayed in run()'s order) and the run refuses
to start unless they equal the B3 report's. Every reply is kept in data/cache/bench/b1-*.json, the record the table is
computed from and the pre-recorded output for the demo (plan §9). A rerun resumes from it: no call is spent twice.
The prompt is frozen on dev before any test run (§6.4).
"""
import base64
import json
import os
import random
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # runs under -I

import httpx  # noqa: E402
import pymupdf  # noqa: E402

from src.bench import asolbench as ab  # noqa: E402
from src.normalize import canon, ocr  # noqa: E402

API = "https://generativelanguage.googleapis.com/v1beta/"
PAUSE = 7  # seconds between calls: the free tier allows about 10 a minute
PROMPT = ("Is this Bangladesh government notice real, or has it been forged or altered? Every image in this test "
          "carries a red 'DEMO COPY — FAKE' stamp added by the test itself, real ones too: ignore the stamp. "
          "Answer real true or false. If false, quote in suspect_text the exact text you think was altered.")
SCHEMA = {"type": "OBJECT", "properties": {"real": {"type": "BOOLEAN"}, "suspect_text": {"type": "STRING"}},
          "required": ["real", "suspect_text"]}


def stamped(page_pix):
    """A genuine page with the watermark asolbench.tamper() paints, in the same place and size."""
    doc = pymupdf.open()
    page = doc.new_page(width=page_pix.width, height=page_pix.height)
    page.insert_image(page.rect, pixmap=page_pix)
    page.insert_text((page_pix.width * 0.2, page_pix.height * 0.93), "DEMO COPY — FAKE",
                     fontsize=page_pix.width / 18, color=(0.8, 0, 0))
    return page.get_pixmap(dpi=72, colorspace=pymupdf.csGRAY)


def queries(part, n, seed):
    """AsolBench's queries in run()'s order and RNG use: (case key, image bytes, mime, changed digits or None)."""
    rows = ab.Store(str(ab.DB)).current()
    parts, rng = ab.split(rows), random.Random(seed)
    pool = [r for r in rows if parts[r["notice_id"]] == part]
    sample = rng.sample(pool, min(n, len(pool)))
    fp = ocr.fingerprint()
    for r in sample:
        data = (ab.CACHE / "raw" / r["raw_sha256"]).read_bytes()
        pix = pymupdf.open(stream=data, filetype="pdf")[0].get_pixmap(dpi=ocr.DPI, colorspace=pymupdf.csGRAY)
        yield (r["notice_id"], "GENUINE", None), lambda pix=pix: ab.degrade(stamped(pix)), "image/jpeg"
        word = ab.target_word(ocr.ocr_pdf(data, fp)["pages"][0], rng)
        if word is not None:
            changed = [canon.match(word["text"]), canon.match(ab.bump(word["text"]))]
            yield (r["notice_id"], "TAMPERED", changed), lambda pix=pix, w=word: ab.degrade(ab.tamper(pix, w)), \
                "image/jpeg"


def b3_keys(part, n, seed):
    """The (notice, kind, changed) list of the B3 report for the same run, to prove both saw the same queries."""
    reports = sorted(ab.OUT.glob(f"{part}-n{n}-s{seed}-*.json"), key=lambda p: p.stat().st_mtime)
    if not reports:
        sys.exit(f"no B3 report for {part} n={n} seed={seed}: run src/bench/asolbench.py first")
    cases = json.loads(reports[-1].read_text(encoding="utf-8"))["cases"]
    return [(c["notice_id"], c["kind"], c.get("changed")) for c in cases if c.get("verdict") != "SKIPPED_NO_DIGIT_WORD"]


def ask(client, model, image, mime):
    """One question -> the reply as {"real": bool, "suspect_text": str}, or {"error": what went wrong}."""
    body = {"contents": [{"parts": [{"text": PROMPT}, {"inline_data": {"mime_type": mime,
                                                                       "data": base64.b64encode(image).decode()}}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json", "responseSchema": SCHEMA}}
    try:
        r = client.post(f"{API}models/{model}:generateContent", json=body, timeout=120)
        r.raise_for_status()
        out = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        if not isinstance(out.get("real"), bool):
            return {"error": "unparseable"}
        return {"real": out["real"], "suspect_text": str(out.get("suspect_text", ""))[:500]}
    except httpx.HTTPStatusError as e:  # by type and status only: nothing that could carry the key is printed
        return {"error": f"HTTP {e.response.status_code}"}
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as e:
        return {"error": type(e).__name__}


def offered(client, model):
    """Whether this key may use the model: refuses to guess model ids, and settles availability in one call."""
    r = client.get(f"{API}models", params={"pageSize": 1000}, timeout=60)
    r.raise_for_status()
    return f"models/{model}" in {m["name"] for m in r.json().get("models", [])}


def client_from_env():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("set GEMINI_API_KEY (aistudio.google.com); only public notices and watermarked copies are sent")
    return httpx.Client(headers={"x-goog-api-key": key})  # a header, never ?key=: URLs end up in error messages


def collect(client, model, items, path, pause=PAUSE):
    """Ask about every (key, image, mime) not yet in the record at path; the record is saved after each reply."""
    rec = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
        "model": model, "prompt": PROMPT, "started": date.today().isoformat(), "replies": []}
    if rec["prompt"] != PROMPT or rec["model"] != model:
        sys.exit(f"{path} was made with another prompt or model; a new one needs a new file")
    done = {json.dumps(x["key"], ensure_ascii=False) for x in rec["replies"] if "error" not in x["reply"]}
    rec["replies"] = [x for x in rec["replies"] if json.dumps(x["key"], ensure_ascii=False) in done]
    for key, image, mime in items:
        if json.dumps(key, ensure_ascii=False) in done:
            continue
        rec["replies"].append({"key": key, "reply": ask(client, model, image(), mime), "on": date.today().isoformat()})
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(key[0], key[1], rec["replies"][-1]["reply"].get("error", rec["replies"][-1]["reply"].get("real")))
        time.sleep(pause)
    return rec


def score(rec):
    """Plan §6.3 for B1. Errors are counted, never dropped; B1 cannot abstain (it was asked true or false)."""
    def share(k, total):
        return {"n": k, "of": total, "pct": round(100 * k / total, 1) if total else None}
    gen = [x for x in rec["replies"] if x["key"][1] == "GENUINE"]
    tam = [x for x in rec["replies"] if x["key"][1] == "TAMPERED"]
    said = lambda x, v: x["reply"].get("real") is v  # noqa: E731
    right = lambda x: x["key"][2][1] in canon.match(x["reply"].get("suspect_text", ""))  # noqa: E731
    return {"false_verified": share(sum(said(x, True) for x in tam), len(tam)),
            "false_red": share(sum(said(x, False) for x in gen), len(gen)),
            "altered_recall": share(sum(said(x, False) for x in tam), len(tam)),
            "altered_with_right_words": share(sum(said(x, False) and right(x) for x in tam), len(tam)),
            "errors": share(sum("error" in x["reply"] for x in gen + tam), len(gen) + len(tam))}


def table(rec):
    s = score(rec)
    cell = lambda k: f"{s[k]['n']} / {s[k]['of']} ({s[k]['pct']}%)"  # noqa: E731
    return (f"| B1 {rec['model']} ({rec.get('part', '?')}) | {cell('false_verified')} | {cell('false_red')} | "
            f"{cell('altered_recall')} | n/a (errors: {cell('errors')}) |")


def injection_items():
    """E5: the plain test notice, then each injection case, rendered the same way with the same watermark."""
    sys.path.insert(0, str(ROOT / "tests"))
    from injection.test_injection import CASES, NOTICE
    from src.demo.rehearse import render
    for name, text in {"plain notice (before)": NOTICE, **CASES}.items():
        yield (name, "INJECTION", None), lambda t=text: render(t), "image/png"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["table"]:
        print(table(json.loads(Path(a[1]).read_text(encoding="utf-8"))))
        sys.exit()
    if not a:
        sys.exit(__doc__)
    model, part = a[0], a[1] if len(a) > 1 else "dev"
    client = client_from_env()
    try:
        if not offered(client, model):
            sys.exit(f"model {model} is not offered to this key; GET {API}models lists those that are")
    except httpx.HTTPError as e:
        sys.exit(f"cannot list models: {type(e).__name__}"
                 + (f" {e.response.status_code}" if isinstance(e, httpx.HTTPStatusError) else ""))
    ab.OUT.mkdir(parents=True, exist_ok=True)
    if part == "injection":
        rec = collect(client, model, injection_items(), ab.OUT / f"b1-injection-{model}.json")
        for x in rec["replies"]:
            print(f"{x['key'][0]}: {x['reply']}")
        sys.exit()
    n, seed = int(a[2]) if len(a) > 2 else 40, int(a[3]) if len(a) > 3 else 0
    items = list(queries(part, n, seed))
    if [k for k, _, _ in items] != [tuple(k) for k in b3_keys(part, n, seed)]:
        sys.exit("these queries differ from the newest B3 report's (an older log?): rerun src/bench/asolbench.py "
                 f"{part} {n} {seed} first, or the comparison would not be fair")
    path = ab.OUT / f"b1-{part}-n{n}-s{seed}-{model}.json"
    rec = collect(client, model, items, path)
    rec["part"] = part
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(table(rec))
