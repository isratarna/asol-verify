import { useState, type DragEvent, type FormEvent } from "react";
import jsQR from "jsqr";
import pinsJson from "../../verifier-pwa/src/pins.json";
import { verify, type Pins } from "../../verifier-pwa/src/verify.ts";
import { FLAGS, FOUND_COMPARE, MEANING, REASONS, SOURCES, VERDICTS, type Verdict } from "./i18n";

type Lang = "en" | "bn";

type Notice = {
  notice_id: string;
  issuer_code: string;
  memo_no: string;
  issued_on: string;
  notice_type: string;
  source_url: string;
  raw_sha256: string;
  recorded_from: string;
  log_index: number;
  text_canon: string;
  valid_to: string | null;
  status_reason: string | null;
};

type Result = {
  verdict: Verdict;
  reason: string;
  notice: Notice | null;
  diff: { official: string; shown: string; confidence: number | null }[];
  red_flags: string[];
  claimed_issuer?: string | null;
  coverage?: { covered_from: string; covered_to: string; channel: string };
  log_size?: number;
  checkpoint?: string | null;
  proof?: string[];
  witnessed?: { size: number; witnesses: string[]; cosigned_at: string } | null;
  later?: { notice_id: string; memo_no: string; issued_on: string; source_url: string };
  receipt?: ReceiptView;
};

type Receipt = ReturnType<typeof verify>;
type ReceiptView = {
  fields: { issuer: string; memo_no: string; issued_on: string; nums: string[] } | null;
  trace: [number, boolean, string][];
};

const COPY = {
  en: {
    title: "Asol — Check a government notice",
    navHome: "Check a notice",
    navVerify: "Offline verifier",
    navApi: "API docs",
    eyebrow: "Verify a notice",
    h1Start: "Is this government notice ",
    h1Em: "real?",
    lede: "Upload a screenshot, photo, or PDF of a Bangladeshi government notice to check whether the claimed office really published this exact text, whether digits were altered, and whether it is still in force.",
    pills: ["Five official sources", "Zero retention", "Independent project"],
    uploadTitle: "Upload a notice to verify",
    uploadHint: "Drop a screenshot, photo, or PDF here — checked in memory, never stored.",
    uploadBtn: "Choose an image or PDF",
    pasteLabel: "Paste notice text",
    pastePlaceholder: "Or paste the notice text here…",
    checkBtn: "Check text",
    memoLabel: "Memo lookup",
    memoPlaceholder: "Enter memo number…",
    lookupBtn: "Look up",
    reading: "Reading notice and checking the signed log…",
    diffPlaces: (n: number) => `Differs in ${n} place${n > 1 ? "s" : ""}`,
    coverage: "Coverage",
    logSize: "log size",
    witnessed: "Witnessed checkpoint",
    entries: "entries, cosigned by",
    at: "at",
    officialCol: "Official",
    yoursCol: "In your copy",
    unclear: "(unclear)",
    signedCheckpoint: "Signed checkpoint",
    issuer: "Issuer",
    memo: "Memo",
    issued: "Issued",
    notInForceFrom: "Not in force from",
    cancelledBy: "Cancelled by",
    amendedBy: "Amended by",
    source: "Source",
    fetched: "Fetched",
    logIndex: "Log index",
    officialText: "Official text",
    qrOk: "QR receipt is in the log",
    qrBad: "QR receipt did not verify",
    qrAsk: "Does your paper say exactly this?",
    foundCount: (n: number) => `${n} official notice${n === 1 ? "" : "s"}`,
  },
  bn: {
    title: "Asol — সরকারি নোটিশ যাচাই",
    navHome: "নোটিশ যাচাই",
    navVerify: "অফলাইন যাচাইকারী",
    navApi: "API ডকস",
    eyebrow: "নোটিশ যাচাই",
    h1Start: "এই সরকারি নোটিশটি কি ",
    h1Em: "আসল?",
    lede: "সরকারি নোটিশের স্ক্রিনশট, ছবি বা PDF দিন — দেখুন দাবি করা দপ্তর সত্যিই হুবহু এই লেখা প্রকাশ করেছে কি না, কোনো সংখ্যা বদলানো হয়েছে কি না, এবং এটি এখনো কার্যকর আছে কি না।",
    pills: ["পাঁচটি সরকারি উৎস", "আপনার ফাইল রাখা হয় না", "স্বতন্ত্র প্রকল্প"],
    uploadTitle: "যাচাই করতে নোটিশ আপলোড করুন",
    uploadHint: "স্ক্রিনশট, ছবি বা PDF এখানে রাখুন — মেমোরিতেই পড়া হয়, কখনো সংরক্ষিত হয় না।",
    uploadBtn: "ছবি বা PDF বেছে নিন",
    pasteLabel: "লেখা পেস্ট করে যাচাই",
    pastePlaceholder: "অথবা নোটিশের লেখা এখানে পেস্ট করুন…",
    checkBtn: "লেখা যাচাই করুন",
    memoLabel: "স্মারক নম্বর খুঁজুন",
    memoPlaceholder: "স্মারক নম্বর লিখুন…",
    lookupBtn: "খুঁজুন",
    reading: "নোটিশ পড়া ও স্বাক্ষরিত লগের সাথে মিলিয়ে দেখা হচ্ছে…",
    diffPlaces: (n: number) => `${n} জায়গায় পার্থক্য`,
    coverage: "নজরে থাকা সময়",
    logSize: "লগ আকার",
    witnessed: "সাক্ষী-স্বাক্ষরিত চেকপয়েন্ট",
    entries: "টি ভুক্তি, সহস্বাক্ষরকারী",
    at: "সময়",
    officialCol: "দাপ্তরিক",
    yoursCol: "আপনার কপিতে",
    unclear: "(অস্পষ্ট)",
    signedCheckpoint: "স্বাক্ষরিত চেকপয়েন্ট",
    issuer: "দপ্তর",
    memo: "স্মারক",
    issued: "তারিখ",
    notInForceFrom: "কার্যকর নয় যেদিন থেকে",
    cancelledBy: "বাতিল করেছে",
    amendedBy: "সংশোধন করেছে",
    source: "উৎস",
    fetched: "সংগ্রহ",
    logIndex: "লগ সূচক",
    officialText: "দাপ্তরিক লেখা",
    qrOk: "QR রসিদ লগে আছে",
    qrBad: "QR রসিদ যাচাই হয়নি",
    qrAsk: "আপনার কাগজে কি হুবহু এগুলোই লেখা?",
    foundCount: (n: number) => `${n}টি দাপ্তরিক নোটিশ`,
  },
} as const;

