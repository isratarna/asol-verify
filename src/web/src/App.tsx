import { useState } from "react";
import jsQR from "jsqr";
import pinsJson from "../../verifier-pwa/src/pins.json";
import { verify, type Pins } from "../../verifier-pwa/src/verify.ts";
import { FLAGS, FOUND_COMPARE, MEANING, REASONS, SOURCES, VERDICTS, type Verdict } from "./i18n";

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
  receipt?: ReceiptView; // a stamped PDF's embedded receipt, checked by the server against the pinned keys
};

type Receipt = ReturnType<typeof verify>;
type ReceiptView = {
  fields: { issuer: string; memo_no: string; issued_on: string; nums: string[] } | null;
  trace: [number, boolean, string][];
};

/** Plan §4.6 step 1: a QR receipt in the image takes the cryptographic path, the offline verifier's own code. */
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
  const [text, setText] = useState("");
  const [memo, setMemo] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [found, setFound] = useState<Notice[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
      setReceipt(await readReceipt(file).catch(() => null));
      const body = new FormData();
      body.append("file", file);
      setResult(await post(body));
    });

  const checkText = () =>
    run(async () => {
      const body = new FormData();
      body.append("text", text);
      setResult(await post(body));
    });

  const lookup = () =>
    run(async () => {
      const r = await fetch(`/api/lookup?memo=${encodeURIComponent(memo)}`);
      if (!r.ok) throw new Error(r.statusText);
      setFound((await r.json()).notices);
    });

  return (
    <main>
      <header className="masthead">
        <div className="nameplate">
          <aside className="ear">
            <p>
              <strong>পাঁচটি উৎস</strong>
              <span className="en">Public Administration · Housing · Revenue Board · Cumilla Board · Gazette</span>
            </p>
          </aside>
          <h1>Is It Asol?</h1>
          <aside className="ear">
            <p>
              <strong>আপনার ফাইল রাখা হয় না</strong>
              <span className="en">Your upload is never stored</span>
            </p>
          </aside>
        </div>
        <p className="dateline">
          <span>স্বতন্ত্র প্রকল্প</span>
          <span>{new Date().toLocaleDateString("bn-BD", { dateStyle: "full" })}</span>
          <span className="en">Not a government service</span>
        </p>
        <h2 className="headline">এই নোটিশটি কি আসল?</h2>
        <p className="subhead">Check a government notice before you share it</p>
        <div className="lead">
          <p>সরকারি নোটিশের স্ক্রিনশট, ছবি বা PDF দিন — দেখুন দপ্তর সত্যিই এটি প্রকাশ করেছে কি না।</p>
          <p lang="en">Give a screenshot, photo or PDF of a government notice to see whether the office really published it.</p>
        </div>
      </header>

      <section className="inputs">
        <label className="drop">
          <input
            type="file"
            accept="application/pdf,image/png,image/jpeg"
            disabled={busy}
            onChange={(e) => e.target.files?.[0] && checkFile(e.target.files[0])}
          />
          <strong>ছবি বা PDF বেছে নিন</strong>
          <span className="en">Choose an image or PDF</span>
        </label>

        <div className="row">
          <h2>
            লেখা যাচাই <span className="en">Pasted text</span>
          </h2>
          <textarea
            placeholder="অথবা নোটিশের লেখা এখানে পেস্ট করুন · or paste the notice text"
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <button disabled={busy || !text.trim()} onClick={checkText}>
            যাচাই করুন <span className="en">Check</span>
          </button>
        </div>

        <div className="row">
          <h2>
            স্মারক খোঁজ <span className="en">Memo lookup</span>
          </h2>
          <input
            placeholder="স্মারক নম্বর · memo number"
            value={memo}
            onChange={(e) => setMemo(e.target.value)}
          />
          <button disabled={busy || !memo.trim()} onClick={lookup}>
            খুঁজুন <span className="en">Look up</span>
          </button>
        </div>
      </section>

      {busy && <p className="busy">পড়া হচ্ছে… Reading…</p>}
      {error && <p className="error">{error}</p>}
      {(receipt ?? result?.receipt) && <ReceiptCard receipt={(receipt ?? result?.receipt)!} />}
      {result && <Verdict result={result} />}
      {found && (
        <section className="found">
          <h2>
            {found.length} টি দাপ্তরিক নোটিশ <span className="en">official notice(s)</span>
          </h2>
          {found.map((n) => (
            <NoticeCard key={n.notice_id} notice={n} />
          ))}
        </section>
      )}

      <footer>
        {MEANING.bn}
        <span className="en"> {MEANING.en}</span>
        <br />
        {SOURCES.bn}
        <span className="en"> {SOURCES.en}</span>
      </footer>
    </main>
  );
}

