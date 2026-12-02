// Records the shot list in a scene script with Playwright.
// Usage: node record.mjs <script.json> <workdir>
// Needs <workdir>/vo/durations.json from tts.py, so each scene can hold until its narration is done.
// Writes <workdir>/raw.webm and <workdir>/marks.json (raw seconds from page creation).
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const T = JSON.parse(fs.readFileSync(new URL('./timing.json', import.meta.url)));
const scriptPath = path.resolve(process.argv[2]);
const work = path.resolve(process.argv[3]);
const S = JSON.parse(fs.readFileSync(scriptPath, 'utf8'));
const durations = JSON.parse(fs.readFileSync(path.join(work, 'vo', 'durations.json'), 'utf8'));
const home = process.env.MVV_HOME || path.join(os.homedir(), '.cache', 'make-verification-video');
const { chromium } = await import(path.join(home, 'node_modules', 'playwright', 'index.mjs'));
const [W, H] = S.viewport ?? [1280, 720];

// Static server for a local build: directory indexes, real content types, 404.html if present.
const MIME = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.gif': 'image/gif', '.webp': 'image/webp', '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.woff': 'font/woff',
  '.xml': 'application/xml', '.txt': 'text/plain; charset=utf-8', '.wasm': 'application/wasm', '.pf_meta': 'application/octet-stream' };
let server, base = S.base_url;
if (S.serve) {
  const root = path.resolve(path.dirname(scriptPath), S.serve);
  server = http.createServer((req, res) => {
    let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    let f = path.join(root, p);
    if (!f.startsWith(root)) { res.writeHead(403); return res.end(); }
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) {
      if (!p.endsWith('/')) { res.writeHead(301, { location: p + '/' }); return res.end(); }
      f = path.join(f, 'index.html');
    }
    if (!fs.existsSync(f)) {
      const nf = path.join(root, '404.html');
      res.writeHead(404, { 'content-type': MIME['.html'] });
      return res.end(fs.existsSync(nf) ? fs.readFileSync(nf) : 'Not found');
    }
    res.writeHead(200, { 'content-type': MIME[path.extname(f).toLowerCase()] ?? 'application/octet-stream' });
    fs.createReadStream(f).pipe(res);
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  base = `http://127.0.0.1:${server.address().port}`;
}
if (!base) throw new Error('script needs "serve" (a local directory) or "base_url"');
const url = p => new URL(p, base.endsWith('/') ? base : base + '/').toString();

const browser = await chromium.launch({ args: ['--hide-scrollbars'] });
const context = await browser.newContext({
  viewport: { width: W, height: H }, deviceScaleFactor: 1,
  recordVideo: { dir: work, size: { width: W, height: H } },   // record at viewport size: Playwright never upscales
});
// Keep recordings out of the site's analytics.
const blocked = S.block ?? ['googletagmanager.com', 'google-analytics.com', 'plausible.io', 'segment.io', 'hotjar.com'];
await context.route(u => blocked.some(h => u.hostname.endsWith(h)), r => r.abort());

// Playwright video draws no mouse. Inject an arrow cursor (hotspot at the tip) and a click ripple.
// Both survive navigation: the last position and a recent click are kept in sessionStorage.
await context.addInitScript(() => {
  const K = '__mvv';
  const st = () => { try { return JSON.parse(sessionStorage.getItem(K)) || {}; } catch { return {}; } };
  const save = o => { try { sessionStorage.setItem(K, JSON.stringify({ ...st(), ...o })); } catch {} };
  const css = `#__mvv_cur{position:fixed;left:0;top:0;width:26px;height:26px;z-index:2147483647;pointer-events:none;transition:transform .12s ease-out;transform-origin:0 0}
    .__mvv_rip{position:fixed;width:20px;height:20px;margin:-10px 0 0 -10px;border-radius:50%;border:3px solid #ff3d7f;background:#ff3d7f55;z-index:2147483646;pointer-events:none;animation:__mvv_r .7s ease-out forwards}
    @keyframes __mvv_r{0%{transform:scale(.4);opacity:1}70%{opacity:.85}100%{transform:scale(3.4);opacity:0}}`;
  const ripple = (x, y, ageMs = 0) => {
    const r = document.createElement('div'); r.className = '__mvv_rip';
    r.style.left = x + 'px'; r.style.top = y + 'px'; r.style.animationDelay = (-ageMs) + 'ms';
    document.documentElement.appendChild(r); setTimeout(() => r.remove(), 750 - ageMs);
  };
  const mount = () => {
    if (document.getElementById('__mvv_cur')) return;
    const s = document.createElement('style'); s.textContent = css; document.documentElement.appendChild(s);
    const c = document.createElement('div'); c.id = '__mvv_cur';
    c.innerHTML = '<svg width="26" height="26" viewBox="0 0 26 26"><path d="M1 1 L1 20 L6 15.5 L9.5 23.5 L13 22 L9.6 14.2 L16 14.2 Z" fill="#fff" stroke="#111" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    const s0 = st(); if (s0.x == null) c.style.display = 'none';
    c.style.left = (s0.x ?? 0) + 'px'; c.style.top = (s0.y ?? 0) + 'px';
    document.documentElement.appendChild(c);
    if (s0.click && Date.now() - s0.click.t < 1500) ripple(s0.click.x, s0.click.y, Math.min(250, Date.now() - s0.click.t)); // finish the ripple on the new page
    addEventListener('mousemove', e => { c.style.display = ''; c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; save({ x: e.clientX, y: e.clientY }); }, true);
    addEventListener('mousedown', e => { c.style.transform = 'scale(.85)'; ripple(e.clientX, e.clientY); save({ click: { x: e.clientX, y: e.clientY, t: Date.now() } }); }, true);
    addEventListener('mouseup', () => { c.style.transform = ''; }, true);
  };
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', mount); else mount();
});

const t0 = Date.now();
const page = await context.newPage();
const now = () => (Date.now() - t0) / 1000;
// Holds are paced on the page's animation frames, never page.waitForTimeout.
// If a navigation lands mid-hold, wait for the new page and hold for the time that is left.
async function frames(ms) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    try {
      await page.evaluate(ms => new Promise(r => { const s = performance.now();
        const f = () => (performance.now() - s >= ms ? r() : requestAnimationFrame(f)); requestAnimationFrame(f); }), end - Date.now());
    } catch (e) { if (!/context was destroyed|navigation/i.test(e.message)) throw e; await page.waitForLoadState('domcontentloaded'); }
  }
}
const nextFrame = () => page.evaluate(() => new Promise(r => requestAnimationFrame(() => r())))
  .catch(e => { if (!/context was destroyed|navigation/i.test(e.message)) throw e; return page.waitForLoadState('domcontentloaded'); });