async function readReceipt(file: File): Promise<Receipt | null> {
  if (!file.type.startsWith("image/")) return null;
  const bitmap = await createImageBitmap(file);
  const canvas = Object.assign(document.createElement("canvas"), { width: bitmap.width, height: bitmap.height });
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(bitmap, 0, 0);
  const code = jsQR(ctx.getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height);
  if (!code) return null;
  const r = await fetch("/api/checkpoint/cosigned");
  return verify(code.data, r.ok ? [await r.text()] : [], pinsJson as Pins);
}

async function post(body: FormData): Promise<Result> {
  const r = await fetch("/api/check", { method: "POST", body });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText);
  return r.json();
}

export default function App() {
  const [lang, setLang] = useState<Lang>(() => (document.documentElement.lang === "bn" ? "bn" : "en"));
  const [text, setText] = useState("");
  const [memo, setMemo] = useState("");
  const [fileName, setFileName] = useState<string | null>(null);
  const [drag, setDrag] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [found, setFound] = useState<Notice[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const t = COPY[lang];

  const toggleLang = () => {
    const next: Lang = lang === "bn" ? "en" : "bn";
    setLang(next);
    document.documentElement.lang = next;
    document.title = COPY[next].title;
    try {
      localStorage.setItem("asol-lang", next);
    } catch {
      // ignore storage failure
    }
  };

  async function run(job: () => Promise<void>) {
    setBusy(true);
    setError(null);
    setResult(null);
    setReceipt(null);
    setFound(null);
    try {
      await job();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  const checkFile = (file: File) =>
    run(async () => {
      setFileName(file.name);
      setReceipt(await readReceipt(file).catch(() => null));
      const body = new FormData();
      body.append("file", file);
      setResult(await post(body));
    });

  const checkText = (e: FormEvent) => {
    e.preventDefault();
    if (!text.trim() || busy) return;
    setFileName(null);
    run(async () => {
      const body = new FormData();
      body.append("text", text);
      setResult(await post(body));
    });
  };

  const lookup = (e: FormEvent) => {
    e.preventDefault();
    if (!memo.trim() || busy) return;
    setFileName(null);
    run(async () => {
      const r = await fetch(`/api/lookup?memo=${encodeURIComponent(memo)}`);
      if (!r.ok) throw new Error(r.statusText);
      setFound((await r.json()).notices);
    });
  };

  const onDrop = (e: DragEvent<HTMLLabelElement>) => {
    e.preventDefault();
    setDrag(false);
    const f = e.dataTransfer.files?.[0];
    if (f && !busy) checkFile(f);
  };

  return (
    <>
      <header className="nav">
        <div className="wrap">
          <a className="brand" href="/">
            <b>Asol</b>
            {lang === "bn" && <span lang="bn">আসল</span>}
          </a>
          <ul className="nav-links">
            <li><a href="/" aria-current="page">{t.navHome}</a></li>
            <li><a href="/verify/">{t.navVerify}</a></li>
            <li><a href="/api/docs">{t.navApi}</a></li>
          </ul>
          <button type="button" className="lang" onClick={toggleLang}>
            {lang === "bn" ? "English" : "বাংলা"}
          </button>
        </div>
      </header>

      <main className="wrap">
        <section className="hero">
          <p className="eyebrow">{t.eyebrow}</p>
          <h1>
            {t.h1Start}
            <em>{t.h1Em}</em>
          </h1>
          <p className="lede">{t.lede}</p>
          <div className="meta-pills">
            {t.pills.map((p) => (
              <span key={p}>{p}</span>
            ))}
          </div>
        </section>

        <section className="workspace" aria-label={t.eyebrow}>
          <label
            htmlFor="notice-file"
            className={`card upload-card${drag ? " drag" : ""}`}
            onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={onDrop}
          >
            <input
              id="notice-file"
              name="file"
              type="file"
              className="visually-hidden"
              accept="application/pdf,image/png,image/jpeg"
              disabled={busy}
              onChange={(e) => e.target.files?.[0] && checkFile(e.target.files[0])}
            />
            <span className="upload-icon" aria-hidden="true">📄</span>
            <h2>{t.uploadTitle}</h2>
            <p>{t.uploadHint}</p>
            <span className="btn">{t.uploadBtn}</span>
            {fileName && <span className="file-chip">{fileName}</span>}
          </label>

          <div className="side-tools">
            <form className="card tool-card" onSubmit={checkText}>
              <label htmlFor="paste-text">{t.pasteLabel}</label>
              <textarea
                id="paste-text"
                name="text"
                placeholder={t.pastePlaceholder}
                value={text}
                onChange={(e) => setText(e.target.value)}
              />
              <div>
                <button type="submit" className="btn ghost small" disabled={busy || !text.trim()}>
                  {t.checkBtn}
                </button>
              </div>
            </form>

            <search>
              <form className="card tool-card" onSubmit={lookup}>
                <label htmlFor="memo-input">{t.memoLabel}</label>
                <div className="tool-row">
                  <input
                    id="memo-input"
                    name="memo"
                    type="search"
                    autoCorrect="off"
                    autoCapitalize="none"
                    spellCheck={false}
                    placeholder={t.memoPlaceholder}
                    value={memo}
                    onChange={(e) => setMemo(e.target.value)}
                  />
                  <button type="submit" className="btn ghost small" disabled={busy || !memo.trim()}>
                    {t.lookupBtn}
                  </button>
                </div>
              </form>
            </search>
          </div>
        </section>

        {busy && <p className="busy-bar" role="status" aria-live="polite">{t.reading}</p>}
        {error && <p className="error-card" role="alert">{error}</p>}
        {(receipt ?? result?.receipt) && <ReceiptCard receipt={(receipt ?? result?.receipt)!} lang={lang} />}
        {result && <Verdict result={result} lang={lang} />}
        {found && (
          <section className="found-section">
            <h2>{t.foundCount(found.length)}</h2>
            {found.map((n) => (
              <NoticeCard key={n.notice_id} notice={n} lang={lang} />
            ))}
          </section>
        )}
      </main>

      <footer className="site">
        <div className="wrap">
          <p>{MEANING[lang]}</p>
          <p>{SOURCES[lang]}</p>
        </div>
      </footer>
    </>
  );
}

function Verdict({ result, lang }: { result: Result; lang: Lang }) {
  const t = COPY[lang];
  const found = result.verdict === "CANT_VERIFY" && result.notice !== null && result.diff.length > 0;
  const v = found ? FOUND_COMPARE : VERDICTS[result.verdict];
  const reason = REASONS[result.reason];
  return (
    <section className={`verdict-card ${v.tone}`}>
      <div className="verdict-head">
        <h2 className="vstamp">{v[lang]}</h2>
      </div>
      {reason && <p className="verdict-reason">{reason[lang]}</p>}
      {found && <p className="meta-line">{t.diffPlaces(result.diff.length)}</p>}
      {result.coverage && (
        <p className="meta-line">
          {t.coverage}: {result.coverage.covered_from} – {result.coverage.covered_to}
          {result.log_size !== undefined && ` · ${t.logSize} ${result.log_size}`}
        </p>
      )}
      {result.witnessed && (
        <p className="meta-line">
          {t.witnessed}: {result.witnessed.size} {t.entries} {result.witnessed.witnesses.join(", ")} {t.at}{" "}
          {result.witnessed.cosigned_at.replace("+00:00", "Z")}
        </p>
      )}
      {result.diff.length > 0 && (
        <div className="table-wrap">
          <table className="results">
            <thead>
              <tr>
                <th scope="col">{t.officialCol}</th>
                <th scope="col">{t.yoursCol}</th>
              </tr>
            </thead>
            <tbody>
              {result.diff.map((d, i) => (
                <tr key={i}>
                  <td>
                    <del>{d.official || "—"}</del>
                  </td>
                  <td>
                    <ins>{d.shown || "—"}</ins>
                    {d.confidence !== null && d.confidence < 80 && <span className="unclear">{t.unclear}</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {result.red_flags.length > 0 && (
        <ul className="flags">
          {result.red_flags.map((f) => (
            <li key={f}>⚠ {FLAGS[f]?.[lang] ?? f}</li>
          ))}
        </ul>
      )}
      {result.notice && <NoticeCard notice={result.notice} later={result.later} lang={lang} />}
      {result.checkpoint && (
        <details className="disclosure">
          <summary>{t.signedCheckpoint}</summary>
          <pre>{result.checkpoint}</pre>
        </details>
      )}
    </section>
  );
}

function Later({ later }: { later: NonNullable<Result["later"]> }) {
  return (
    <a href={later.source_url} target="_blank" rel="noreferrer">
      {later.memo_no} ({later.issued_on})
    </a>
  );
}

function NoticeCard({ notice, later, lang }: { notice: Notice; later?: Result["later"]; lang: Lang }) {
  const t = COPY[lang];
  return (
    <article className="notice-box">
      <dl>
        <dt>{t.issuer}</dt>
        <dd>{notice.issuer_code}</dd>
        <dt>{t.memo}</dt>
        <dd>{notice.memo_no}</dd>
        <dt>{t.issued}</dt>
        <dd>{notice.issued_on}</dd>
        {notice.valid_to && (
          <>
            <dt>{t.notInForceFrom}</dt>
            <dd>{notice.valid_to}</dd>
          </>
        )}
        {notice.status_reason?.startsWith("CANCELLED_BY:") && (
          <>
            <dt>{t.cancelledBy}</dt>
            <dd>{later ? <Later later={later} /> : notice.status_reason.slice("CANCELLED_BY:".length)}</dd>
          </>
        )}
        {notice.status_reason?.startsWith("AMENDED_BY:") && (
          <>
            <dt>{t.amendedBy}</dt>
            <dd>{later ? <Later later={later} /> : notice.status_reason.slice("AMENDED_BY:".length)}</dd>
          </>
        )}
        <dt>{t.source}</dt>
        <dd>
          <a href={notice.source_url} target="_blank" rel="noreferrer noopener">
            {notice.source_url}
          </a>
        </dd>
        <dt>{t.fetched}</dt>
        <dd>{notice.recorded_from}</dd>
        <dt>{t.logIndex}</dt>
        <dd>{notice.log_index}</dd>
      </dl>
      <details className="disclosure">
        <summary>{t.officialText}</summary>
        <pre className="text">{notice.text_canon}</pre>
      </details>
    </article>
  );
}

function ReceiptCard({ receipt, lang }: { receipt: ReceiptView; lang: Lang }) {
  const t = COPY[lang];
  const f = receipt.fields;
  return (
    <section className={`verdict-card ${f ? "green" : "red"}`}>
      <div className="verdict-head">
        <h2 className="vstamp">{f ? `✓ ${t.qrOk}` : `✗ ${t.qrBad}`}</h2>
      </div>
      {f && (
        <p className="verdict-reason">
          {t.qrAsk} <strong>{f.memo_no}</strong> · {f.issued_on} · {f.issuer}
          {f.nums.length > 0 && <> · {f.nums.join(" · ")}</>}
        </p>
      )}
      <ol className="trace-box">
        {receipt.trace.map(([n, ok, why]) => (
          <li key={n} className={ok ? "ok" : "bad"}>
            {n}. {why}
          </li>
        ))}
      </ol>
    </section>
  );
}
