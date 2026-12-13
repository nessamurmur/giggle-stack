// Mechanical checks for a try-it-out widget: an HTML fragment (Visualize or show_widget)
// or a whole page. Usage: node check.mjs [--json] <file.html>...
// Each check reports pass, fail or n/a with the evidence it saw. Judgment calls stay out.
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { basename } from "node:path";

const require = createRequire(import.meta.url);
export const { chromium } = (() => {
  for (const p of ["playwright", "/usr/lib/node_modules/@playwright/cli/node_modules/playwright"]) {
    try { return require(p); } catch {}
  }
  throw Error("playwright not found");
})();

const WIDTH = 352, HEIGHT = 640, PAD = 16; // 320 px of content, a phone screen tall
const CDN = /^https:\/\/(cdnjs\.cloudflare\.com|esm\.sh|cdn\.jsdelivr\.net|unpkg\.com|fonts\.(googleapis|gstatic)\.com)\//;
const RESET = /\b(reset|start over|restart)\b/i;
const CONTROLS = "button,input:not([type=hidden]),select,textarea,[role=button],[role=slider],[role=checkbox],[role=switch],[role=tab],[role=radio],[contenteditable=true]";
const QUIET = "*:focus,*:focus-visible{outline:none!important;box-shadow:none!important}*{caret-color:transparent!important}";

const HOST = `:root{--text-primary:#1f1f1f;--text-secondary:#666;--text-muted:#666;--text-danger:#a32d2d;--text-success:#3b6d11;
--text-warning:#854f0b;--text-accent:#185fa5;--surface-0:#f4f4f2;--surface-1:#fff;--surface-2:#fff;--bg-neutral:#f1efe8;
--bg-danger:#fcebeb;--bg-success:#eaf3de;--bg-warning:#faeeda;--bg-accent:#e6f1fb;--border:rgba(0,0,0,.1);--border-strong:rgba(0,0,0,.2);
--border-stronger:rgba(0,0,0,.4);--fill-ghost-selected:rgba(0,0,0,.1);--fill-ghost-hover:rgba(0,0,0,.05);--radius:8px;
--font-mono:monospace;--font-sans:sans-serif;--font-size-base:16px}
*,*::before,*::after{box-sizing:border-box}body{margin:0;padding:${PAD}px;font:16px/1.6 sans-serif;color:var(--text-primary)}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}`;

// WIDGET_HOST_CSS: the harness's own stylesheet (e.g. Visualize's visualize.css), so layout matches the real host.
const HOST_CSS = process.env.WIDGET_HOST_CSS ? readFileSync(process.env.WIDGET_HOST_CSS, "utf8") : "";

function page(html) {
  if (/<html|<body|<!doctype/i.test(html)) return html;
  return `<!doctype html><html><head><meta charset="utf-8"><style>${HOST}</style><style>${HOST_CSS}</style>
<script>window.sendPrompt=()=>{};window.openLink=()=>{}</script></head><body>${html}</body></html>`;
}

const sha = b => createHash("sha256").update(b).digest("hex").slice(0, 12);

export async function open(browser, html, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: WIDTH, height: HEIGHT }, reducedMotion: opts.motion ?? "no-preference" });
  const p = await ctx.newPage();
  const net = [], errors = [];
  p.on("pageerror", e => errors.push(String(e).slice(0, 160)));
  p.on("console", m => m.type() === "error" && errors.push("console: " + m.text().slice(0, 160)));
  await p.route("**/*", r => {
    const u = r.request().url();
    if (u.startsWith("data:") || u.startsWith("blob:") || u === "about:blank") return r.continue();
    net.push(u);
    return CDN.test(u) ? r.continue() : r.abort();
  });
  await p.setContent(page(html), { waitUntil: "load", timeout: 15000 }).catch(e => errors.push("load: " + e.message.slice(0, 120)));
  await p.addStyleTag({ content: QUIET }).catch(() => {});
  await p.mouse.move(0, 0);
  await p.waitForTimeout(opts.settle ?? 400);
  return { ctx, p, net, errors };
}

export const state = p => p.evaluate(() => {
  const vis = document.body.innerText.replace(/\s+/g, " ").trim();
  const vals = [...document.querySelectorAll("input,select,textarea")].map(n => n.type === "checkbox" || n.type === "radio" ? n.checked : n.value);
  return JSON.stringify([vis, vals]);
});
const shot = async p => sha(await p.screenshot({ fullPage: true }));