function loc(t) {
  if (typeof t === 'string') return page.getByText(t, { exact: false }).first();
  let l;
  if (t.role) l = page.getByRole(t.role, { name: t.name, exact: t.exact ?? false });
  else if (t.testid) l = page.getByTestId(t.testid);
  else if (t.label) l = page.getByLabel(t.label);
  else if (t.placeholder) l = page.getByPlaceholder(t.placeholder);
  else if (t.css) l = page.locator(t.css);
  else if (t.text) l = page.getByText(t.text, { exact: t.exact ?? false });
  else throw new Error('unknown target ' + JSON.stringify(t));
  return t.nth != null ? l.nth(t.nth) : l.first();
}

let cur = { x: W * 0.72, y: H * 0.78 };
const ease = p => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
async function moveTo(x, y) {
  const d = Math.hypot(x - cur.x, y - cur.y);
  const dur = Math.min(T.move_max, Math.max(T.move_min, 0.3 + d / 1500)) * 1000;
  const s = Date.now();
  for (;;) {
    const p = Math.min(1, (Date.now() - s) / dur), e = ease(p);
    await page.mouse.move(cur.x + (x - cur.x) * e, cur.y + (y - cur.y) * e);
    if (p >= 1) break;
    await nextFrame();
  }
  cur = { x, y };
}
// Smooth scroll on animation frames so the viewer can follow it.
async function smoothScroll(dy) {
  await page.evaluate(({ dy, ms }) => new Promise(r => {
    const y0 = scrollY, s = performance.now(), e = p => (p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2);
    const f = () => { const p = Math.min(1, (performance.now() - s) / ms); scrollTo(0, y0 + dy * e(p)); p < 1 ? requestAnimationFrame(f) : r(); };
    requestAnimationFrame(f);
  }), { dy, ms: Math.min(1600, 500 + Math.abs(dy) * 1.2) });
}
async function intoView(l) {
  await l.waitFor({ state: 'visible', timeout: 15000 });
  const b = await l.boundingBox();
  const top = H * 0.2, bottom = H * 0.7;               // keep targets clear of the caption area
  if (b.y < top || b.y + b.height > bottom) await smoothScroll(b.y - H * 0.35);
  return l.boundingBox();
}

