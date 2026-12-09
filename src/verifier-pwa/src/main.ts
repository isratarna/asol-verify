// The offline verifier's screen. Keys are pinned in the build (pins.json); checkpoints are cached on the device
// after their signatures check out, so a scan works in airplane mode. The QR carries no URL (plan §4.7).
import jsQR from "jsqr";
import pinsJson from "./pins.json";
import { verify, verifyCheckpoint, type Pins } from "./verify.ts";
import "./style.css";

const pins = pinsJson as Pins;
const STORE = "asol.checkpoints";
const SYNCED = "asol.synced";
const LANG_KEY = "asol-lang";
type Lang = "en" | "bn";

const OFFICES: Record<Lang, Record<string, string>> = {
  en: {
    mopa: "Ministry of Public Administration",
    mohpw: "Ministry of Housing and Public Works",
    nbr: "National Board of Revenue",
    bisecb: "Cumilla Education Board",
  },
  bn: {
    mopa: "জনপ্রশাসন মন্ত্রণালয়",
    mohpw: "গৃহায়ন ও গণপূর্ত মন্ত্রণালয়",
    nbr: "জাতীয় রাজস্ব বোর্ড",
    bisecb: "মাধ্যমিক ও উচ্চ মাধ্যমিক শিক্ষা বোর্ড, কুমিল্লা",
  },
};

const T = {
  en: {
    title: "Asol — Offline verifier",
    eyebrow: "Offline verifier",
    headingStart: "Check a QR receipt ",
    headingEm: "offline.",
    lede: "Verifies the Merkle inclusion proof and cosigned checkpoint locally using pinned keys — works in airplane mode.",
    cached: "Cached checkpoints",
    lastSync: "Last sync",
    never: "never",
    scanBtn: "📷 Scan QR with camera",
    photoBtn: "🖼️ Upload receipt photo",
    noQr: "No QR code found in the photo",
    testSummary: "Paste QR text (for testing)",
    testPlaceholder: "Paste raw QR payload text…",
    verifyBtn: "Verify payload",
    warn: "Scan only with this app: another scanner can show anything as genuine.",
    okHead: "In the log",
    badHead: "Not verified",
    ask: "Does your paper say exactly this?",
    office: "Office",
    memo: "Memo",
    date: "Date",
    nums: "Critical numbers",
    checkpoint: "Checkpoint",
  },
  bn: {
    title: "আসল যাচাই — অফলাইন যাচাইকারী",
    eyebrow: "অফলাইন যাচাইকারী",
    headingStart: "ইন্টারনেট ছাড়াই ",
    headingEm: "QR রসিদ যাচাই করুন।",
    lede: "অ্যাপের ভেতরে থাকা চাবি দিয়ে মার্কল অন্তর্ভুক্তির প্রমাণ ও সাক্ষী-স্বাক্ষরিত চেকপয়েন্ট যাচাই করে — এয়ারপ্লেন মোডেও চলে।",
    cached: "সংরক্ষিত চেকপয়েন্ট",
    lastSync: "শেষ সিঙ্ক",
    never: "কখনো নয়",
    scanBtn: "📷 ক্যামেরায় QR স্ক্যান",
    photoBtn: "🖼️ রসিদের ছবি দিন",
    noQr: "ছবিতে QR পাওয়া যায়নি",
    testSummary: "QR লেখা পেস্ট করুন (পরীক্ষার জন্য)",
    testPlaceholder: "QR-এর লেখা এখানে পেস্ট করুন…",
    verifyBtn: "যাচাই করুন",
    warn: "শুধু এই অ্যাপ দিয়েই স্ক্যান করুন। অন্য স্ক্যানার যেকোনো কিছু 'সত্য' দেখাতে পারে।",
    okHead: "লগে আছে",
    badHead: "যাচাই হয়নি",
    ask: "আপনার কাগজে কি হুবহু এগুলোই লেখা?",
    office: "দপ্তর",
    memo: "স্মারক",
    date: "তারিখ",
    nums: "সংখ্যা ও তারিখ",
    checkpoint: "চেকপয়েন্ট",
  },
} as const;

const BN_DIGITS = "০১২৩৪৫৬৭৮৯";
const toBn = (s: string | number) => String(s).replace(/\d/g, (d) => BN_DIGITS[Number(d)]);
const getLang = (): Lang => (document.documentElement.lang === "bn" ? "bn" : "en");
const fmt = (s: string | number, lang = getLang()) => (lang === "bn" ? toBn(s) : String(s));

const app = document.getElementById("app")!;
const cached = (): string[] => JSON.parse(localStorage.getItem(STORE) ?? "[]");
let lastPayload: string | null = null;
let lastFileName: string | null = null;

function el<K extends keyof HTMLElementTagNameMap>(tag: K, props: Record<string, unknown> = {}, ...kids: (Node | string)[]) {
  const node: HTMLElementTagNameMap[K] = Object.assign(document.createElement(tag), props);
  node.append(...kids);
  return node;
}

function setLang(lang: Lang) {
  document.documentElement.lang = lang;
  document.title = T[lang].title;
  try {
    localStorage.setItem(LANG_KEY, lang);
  } catch {
    // ignore storage errors
  }
  render();
  if (lastPayload !== null) show(lastPayload);
}

document.getElementById("lang-btn")?.addEventListener("click", () => {
  setLang(getLang() === "bn" ? "en" : "bn");
});