// The visible controls, each with how to reach it again and its accessible name.
export const controls = p => p.evaluate(sel => {
  const name = n => (n.getAttribute("aria-label") || (n.getAttribute("aria-labelledby") || "").split(" ").map(i => document.getElementById(i)?.textContent || "").join(" ")
    || (n.labels && [...n.labels].map(l => l.textContent).join(" ")) || n.closest("label")?.textContent || n.title || (n.tagName !== "INPUT" ? n.textContent : "") || n.placeholder || "").replace(/\s+/g, " ").trim();
  return [...document.querySelectorAll(sel)].filter(n => {
    const r = n.getBoundingClientRect(), s = getComputedStyle(n);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && !n.closest("[hidden],[aria-hidden=true]");
  }).map((n, i) => {
    n.setAttribute("data-wcheck", String(i));
    const role = n.getAttribute("role");
    const kind = n.tagName === "SELECT" ? "select" : n.tagName === "TEXTAREA" || n.isContentEditable ? "text"
      : n.tagName === "INPUT" ? (["range"].includes(n.type) ? "range" : ["checkbox", "radio"].includes(n.type) ? "toggle"
        : ["button", "submit", "reset"].includes(n.type) ? "button" : "text")
      : role === "slider" ? "range" : "button";
    const on = n.getAttribute("aria-pressed") === "true" || n.getAttribute("aria-selected") === "true" || (n.type === "radio" && n.checked);
    return { i, kind, name: name(n).slice(0, 60), focusable: n.tabIndex >= 0, disabled: !!n.disabled, on };
  });
}, CONTROLS);

export async function activate(p, c) {
  const loc = p.locator(`[data-wcheck="${c.i}"]`);
  await loc.scrollIntoViewIfNeeded().catch(() => {});
  await loc.focus();
  const keys = { button: ["Enter"], toggle: ["Space"], select: ["ArrowDown"], range: Array(5).fill("ArrowRight"), text: ["5", "Enter"] }[c.kind];
  for (const k of keys) await p.keyboard.press(k);
  await p.waitForTimeout(450);
  return loc;
}

// Nodes changed by an action, as rectangles in the viewport after the action.
const watch = p => p.evaluate(() => {
  window.__changed = new Set();
  new MutationObserver(ms => ms.forEach(m => window.__changed.add(m.target.nodeType === 1 ? m.target : m.target.parentElement)))
    .observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["class", "style", "hidden", "aria-pressed", "aria-checked", "d", "x", "y", "cx", "cy", "width", "height", "transform", "fill"] });
});
const changedRects = p => p.evaluate(() => [...window.__changed].filter(n => n && n !== document.body && !n.hasAttribute("data-wcheck"))
  .map(n => { const r = n.getBoundingClientRect(); return [r.top, r.bottom, r.width * r.height, !!n.closest("[aria-live],[role=status],[role=alert],[role=log],output")]; })
  .filter(r => r[2] > 0));

const ARTIFACT = /\d\.\d*(0000\d|9999\d)\d*|\bNaN\b|\bundefined\b|\[object Object\]|\bInfinity\b/;