const marks = { viewport: [W, H], base, scenes: [] };
let ms; // current scene marks
async function run(a) {
  if (a.goto) { await page.goto(url(a.goto), { waitUntil: 'domcontentloaded' }); }
  else if (a.click || a.hover) {
    const b = await intoView(loc(a.click ?? a.hover));
    const x = b.x + b.width / 2, y = b.y + Math.min(b.height / 2, 18);
    await moveTo(x, y);
    if (a.click) {
      await frames(T.pre_click * 1000);                // let the eye land before the click
      ms.clicks.push({ t: now(), x, y });
      const want = a.url ? new URL(url(a.url)) : null, before = page.url();
      const nav = want ? page.waitForURL(u => u.href !== before && u.pathname === want.pathname, { waitUntil: 'domcontentloaded', timeout: 20000 }) : null;
      await page.mouse.down(); await frames((nav ? T.click_down_nav : T.click_down) * 1000); await page.mouse.up(); // a link click holds longer, so the ripple shows before the page changes
      if (nav) await nav;
    }
  }
  else if (a.type) { await loc(a.into).pressSequentially(a.type, { delay: a.delay ?? 90 }); }
  else if (a.press) { await page.keyboard.press(a.press); }
  else if (a.scroll) {
    if (typeof a.scroll === 'number') await smoothScroll(a.scroll);
    else { const l = loc(a.scroll); await l.waitFor({ timeout: 15000 }); const b = await l.boundingBox(); await smoothScroll(b.y - H * (a.at ?? 0.25)); }
  }
  else if (a.wait_for) {
    const w = { start: now(), wait_text: a.wait_text ?? null };
    await loc(a.wait_for).waitFor({ state: 'visible', timeout: a.timeout ?? 20000 });
    w.end = now(); ms.waits.push(w);
  }
  else if (a.pause) { await frames(a.pause * 1000); }
  else throw new Error('unknown action ' + JSON.stringify(a));
}

const outElapsed = () => {
  let t = now() - ms.start;
  for (const w of ms.waits) { const d = w.end - w.start; if (d > T.speedup_min_wait) t -= d * (1 - 1 / (S.speedup ?? T.speedup)); }
  return t;
};

try {
  await page.goto(url(S.scenes[0].open ?? '/'), { waitUntil: 'domcontentloaded' });
  await page.mouse.move(cur.x, cur.y);
  for (const [i, sc] of S.scenes.entries()) {
    const last = i === S.scenes.length - 1;
    // Off camera: navigate and settle, so a scene never opens on a half-loaded page.
    if (sc.open && i > 0) await page.goto(url(sc.open), { waitUntil: 'domcontentloaded' });
    if (sc.ready) await loc(sc.ready).waitFor({ state: 'visible', timeout: 20000 });
    await page.mouse.move(cur.x, cur.y);
    await frames(250);
    ms = { id: sc.id, start: now(), clicks: [], waits: [] };
    await frames(T.look * 1000);                       // a beat to read the page before anything moves
    ms.act_start = now();
    for (const a of sc.actions ?? []) await run(a);
    ms.act_end = now();
    if (ms.clicks.length) await moveTo(Math.min(W - 40, cur.x + 90), Math.max(12, cur.y - 14)); // rest the cursor off the label it clicked
    const narr = (i === 0 ? T.lead_first : T.lead) + durations[sc.id].reduce((s, d) => s + d, 0) + T.gap * (durations[sc.id].length - 1);
    const fadeOut = last ? 0 : T.fade;
    let hold = Math.max(T.hold, narr + T.hold - outElapsed());
    hold = Math.max(hold, T.min_scene - outElapsed() - fadeOut);
    await frames((hold + fadeOut + 0.05) * 1000);
    ms.end = now();
    ms.url = page.url();
    marks.scenes.push(ms);
  }
} finally {
  const video = page.video();
  await context.close();
  if (video) await fs.promises.rename(await video.path(), path.join(work, 'raw.webm'));
  fs.writeFileSync(path.join(work, 'marks.json'), JSON.stringify(marks, null, 2));
  await browser.close();
  server?.close();
}
console.log(`recorded ${marks.scenes.length} scenes, ${now().toFixed(1)} s raw`);
