// The offline verifier's screen. Keys are pinned in the build (pins.json); checkpoints are cached on the device
// after their signatures check out, so a scan works in airplane mode. The QR carries no URL (plan §4.7).
import jsQR from "jsqr";
import pinsJson from "./pins.json";
import { verify, verifyCheckpoint, type Pins } from "./verify.ts";
import "./style.css";

const pins = pinsJson as Pins;
const STORE = "asol.checkpoints";
const SYNCED = "asol.synced";
const OFFICES: Record<string, string> = {
  mopa: "জনপ্রশাসন মন্ত্রণালয়",
  mohpw: "গৃহায়ন ও গণপূর্ত মন্ত্রণালয়",
  nbr: "জাতীয় রাজস্ব বোর্ড",
  bisecb: "মাধ্যমিক ও উচ্চ মাধ্যমিক শিক্ষা বোর্ড, কুমিল্লা",
};

const app = document.getElementById("app")!;
const cached = (): string[] => JSON.parse(localStorage.getItem(STORE) ?? "[]");

function el<K extends keyof HTMLElementTagNameMap>(tag: K, props: Record<string, unknown> = {}, ...kids: (Node | string)[]) {
  const node: HTMLElementTagNameMap[K] = Object.assign(document.createElement(tag), props);
  node.append(...kids);
  return node;
}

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
}

function show(payload: string) {
  const r = verify(payload, cached(), pins);
  const ok = r.fields !== null;
  if (ok && r.carried) {
    // its signatures passed the same checks as a synced checkpoint's: keep it for compact receipts of this tree
    localStorage.setItem(STORE, JSON.stringify([r.carried, ...cached()].slice(0, 50)));
  }
  const box = el("section", { className: `result ${ok ? "green" : "red"}` });
  box.append(el("h2", {}, ok ? "✅ লগে আছে · In the log" : "🔴 যাচাই হয়নি · Not verified"));
  if (r.fields) {
    const f = r.fields;
    box.append(
      el("p", { className: "ask" }, "আপনার কাগজে কি হুবহু এগুলোই লেখা? ", el("span", { className: "en" }, "Does your paper say exactly this?")),
      el("dl", {},
        el("dt", {}, "দপ্তর · Office"), el("dd", { className: "big" }, OFFICES[f.issuer] ?? f.issuer),
        el("dt", {}, "স্মারক · Memo"), el("dd", { className: "big" }, f.memo_no),
        el("dt", {}, "তারিখ · Date"), el("dd", { className: "big" }, f.issued_on),
        el("dt", {}, "সংখ্যা ও তারিখ · Critical numbers"), el("dd", { className: "big" }, f.nums.join(" · ") || "—"),
      ),
    );
    const times = [...(r.cosigned?.values() ?? [])];
    if (times.length) {
      box.append(el("p", { className: "meta" }, `চেকপয়েন্ট · checkpoint ${new Date(Math.min(...times) * 1000).toISOString().slice(0, 16)}Z`));
    }
  }
  box.append(el("ol", { className: "trace" }, ...r.trace.map(([n, good, why]) => el("li", { className: good ? "ok" : "bad" }, `${good ? "✓" : "✗"} ${n}. ${why}`))));
  app.querySelector(".result")?.remove();
  app.append(box);
}

let stream: MediaStream | null = null;

async function scan(video: HTMLVideoElement) {
  stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
  video.srcObject = stream;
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
}

async function fromPhoto(file: File) {
  const bitmap = await createImageBitmap(file);
  const canvas = Object.assign(document.createElement("canvas"), { width: bitmap.width, height: bitmap.height });
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(bitmap, 0, 0);
  const code = jsQR(ctx.getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height);
  code ? show(code.data) : alert("ছবিতে QR পাওয়া যায়নি · No QR code found in the photo");
}

function render() {
  const synced = localStorage.getItem(SYNCED);
  const video = el("video", { playsInline: true, muted: true });
  const paste = el("textarea", { placeholder: "QR-এর লেখা (পরীক্ষার জন্য) · QR text, for testing" });
  app.replaceChildren(
    el("h1", {}, "আসল যাচাই ", el("span", { className: "en" }, "Offline verifier")),
    el("p", { className: "meta" },
      `সংরক্ষিত চেকপয়েন্ট · cached checkpoints: ${cached().length}`,
      el("br"),
      `শেষ সিঙ্ক · last sync: ${synced ? synced.slice(0, 16) + "Z" : "never"}`),
    el("button", { onclick: () => scan(video).catch((e) => alert(e)) }, "📷 QR স্ক্যান করুন · Scan QR"),
    video,
    el("label", { className: "file" }, "🖼️ ছবি থেকে · From a photo",
      el("input", { type: "file", accept: "image/*", onchange: (e: Event) => { const f = (e.target as HTMLInputElement).files?.[0]; if (f) fromPhoto(f); } })),
    el("details", {}, el("summary", {}, "পরীক্ষা · Test"), paste, el("button", { onclick: () => show(paste.value) }, "যাচাই · Verify")),
    el("p", { className: "warn" },
      "শুধু এই অ্যাপ দিয়েই স্ক্যান করুন। অন্য স্ক্যানার যেকোনো কিছু 'সত্য' দেখাতে পারে। ",
      el("span", { className: "en" }, "Scan only with this app: another scanner can show anything as genuine.")),
  );
}

render();
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js");
  // The worker installs after this first load, so it never saw these files: cache them now for airplane mode.
  const own = performance.getEntriesByType("resource").map((e) => e.name)
    .filter((u) => new URL(u).origin === location.origin && !new URL(u).pathname.startsWith("/api/"));
  caches.open("asol-verifier-v1").then((c) => c.addAll([location.pathname, ...own])).catch(() => {});
}
sync();