export async function check(html) {
  const browser = await chromium.launch(existsSync("/usr/bin/chromium") ? { executablePath: "/usr/bin/chromium" } : {});
  const out = {};
  const put = (k, status, detail = "") => (out[k] = { status, detail });
  try {
    const first = await open(browser, html);
    const p = first.p;
    const initial = await state(p);
    const text = JSON.parse(initial)[0];
    const list = await controls(p);
    const dims = await p.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);

    put("renders", first.errors.length === 0 && text.length > 0 ? "pass" : "fail",
      first.errors.length ? first.errors.join(" | ") : text.length ? `${text.length} chars` : "no visible text");
    put("fits-phone", dims[0] <= dims[1] + 1 ? "pass" : "fail", `scrollWidth ${dims[0]} vs ${dims[1]} at ${WIDTH - 2 * PAD}px content`);
    put("named-controls", !list.length ? "n/a" : list.every(c => c.name) ? "pass" : "fail",
      list.filter(c => !c.name).map(c => c.kind + "#" + c.i).join(", ") || `${list.length} named`);
    put("keyboard-reachable", !list.length ? "n/a" : list.every(c => c.focusable) ? "pass" : "fail",
      list.filter(c => !c.focusable).map(c => c.name || c.kind).join(", ") || `${list.length} focusable`);
    put("clean-numbers", ARTIFACT.test(text) ? "fail" : "pass", (text.match(ARTIFACT) || [""])[0]);
    await first.ctx.close();

    // Interactive: every control, from a fresh load, changes what the reader sees.
    const per = [];
    for (const c of list.filter(c => !c.on && !c.disabled).slice(0, 12)) {
      const run = await open(browser, html);
      await controls(run.p);
      const before = [await state(run.p), await shot(run.p)];
      await watch(run.p);
      const loc = await activate(run.p, c).catch(e => (run.errors.push("activate: " + e.message.slice(0, 80)), null));
      const after = [await state(run.p), await shot(run.p)];
      const rects = await changedRects(run.p);
      const box = loc && await loc.boundingBox().catch(() => null);
      let textChanged = before[0] !== after[0], pixelChanged = before[1] !== after[1];
      // A Retry or Restore can be a no-op until something else has run. Use another control first, then try again.
      if (!textChanged && !pixelChanged) {
        for (const o of list.filter(o => o !== c && !o.disabled && !o.on).slice(0, 3)) {
          await activate(run.p, o).catch(() => {});
          const mid = [await state(run.p), await shot(run.p)];
          await activate(run.p, c).catch(() => {});
          const end = [await state(run.p), await shot(run.p)];
          if (mid[0] !== end[0] || mid[1] !== end[1]) { textChanged = mid[0] !== end[0]; pixelChanged = true; break; }
        }
      }
      // Result in view: something other than the control changed inside the screen the control is on.
      const inView = rects.some(([t, b]) => b > 0 && t < HEIGHT);
      const live = rects.some(r => r[3]);
      const afterText = JSON.parse(after[0])[0];
      per.push({ c, textChanged, pixelChanged, inView, live, net: run.net.filter(u => !CDN.test(u)), errors: run.errors, artifact: (afterText.match(ARTIFACT) || [])[0], box });
      await run.ctx.close();
    }
    const not = (f, show) => per.filter(x => !f(x)).map(show ?? (x => x.c.name || x.c.kind));
    put("interactive", !list.length ? "fail" : "pass", list.length ? `${list.length} controls` : "no controls (an animation with no controls also fails)");
    put("controls-respond", !per.length ? "n/a" : not(x => x.textChanged || x.pixelChanged).length ? "fail" : "pass",
      not(x => x.textChanged || x.pixelChanged).join(", ") || per.map(x => `${x.c.name || x.c.kind}:${x.textChanged ? "text" : "pixels"}`).join(", "));
    put("result-in-view", !per.length ? "n/a" : not(x => !(x.textChanged || x.pixelChanged) || x.inView).length ? "fail" : "pass",
      not(x => !(x.textChanged || x.pixelChanged) || x.inView).join(", ") || "each change lands on the control's screen");
    put("announced", !per.some(x => x.textChanged) ? "n/a" : not(x => !x.textChanged || x.live).length ? "fail" : "pass",
      not(x => !x.textChanged || x.live).join(", ") || "text changes sit in a live region");
    const bad = per.flatMap(x => x.net);
    put("stays-local", bad.length ? "fail" : "pass", bad.slice(0, 3).join(" ") || "no requests outside the CDN allowlist");
    put("no-errors-on-use", per.some(x => x.errors.length) ? "fail" : per.length ? "pass" : "n/a", per.flatMap(x => x.errors).slice(0, 2).join(" | "));
    put("clean-numbers-on-use", per.some(x => x.artifact) ? "fail" : per.length ? "pass" : "n/a", per.map(x => x.artifact).filter(Boolean).join(", "));

    // Reset returns to the starting state after the other controls were used.
    const reset = list.find(c => RESET.test(c.name));
    if (reset) {
      const run = await open(browser, html);
      await controls(run.p);
      for (const c of list.filter(c => c !== reset).slice(0, 6)) await activate(run.p, c).catch(() => {});
      await activate(run.p, reset);
      const back = await state(run.p);
      put("reset-restores", back === initial ? "pass" : "fail", back === initial ? reset.name : "state differs after " + reset.name);
      await run.ctx.close();
    } else put("reset-restores", "n/a", "no reset control");

    // Reduced motion: nothing moves on its own.
    const still = await open(browser, html, { motion: "reduce", settle: 300 });
    const a = await shot(still.p);
    await still.p.waitForTimeout(1500);
    const b = await shot(still.p);
    put("still-when-reduced", a === b ? "pass" : "fail", a === b ? "no change in 1.5 s" : "the page changed with no input");
    await still.ctx.close();
  } finally {
    await browser.close();
  }
  return out;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const json = process.argv.includes("--json");
  for (const f of process.argv.slice(2).filter(a => a !== "--json")) {
    const r = await check(readFileSync(f, "utf8"));
    if (json) console.log(JSON.stringify({ file: f, checks: r }));
    else {
      console.log("== " + basename(f));
      for (const [k, v] of Object.entries(r)) console.log(`${v.status.padEnd(4)} ${k.padEnd(20)} ${v.detail}`);
    }
  }
}
