// Motion and the two demos. The pages read fine without this file; it only adds life on top.
document.documentElement.classList.add("js");
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
const fine = matchMedia("(pointer: fine)").matches;
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
const BN_DIGITS = "০১২৩৪৫৬৭৮৯";
const toBn = (s) => String(s).replace(/\d/g, (d) => BN_DIGITS[d]);
const getLang = () => (document.documentElement.lang === "bn" ? "bn" : "en");
const fmtNum = (n, lang = getLang()) => {
  const s = Number(n).toLocaleString("en");
  return lang === "bn" ? toBn(s) : s;
};
let syncDemoLang = null;
let syncLightboxLang = null;

function applyLang(lang) {
  const next = lang === "bn" ? "bn" : "en";
  document.documentElement.lang = next;
  try { localStorage.setItem("asol-lang", next); } catch {}
  const titleEl = $("title");
  if (titleEl?.dataset.bn) {
    document.documentElement.dataset.enTitle ??= document.title;
    document.title = next === "bn" ? titleEl.dataset.bn : document.documentElement.dataset.enTitle;
  }
  $$("[data-bn-aria-label]").forEach((el) => {
    el.dataset.enAriaLabel ??= el.getAttribute("aria-label") ?? "";
    el.setAttribute("aria-label", next === "bn" ? el.dataset.bnAriaLabel : el.dataset.enAriaLabel);
  });
  $$("img[data-bn-alt]").forEach((img) => {
    img.dataset.enAlt ??= img.alt;
    img.alt = next === "bn" ? img.dataset.bnAlt : img.dataset.enAlt;
  });
  $$("[data-digits]").forEach((el) => {
    el.dataset.enDigits ??= el.textContent;
    el.textContent = next === "bn" ? toBn(el.dataset.enDigits) : el.dataset.enDigits;
  });
  $$("[data-count]").forEach((el) => {
    const to = Number(el.dataset.count);
    if (!to || reduce || el.dataset.counted === "1") el.textContent = fmtNum(to, next);
  });
  const langBtn = $(".lang");
  if (langBtn) {
    langBtn.setAttribute("aria-label", next === "bn" ? "English — ইংরেজিতে দেখুন" : "বাংলা — Switch to Bangla");
  }
  syncDemoLang?.();
  syncLightboxLang?.();
}

$(".lang")?.addEventListener("click", () => applyLang(getLang() === "bn" ? "en" : "bn"));

// ── Navigation: shrink on scroll, progress bar, mobile menu ──
const nav = $(".nav");
const bar = $(".progress");
const menuBtn = $(".menu");
const setMenu = (open) => {
  if (!nav) return;
  nav.classList.toggle("open", open);
  menuBtn?.setAttribute("aria-expanded", String(open));
};
const onScroll = () => {
  const h = document.documentElement;
  nav?.classList.toggle("scrolled", h.scrollTop > 10);
  bar?.style.setProperty("--p", h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight));
};
addEventListener("scroll", onScroll, { passive: true });
onScroll();
menuBtn?.addEventListener("click", () => setMenu(!nav.classList.contains("open")));
$$(".nav ul a").forEach((a) => a.addEventListener("click", () => setMenu(false)));
addEventListener("keydown", (e) => {
  if (e.key === "Escape" && nav?.classList.contains("open")) {
    setMenu(false);
    menuBtn?.focus();
  }
});

// ── Headlines rise word by word ──
$$(".split").forEach((el) => {
  let i = 0;
  const word = (node) => {
    const w = document.createElement("span");
    const s = document.createElement("span");
    w.className = "w";
    s.style.setProperty("--i", i++);
    w.append(s);
    s.append(node);
    return w;
  };
  const walk = (parent) => {
    for (const n of [...parent.childNodes]) {
      if (n.nodeType === 3) {
        const frag = document.createDocumentFragment();
        for (const t of n.textContent.split(/(\s+)/)) {
          if (!t) continue;
          frag.append(/^\s+$/.test(t) ? t : word(document.createTextNode(t)));
        }
        n.replaceWith(frag);
      } else if (n.nodeType === 1 && n.matches(".rotator")) {
        const ph = document.createComment("");
        n.replaceWith(ph);
        ph.replaceWith(word(n));
      } else if (n.nodeType === 1 && n.tagName !== "BR") {
        if (n.matches(".en, .bn")) i = 0;
        walk(n);
      }
    }
  };
  walk(el);
});