async function sync() {
  // Only a checkpoint that passes the pinned log key and the witness quorum is kept.
  try {
    const r = await fetch("/api/checkpoint/cosigned", { cache: "no-store" });
    if (!r.ok) return;
    const note = await r.text();
    verifyCheckpoint(note, pins);
    const all = cached().filter((c) => c !== note);
    localStorage.setItem(STORE, JSON.stringify([note, ...all].slice(0, 50)));
    localStorage.setItem(SYNCED, new Date().toISOString());
  } catch {
    // offline, or a checkpoint that fails verification: keep what we have
  }
  render();
  if (lastPayload !== null) show(lastPayload);
}

function show(payload: string) {
  lastPayload = payload;
  const lang = getLang();
  const t = T[lang];
  const r = verify(payload, cached(), pins);
  const ok = r.fields !== null;
  if (ok && r.carried) {
    // its signatures passed the same checks as a synced checkpoint's: keep it for compact receipts of this tree
    localStorage.setItem(STORE, JSON.stringify([r.carried, ...cached()].slice(0, 50)));
  }
  const box = el("section", { className: `result ${ok ? "green" : "red"}` });
  box.append(el("h2", { className: "vstamp" }, ok ? `✓ ${t.okHead}` : `✗ ${t.badHead}`));
  if (r.fields) {
    const f = r.fields;
    box.append(
      el("p", { className: "ask" }, t.ask),
      el("dl", {},
        el("dt", {}, t.office), el("dd", { className: "big" }, OFFICES[lang][f.issuer] ?? f.issuer),
        el("dt", {}, t.memo), el("dd", { className: "big" }, f.memo_no),
        el("dt", {}, t.date), el("dd", { className: "big" }, f.issued_on),
        el("dt", {}, t.nums), el("dd", { className: "big" }, f.nums.join(" · ") || "—"),
      ),
    );
    const times = [...(r.cosigned?.values() ?? [])];
    if (times.length) {
      box.append(el("p", { className: "meta" }, `${t.checkpoint}: ${new Date(Math.min(...times) * 1000).toISOString().slice(0, 16)}Z`));
    }
  }
  box.append(el("ol", { className: "trace" }, ...r.trace.map(([n, good, why]) => el("li", { className: good ? "ok" : "bad" }, `${fmt(n, lang)}. ${why}`))));
  app.querySelector(".result")?.remove();
  app.append(box);
}

let stream: MediaStream | null = null;

async function scan(video: HTMLVideoElement) {
  stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
  video.srcObject = stream;
  video.classList.add("on");
  await video.play();
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d", { willReadFrequently: true })!;
  const tick = () => {
    if (!stream) return;
    if (video.videoWidth) {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      ctx.drawImage(video, 0, 0);
      const code = jsQR(ctx.getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height);
      if (code) {
        stop();
        return show(code.data);
      }
    }
    requestAnimationFrame(tick);
  };
  tick();
}

function stop() {
  stream?.getTracks().forEach((t) => t.stop());
  stream = null;
  app.querySelector("video")?.classList.remove("on");
}

async function fromPhoto(file: File) {
  lastFileName = file.name;
  const chip = app.querySelector(".file-chip");
  if (chip) chip.textContent = file.name;
  else {
    const card = app.querySelector(".card");
    if (card) card.insertBefore(el("span", { className: "file-chip" }, file.name), card.querySelector("video"));
  }
  const bitmap = await createImageBitmap(file);
  const canvas = Object.assign(document.createElement("canvas"), { width: bitmap.width, height: bitmap.height });
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(bitmap, 0, 0);
  const code = jsQR(ctx.getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height);
  code ? show(code.data) : alert(T[getLang()].noQr);
}

function render() {
  const lang = getLang();
  const t = T[lang];
  document.title = t.title;
  const synced = localStorage.getItem(SYNCED);
  const video = el("video", { playsInline: true, muted: true });
  const paste = el("textarea", { placeholder: t.testPlaceholder });
  const fileInput = el("input", {
    id: "qr-photo",
    type: "file",
    className: "visually-hidden",
    accept: "image/*",
    onchange: (e: Event) => {
      const f = (e.target as HTMLInputElement).files?.[0];
      if (f) fromPhoto(f);
    },
  });
  const card = el(
    "section",
    { className: "card" },
    el(
      "div",
      { className: "btn-row" },
      el("button", { type: "button", className: "btn", onclick: () => scan(video).catch((e) => alert(e)) }, t.scanBtn),
      el("label", { htmlFor: "qr-photo", className: "btn ghost" }, fileInput, t.photoBtn),
    ),
    ...(lastFileName ? [el("span", { className: "file-chip" }, lastFileName)] : []),
    video,
    el(
      "details",
      { className: "test-box" },
      el("summary", {}, t.testSummary),
      paste,
      el("button", { type: "button", className: "btn ghost small", onclick: () => show(paste.value) }, t.verifyBtn),
    ),
    el("p", { className: "warn" }, t.warn),
  );
  app.replaceChildren(
    el(
      "section",
      {},
      el("p", { className: "eyebrow" }, t.eyebrow),
      el("h1", {}, t.headingStart, el("em", {}, t.headingEm)),
      el("p", { className: "lede" }, t.lede),
      el(
        "div",
        { className: "meta-pills" },
        el("span", {}, `${t.cached}: ${fmt(cached().length, lang)}`),
        el("span", {}, `${t.lastSync}: ${synced ? synced.slice(0, 16) + "Z" : t.never}`),
      ),
    ),
    card,
  );
}

render();
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js");
  // The worker installs after this first load, so it never saw these files: cache them now for airplane mode.
  const own = performance.getEntriesByType("resource").map((e) => e.name)
    .filter((u) => new URL(u).origin === location.origin && !new URL(u).pathname.startsWith("/api/"));
  caches.open("asol-verifier-v6").then((c) => c.addAll([location.pathname, ...own])).catch(() => {});
}
sync();