function Verdict({ result }: { result: Result }) {
  // Found but not proven either way: lead with the evidence, not with "can't verify".
  const found = result.verdict === "CANT_VERIFY" && result.notice !== null && result.diff.length > 0;
  const v = found ? FOUND_COMPARE : VERDICTS[result.verdict];
  const reason = REASONS[result.reason];
  return (
    <section className={`verdict ${v.tone}`}>
      <h2>
        {v.bn} <span className="en">{v.en}</span>
      </h2>
      {reason && (
        <p>
          {reason.bn} <span className="en">{reason.en}</span>
        </p>
      )}
      {found && (
        <p className="meta">
          {result.diff.length} জায়গায় পার্থক্য · differs in {result.diff.length} place{result.diff.length > 1 ? "s" : ""}
        </p>
      )}
      {result.coverage && (
        <p className="meta">
          নজরে থাকা সময় · coverage: {result.coverage.covered_from} – {result.coverage.covered_to}
          {result.log_size !== undefined && ` · log size ${result.log_size}`}
        </p>
      )}
      {result.witnessed && (
        <p className="meta">
          সাক্ষী-স্বাক্ষরিত চেকপয়েন্ট · witnessed checkpoint: {result.witnessed.size} entries, cosigned by{" "}
          {result.witnessed.witnesses.join(", ")} at {result.witnessed.cosigned_at.replace("+00:00", "Z")}
        </p>
      )}
      {result.diff.length > 0 && (
        <table className="diff">
          <thead>
            <tr>
              <th>দাপ্তরিক · Official</th>
              <th>আপনার কপিতে · In your copy</th>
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
                  {d.confidence !== null && d.confidence < 80 && <small> (অস্পষ্ট · unclear)</small>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {result.red_flags.length > 0 && (
        <ul className="flags">
          {result.red_flags.map((f) => (
            <li key={f}>
              ⚠️ {FLAGS[f]?.bn ?? f} <span className="en">{FLAGS[f]?.en}</span>
            </li>
          ))}
        </ul>
      )}
      {result.notice && <NoticeCard notice={result.notice} later={result.later} />}
      {result.checkpoint && (
        <details>
          <summary>স্বাক্ষরিত চেকপয়েন্ট · Signed checkpoint</summary>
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

function NoticeCard({ notice, later }: { notice: Notice; later?: Result["later"] }) {
  return (
    <article className="notice">
      <dl>
        <dt>দপ্তর · Issuer</dt>
        <dd>{notice.issuer_code}</dd>
        <dt>স্মারক · Memo</dt>
        <dd>{notice.memo_no}</dd>
        <dt>তারিখ · Issued</dt>
        <dd>{notice.issued_on}</dd>
        {notice.valid_to && (
          <>
            <dt>কার্যকর নয় যেদিন থেকে · Not in force from</dt>
            <dd>{notice.valid_to}</dd>
          </>
        )}
        {notice.status_reason?.startsWith("CANCELLED_BY:") && (
          <>
            <dt>বাতিল করেছে · Cancelled by</dt>
            <dd>{later ? <Later later={later} /> : notice.status_reason.slice("CANCELLED_BY:".length)}</dd>
          </>
        )}
        {notice.status_reason?.startsWith("AMENDED_BY:") && (
          <>
            <dt>সংশোধন করেছে · Amended by</dt>
            <dd>{later ? <Later later={later} /> : notice.status_reason.slice("AMENDED_BY:".length)}</dd>
          </>
        )}
        <dt>উৎস · Source</dt>
        <dd>
          <a href={notice.source_url} target="_blank" rel="noreferrer noopener">
            {notice.source_url}
          </a>
        </dd>
        <dt>সংগ্রহ · Fetched</dt>
        <dd>{notice.recorded_from}</dd>
        <dt>লগ · Log index</dt>
        <dd>{notice.log_index}</dd>
      </dl>
      <details>
        <summary>দাপ্তরিক লেখা · Official text</summary>
        <pre className="text">{notice.text_canon}</pre>
      </details>
    </article>
  );
}

function ReceiptCard({ receipt }: { receipt: ReceiptView }) {
  const f = receipt.fields;
  return (
    <section className={`verdict ${f ? "green" : "red"}`}>
      <h2>
        {f ? "✓ QR রসিদ লগে আছে" : "✗ QR রসিদ যাচাই হয়নি"}{" "}
        <span className="en">{f ? "QR receipt is in the log" : "QR receipt did not verify"}</span>
      </h2>
      {f && (
        <p>
          আপনার কাগজে কি হুবহু এগুলোই লেখা? <span className="en">Does your paper say exactly this?</span>{" "}
          <strong>{f.memo_no}</strong> · {f.issued_on} · {f.issuer}
          {f.nums.length > 0 && <> · {f.nums.join(" · ")}</>}
        </p>
      )}
      <ol className="trace">
        {receipt.trace.map(([n, ok, why]) => (
          <li key={n} className={ok ? "ok" : "bad"}>
            {ok ? "✓" : "✗"} {n}. {why}
          </li>
        ))}
      </ol>
    </section>
  );
}