// ── Reveal on scroll ──
const seen = new IntersectionObserver(
  (entries) =>
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add("in");
      e.target.dispatchEvent(new Event("reveal"));
      seen.unobserve(e.target);
    }),
  { threshold: 0.15, rootMargin: "0px 0px -40px 0px" },
);
$$(".reveal, .split, .steps4, .merkle, .compare, [data-count], .qr-wrap").forEach((el) => seen.observe(el));

// ── Numbers count up when they come into view ──
$$("[data-count]").forEach((el) => {
  const to = Number(el.dataset.count);
  if (reduce || !to) {
    el.textContent = fmtNum(to);
    return;
  }
  el.textContent = fmtNum(0);
  el.addEventListener("reveal", () => {
    const t0 = performance.now();
    const tick = (now) => {
      const k = Math.min(1, (now - t0) / 1600);
      el.textContent = fmtNum(Math.round(to * (1 - (1 - k) ** 4)));
      if (k < 1) requestAnimationFrame(tick);
      else el.dataset.counted = "1";
    };
    requestAnimationFrame(tick);
  });
});

// ── Rotating word in the hero ──
$$(".rotator").forEach((r) => {
  const items = $$(":scope > span", r);
  items[0].classList.add("on");
  if (reduce) return;
  let i = 0;
  setInterval(() => {
    const prev = items[i];
    prev.classList.replace("on", "off");
    setTimeout(() => prev.classList.remove("off"), 650);
    i = (i + 1) % items.length;
    items[i].classList.add("on");
  }, 2600);
});

// ── Pointer parallax and tilt ──
const hero = $(".hero");
if (hero && fine && !reduce) {
  hero.addEventListener("pointermove", (e) => {
    const r = hero.getBoundingClientRect();
    hero.style.setProperty("--mx", ((e.clientX - r.left) / r.width - 0.5) * 2);
    hero.style.setProperty("--my", ((e.clientY - r.top) / r.height - 0.5) * 2);
  });
}
const notice = $(".notice");
if (notice && fine && !reduce) {
  const area = notice.parentElement;
  area.addEventListener("pointermove", (e) => {
    const r = notice.getBoundingClientRect();
    const x = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
    const y = Math.min(1, Math.max(0, (e.clientY - r.top) / r.height));
    notice.style.setProperty("--ry", `${(x - 0.5) * 10}deg`);
    notice.style.setProperty("--rx", `${(0.5 - y) * 8}deg`);
    notice.style.setProperty("--gx", `${x * 100}%`);
    notice.style.setProperty("--gy", `${y * 100}%`);
  });
  area.addEventListener("pointerleave", () => {
    notice.style.setProperty("--ry", "0deg");
    notice.style.setProperty("--rx", "0deg");
  });
}

// Magnetic buttons drift toward the pointer.
if (fine && !reduce) {
  $$(".magnetic").forEach((b) => {
    b.addEventListener("pointermove", (e) => {
      const r = b.getBoundingClientRect();
      b.style.translate = `${(e.clientX - r.left - r.width / 2) * 0.25}px ${(e.clientY - r.top - r.height / 2) * 0.35}px`;
    });
    b.addEventListener("pointerleave", () => (b.style.translate = ""));
  });
}

