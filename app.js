// Motion and the two demos. The pages read fine without this file; it only adds life on top.
document.documentElement.classList.add("js");
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
const fine = matchMedia("(pointer: fine)").matches;
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));

// ── Navigation: shrink on scroll, progress bar, mobile menu ──
const nav = $(".nav");
const bar = $(".progress");
const onScroll = () => {
  const h = document.documentElement;
  nav?.classList.toggle("scrolled", h.scrollTop > 10);
  bar?.style.setProperty("--p", h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight));
};
addEventListener("scroll", onScroll, { passive: true });
onScroll();
$(".menu")?.addEventListener("click", (e) => {
  e.currentTarget.setAttribute("aria-expanded", nav.classList.toggle("open"));
});
$$(".nav ul a").forEach((a) => a.addEventListener("click", () => nav.classList.remove("open")));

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
      } else if (n.nodeType === 1 && n.matches(".rotator, em")) {
        const ph = document.createComment("");
        n.replaceWith(ph);
        ph.replaceWith(word(n));
      } else if (n.nodeType === 1 && n.tagName !== "BR") walk(n);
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
  if (reduce || !to) return;
  el.textContent = "0";
  el.addEventListener("reveal", () => {
    const t0 = performance.now();
    const tick = (now) => {
      const k = Math.min(1, (now - t0) / 1600);
      el.textContent = Math.round(to * (1 - (1 - k) ** 4)).toLocaleString("en");
      if (k < 1) requestAnimationFrame(tick);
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
  const BASE = { memo: "১৫৭", posts: "240" };
  const SCENES = {
    genuine: {
      stamp: ["Verified", "green"],
      lines: [
        ["ok", "Memo …-১৫৭ found in the log"],
        ["ok", "Every word and number matches the official copy"],
        ["ok", "Signed checkpoint, cosigned by 2 witnesses"],
      ],
    },
    edited: {
      posts: "280",
      stamp: ["Altered", "red"],
      lines: [
        ["ok", "Official notice found: memo …-১৫৭"],
        ["warn", "One number differs: 240 → 280"],
        ["ok", "Both sides read with high confidence: not OCR noise"],
      ],
    },
    fake: {
      memo: "৯০৪",
      stamp: ["Not found", "red"],
      lines: [
        ["ok", "Sample Directorate is a monitored office"],
        ["warn", "No notice with memo …-৯০৪ in the log"],
        ["ok", "As of the latest witnessed checkpoint"],
      ],
    },
    amended: {
      stamp: ["Not current", "amber"],
      lines: [
        ["ok", "Official notice found: memo …-১৫৭"],
        ["amb", "Amended later by memo …-২১২"],
        ["ok", "Link to the newer notice shown"],
      ],
    },
  };
  const keys = Object.keys(SCENES);
  const tabs = $$(".tabs button");
  const pill = $(".tabs .pill");
  const stamp = $(".vstamp");
  const status = $(".status");
  const field = { memo: $("#n-memo"), posts: $("#n-posts") };
  let run = 0;
  let auto = !reduce;

  const select = (i) => {
    tabs.forEach((t, j) => t.setAttribute("aria-selected", String(i === j)));
    pill.style.setProperty("--t", i);
    pill.style.setProperty("--tx", i % 2);
    pill.style.setProperty("--ty", Math.floor(i / 2));
  };
  const line = (cls, text) => {
    const d = document.createElement("div");
    d.className = cls;
    d.textContent = text;
    status.append(d);
    return d;
  };

  async function play(key) {
    const me = ++run;
    const s = SCENES[key];
    select(keys.indexOf(key));
    stamp.classList.remove("on");
    notice.classList.remove("scanning", "shake");
    field.posts.classList.remove("bad");
    for (const k of Object.keys(field)) {
      const v = s[k] ?? BASE[k];
      if (field[k].textContent === v) continue;
      field[k].classList.remove("flip");
      void field[k].offsetWidth;
      field[k].classList.add("flip");
      setTimeout(() => (field[k].textContent = v), 250);
    }
    status.replaceChildren();
    const reading = line("run caret", "Reading the notice…");
    await wait(350);
    if (me !== run) return;
    void notice.offsetWidth;
    notice.classList.add("scanning");
    await wait(1150);
    reading.className = "ok";
    reading.textContent = "Read the page (OCR, in memory, never stored)";
    for (const [cls, text] of s.lines) {
      await wait(380);
      if (me !== run) return;
      line(cls, text);
    }
    await wait(250);
    if (me !== run) return;
    stamp.textContent = s.stamp[0];
    stamp.style.setProperty("--c", `var(--${s.stamp[1]})`);
    stamp.classList.add("on");
    if (s.stamp[1] === "red") setTimeout(() => notice.classList.add("shake"), 280);
    if (key === "edited") field.posts.classList.add("bad");
  }

  tabs.forEach((t, i) =>
    t.addEventListener("click", () => {
      auto = false;
      play(keys[i]);
    }),
  );
  field.posts.addEventListener("click", () => {
    auto = false;
    play(field.posts.textContent === BASE.posts ? "edited" : "genuine");
  });
  // Plays itself through the four cases until someone picks one.
  (async () => {
    await wait(900);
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
  box.setAttribute("aria-label", "Screenshot");
  box.innerHTML = '<button type="button" aria-label="Close">×</button><img alt="">';
  document.body.append(box);
  const img = $("img", box);
  const close = $("button", box);
  let back = null;
  const hide = () => {
    box.classList.remove("on");
    back?.focus();
  };
  shots.forEach((s) =>
    s.addEventListener("click", (e) => {
      e.preventDefault();
      back = s;
      img.src = s.getAttribute("href");
      img.alt = $("img", s).alt;
      box.classList.add("on");
      close.focus();
    }),
  );
  box.addEventListener("click", (e) => e.target !== img && hide());
  addEventListener("keydown", (e) => e.key === "Escape" && box.classList.contains("on") && hide());
}