// ── Hero demo: an illustration of the verdicts on a made-up notice ──
if (notice) {
  const BASE = { memo: "157", posts: "240" };
  const COPY = {
    en: {
      reading: "Reading the notice…",
      readDone: "Read the page (OCR, in memory, never stored)",
    },
    bn: {
      reading: "নোটিশটি পড়া হচ্ছে…",
      readDone: "পৃষ্ঠাটি পড়া হয়েছে (OCR, মেমোরিতেই, কখনো সংরক্ষিত নয়)",
    },
  };
  const SCENES = {
    genuine: {
      stamp: { en: "Verified", bn: "যাচাইকৃত" },
      tone: "green",
      lines: {
        en: [
          ["ok", "Memo …-157 found in the log"],
          ["ok", "Every word and number matches the official copy"],
          ["ok", "Signed checkpoint, cosigned by 2 witnesses"],
        ],
        bn: [
          ["ok", "লগে স্মারক …-১৫৭ পাওয়া গেছে"],
          ["ok", "প্রতিটি শব্দ ও সংখ্যা সরকারি কপির সাথে হুবহু মিলেছে"],
          ["ok", "স্বাক্ষরিত চেকপয়েন্ট, ২ জন সাক্ষীর সহস্বাক্ষরযুক্ত"],
        ],
      },
    },
    edited: {
      posts: "280",
      stamp: { en: "Altered", bn: "পরিবর্তিত" },
      tone: "red",
      lines: {
        en: [
          ["ok", "Official notice found: memo …-157"],
          ["warn", "One number differs: 240 → 280"],
          ["ok", "Both sides read with high confidence: not OCR noise"],
        ],
        bn: [
          ["ok", "সরকারি নোটিশ পাওয়া গেছে: স্মারক …-১৫৭"],
          ["warn", "একটি সংখ্যা আলাদা: ২৪০ → ২৮০"],
          ["ok", "দুই দিকই স্পষ্টভাবে পড়া গেছে: এটি OCR-এর ভুল নয়"],
        ],
      },
    },
    fake: {
      memo: "904",
      stamp: { en: "Not found", bn: "সরকারি রেকর্ডে নেই" },
      tone: "red",
      lines: {
        en: [
          ["ok", "Sample Directorate is a monitored office"],
          ["warn", "No notice with memo …-904 in the log"],
          ["ok", "As of the latest witnessed checkpoint"],
        ],
        bn: [
          ["ok", "নমুনা অধিদপ্তর একটি পর্যবেক্ষিত দপ্তর"],
          ["warn", "লগে স্মারক …-৯০৪ নম্বরের কোনো নোটিশ নেই"],
          ["ok", "সর্বশেষ সাক্ষী-স্বাক্ষরিত চেকপয়েন্ট পর্যন্ত"],
        ],
      },
    },
    amended: {
      stamp: { en: "Not current", bn: "এখন কার্যকর নয়" },
      tone: "amber",
      lines: {
        en: [
          ["ok", "Official notice found: memo …-157"],
          ["amb", "Amended later by memo …-212"],
          ["ok", "Link to the newer notice shown"],
        ],
        bn: [
          ["ok", "সরকারি নোটিশ পাওয়া গেছে: স্মারক …-১৫৭"],
          ["amb", "পরে স্মারক …-২১২ দ্বারা সংশোধিত"],
          ["ok", "নতুন নোটিশের লিংক দেখানো হয়েছে"],
        ],
      },
    },
  };
  const keys = Object.keys(SCENES);
  const tabs = $$(".tabs button");
  const pill = $(".tabs .pill");
  const stamp = $(".vstamp");
  const status = $(".status");
  const memos = $$(".n-memo", notice);
  const posts = $$(".n-posts", notice);
  let run = 0;
  let currentKey = "genuine";
  let auto = !reduce;

  const select = (i) => {
    tabs.forEach((t, j) => t.setAttribute("aria-selected", String(i === j)));
    pill.style.setProperty("--t", i);
    pill.style.setProperty("--tx", i % 2);
    pill.style.setProperty("--ty", Math.floor(i / 2));
  };
  const line = (cls, text, tag) => {
    const d = document.createElement("div");
    d.className = cls;
    d.textContent = text;
    if (tag !== undefined) d.dataset.tag = tag;
    status.append(d);
    return d;
  };
  const valFor = (raw, isBn) => (isBn ? toBn(raw) : raw);
  const setFieldText = (els, raw, flip, me, perElBn) => {
    els.forEach((el) => {
      const isBn = perElBn ? Boolean(el.closest(".bn")) : getLang() === "bn";
      const v = valFor(raw, isBn);
      if (el.classList.contains("n-posts")) el.dataset.was = valFor(BASE.posts, isBn);
      if (el.textContent === v) return;
      if (!flip) {
        el.textContent = v;
        return;
      }
      el.classList.remove("flip");
      void el.offsetWidth;
      el.classList.add("flip");
      setTimeout(() => {
        if (me === run) el.textContent = valFor(raw, perElBn ? Boolean(el.closest(".bn")) : getLang() === "bn");
      }, 250);
    });
  };

  syncDemoLang = () => {
    const lang = getLang();
    const s = SCENES[currentKey];
    setFieldText(memos, s.memo ?? BASE.memo, false, run, false);
    setFieldText(posts, s.posts ?? BASE.posts, false, run, true);
    if (stamp.classList.contains("on")) stamp.textContent = s.stamp[lang];
    $$("[data-tag]", status).forEach((d) => {
      const tag = d.dataset.tag;
      if (tag === "reading" || tag === "readDone") d.textContent = COPY[lang][tag];
      else d.textContent = s.lines[lang][Number(tag)][1];
    });
  };

  async function play(key) {
    const me = ++run;
    currentKey = key;
    const s = SCENES[key];
    select(keys.indexOf(key));
    stamp.classList.remove("on");
    notice.classList.remove("scanning", "shake");
    posts.forEach((p) => p.classList.remove("bad"));
    setFieldText(memos, s.memo ?? BASE.memo, true, me, false);
    setFieldText(posts, s.posts ?? BASE.posts, true, me, true);
    status.replaceChildren();
    const reading = line("run caret", COPY[getLang()].reading, "reading");
    await wait(350);
    if (me !== run) return;
    void notice.offsetWidth;
    notice.classList.add("scanning");
    await wait(1150);
    if (me !== run) return;
    reading.className = "ok";
    reading.dataset.tag = "readDone";
    reading.textContent = COPY[getLang()].readDone;
    const lines = s.lines[getLang()];
    for (let idx = 0; idx < lines.length; idx++) {
      await wait(380);
      if (me !== run) return;
      const [cls, text] = SCENES[key].lines[getLang()][idx];
      line(cls, text, String(idx));
    }
    await wait(250);
    if (me !== run) return;
    stamp.textContent = s.stamp[getLang()];
    stamp.style.setProperty("--c", `var(--${s.tone})`);
    stamp.classList.add("on");
    if (s.tone === "red") setTimeout(() => { if (me === run) notice.classList.add("shake"); }, 280);
    if (key === "edited") posts.forEach((p) => p.classList.add("bad"));
  }

  tabs.forEach((t, i) =>
    t.addEventListener("click", () => {
      auto = false;
      play(keys[i]);
    }),
  );
  posts.forEach((p) =>
    p.addEventListener("click", () => {
      auto = false;
      play(currentKey === "edited" ? "genuine" : "edited");
    }),
  );
  // Plays itself through the four cases until someone picks one.
  (async () => {
    await wait(900);
    if (!auto) return;
    let i = 0;
    play(keys[0]);
    while (auto) {
      await wait(5200);
      if (!auto || document.hidden) continue;
      i = (i + 1) % keys.length;
      play(keys[i]);
    }
  })();
}

// ── Offline demo: a QR receipt checked in airplane mode ──
const qr = $(".qr");
if (qr) {
  // A QR-like pattern: three finder squares, the rest from a fixed seed. Decoration only.
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const finder = (x, y) => {
    for (const [fx, fy] of [[0, 0], [14, 0], [0, 14]]) {
      const dx = x - fx;
      const dy = y - fy;
      if (dx >= 0 && dx < 7 && dy >= 0 && dy < 7) {
        const edge = dx === 0 || dy === 0 || dx === 6 || dy === 6;
        const core = dx >= 2 && dx <= 4 && dy >= 2 && dy <= 4;
        return edge || core ? 1 : 0;
      }
      if (dx >= -1 && dx <= 7 && dy >= -1 && dy <= 7) return 0;
    }
    return null;
  };
  for (let y = 0; y < 21; y++)
    for (let x = 0; x < 21; x++) {
      const f = finder(x, y);
      const i = document.createElement("i");
      if (!(f ?? (rnd() > 0.52 ? 1 : 0))) i.className = "o";
      i.style.setProperty("--k", y * 21 + x);
      qr.append(i);
    }
  const phone = $(".phone");
  const checks = $$(".checks li");
  const result = $(".phone .result");
  const air = $("#airplane");
  air.addEventListener("change", () => phone.classList.toggle("airplane", air.checked));
  let busy = false;
  const scan = async () => {
    if (busy) return;
    busy = true;
    checks.forEach((c) => c.classList.remove("done"));
    result.classList.remove("on");
    qr.classList.remove("scanning");
    void qr.offsetWidth;
    qr.classList.add("scanning");
    await wait(900);
    for (const c of checks) {
      c.classList.add("done");
      await wait(380);
    }
    result.classList.add("on");
    busy = false;
  };
  $("#scan").addEventListener("click", scan);
  $(".qr-wrap").addEventListener("reveal", async () => {
    qr.classList.add("in");
    air.checked = true;
    phone.classList.add("airplane");
    await wait(1400);
    scan();
  });
}

// ── Flip cards also flip on tap ──
$$(".flipcard").forEach((c) => c.addEventListener("click", () => c.classList.toggle("flipped")));

// ── Scrollytelling: the sticky panel follows the chapter in view ──
const chapters = $$(".chapter");
if (chapters.length) {
  const panels = $$(".stage .panel");
  const dots = $$(".stage .dots i");
  const show = (i) => {
    chapters.forEach((c, j) => c.classList.toggle("active", i === j));
    panels.forEach((p, j) => p.classList.toggle("on", i === j));
    dots.forEach((d, j) => d.classList.toggle("on", i === j));
  };
  show(0);
  const io = new IntersectionObserver(
    (es) => es.forEach((e) => e.isIntersecting && show(chapters.indexOf(e.target))),
    { rootMargin: "-45% 0px -45% 0px" },
  );
  chapters.forEach((c) => io.observe(c));
}

// ── Lightbox for screenshots ──
const shots = $$(".shot");
if (shots.length) {
  const box = document.createElement("div");
  box.className = "lightbox";
  box.setAttribute("role", "dialog");
  box.setAttribute("aria-modal", "true");
  box.innerHTML = '<button type="button">×</button><img alt="">';
  document.body.append(box);
  const img = $("img", box);
  const close = $("button", box);
  const bg = $$("body > header, body > main, body > footer");
  let back = null;
  syncLightboxLang = () => {
    const bn = getLang() === "bn";
    box.setAttribute("aria-label", bn ? "স্ক্রিনশট" : "Screenshot");
    close.setAttribute("aria-label", bn ? "বন্ধ করুন" : "Close");
  };
  syncLightboxLang();
  const hide = () => {
    box.classList.remove("on");
    bg.forEach((el) => el.removeAttribute("inert"));
    document.body.style.overflow = "";
    back?.focus();
  };
  shots.forEach((s) =>
    s.addEventListener("click", (e) => {
      e.preventDefault();
      back = s;
      img.src = s.getAttribute("href");
      img.alt = $("img", s).alt;
      bg.forEach((el) => el.setAttribute("inert", ""));
      document.body.style.overflow = "hidden";
      box.classList.add("on");
      close.focus();
    }),
  );
  box.addEventListener("click", (e) => e.target !== img && hide());
  addEventListener("keydown", (e) => e.key === "Escape" && box.classList.contains("on") && hide());
}

applyLang(getLang());
