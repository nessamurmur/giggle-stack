// Records the shot list in a scene script with Playwright.
// Usage: node record.mjs <script.json> <workdir>
// Needs <workdir>/vo/durations.json from tts.py, so each scene can hold until its narration is done.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync, spawn } from 'node:child_process';
import { pathToFileURL } from 'node:url';

const T = JSON.parse(fs.readFileSync(new URL('./timing.json', import.meta.url)));

export const PREVIEW_HOST = '127.0.0.1';
const MIME = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.gif': 'image/gif', '.webp': 'image/webp', '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.woff': 'font/woff',
  '.xml': 'application/xml', '.txt': 'text/plain; charset=utf-8', '.wasm': 'application/wasm', '.pf_meta': 'application/octet-stream' };

// A request stays inside root only when the resolved path is root itself or a file under it.
// A string prefix would allow a sibling such as root-evil, and ../ climbs out.
export function resolveInside(root, urlPath) {
  const base = path.resolve(root);
  let pathname;
  try { pathname = decodeURIComponent(String(urlPath).split('?')[0]); }
  catch { return null; }
  if (pathname.includes('\0')) return null;
  const candidate = path.resolve(base, pathname.replace(/^\/+/, ''));
  if (candidate !== base && !candidate.startsWith(base + path.sep)) return null;
  return candidate;
}

export function createPreviewServer(root) {
  const baseRoot = path.resolve(root);
  return http.createServer((req, res) => {
    let pathname = '/';
    try { pathname = new URL(req.url, 'http://127.0.0.1').pathname; }
    catch { res.writeHead(400); return res.end(); }
    let f = resolveInside(baseRoot, pathname);
    if (!f) { res.writeHead(403); return res.end(); }
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) {
      if (!pathname.endsWith('/')) { res.writeHead(301, { location: pathname + '/' }); return res.end(); }
      f = resolveInside(baseRoot, pathname + 'index.html');
      if (!f) { res.writeHead(403); return res.end(); }
    }
    if (!fs.existsSync(f)) {
      const nf = resolveInside(baseRoot, '/404.html');
      res.writeHead(404, { 'content-type': MIME['.html'] });
      return res.end(nf && fs.existsSync(nf) ? fs.readFileSync(nf) : 'Not found');
    }
    const headers = { 'content-type': MIME[path.extname(f).toLowerCase()] ?? 'application/octet-stream' };
    if (path.basename(f) === 'csp.html') headers['content-security-policy'] = "style-src 'self'";
    if (path.basename(f) === 'handler.html') headers['content-security-policy'] = "script-src 'self'";
    res.writeHead(200, headers);
    fs.createReadStream(f).pipe(res);
  });
}

export function listenPreview(server) {
  return new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, PREVIEW_HOST, () => resolve(server.address()));
  });
}

// Playwright video draws no mouse. Inject an arrow cursor (hotspot at the tip) and a click ripple.
// Both survive navigation: the last position and a recent click are kept in sessionStorage.
export function installCursor() {
  const K = '__mvv';
  const st = () => { try { return JSON.parse(sessionStorage.getItem(K)) || {}; } catch { return {}; } };
  const save = o => { try { sessionStorage.setItem(K, JSON.stringify({ ...st(), ...o })); } catch {} };
  const css = `#__mvv_cur{position:fixed;left:0;top:0;width:26px;height:26px;z-index:2147483647;pointer-events:none;transition:transform .12s ease-out;transform-origin:0 0}`;
  const RIPPLE_MS = 800;
  const ripple = (x, y, ageMs = 0) => {
    if (ageMs >= RIPPLE_MS || document.getElementById('__mvv_rip')) return;
    const canvas = document.createElement('canvas');
    canvas.id = '__mvv_rip';
    canvas.width = 64; canvas.height = 64;
    canvas.style.position = 'fixed';
    canvas.style.left = (x - 32) + 'px';
    canvas.style.top = (y - 32) + 'px';
    canvas.style.zIndex = '2147483646';
    canvas.style.pointerEvents = 'none';
    const ctx = canvas.getContext('2d');
    document.documentElement.appendChild(canvas);
    const born = performance.now() - ageMs;
    const paint = () => {
      const age = performance.now() - born;
      if (age >= RIPPLE_MS) { canvas.remove(); return; }
      ctx.clearRect(0, 0, 64, 64);
      ctx.fillStyle = '#ff3d7f';
      ctx.beginPath();
      ctx.arc(32, 32, 16 + (Math.floor(age / 40) % 2), 0, Math.PI * 2);
      ctx.fill();
      requestAnimationFrame(paint);
    };
    paint();
  };
  globalThis.__mvvRipple = ripple;
  const mount = () => {
    if (document.getElementById('__mvv_cur')) return;
    const sheet = new CSSStyleSheet();
    sheet.replaceSync(css);
    document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet];
    const c = document.createElement('div'); c.id = '__mvv_cur';
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('width', '26'); svg.setAttribute('height', '26'); svg.setAttribute('viewBox', '0 0 26 26');
    const mark = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    mark.setAttribute('d', 'M1 1 L1 20 L6 15.5 L9.5 23.5 L13 22 L9.6 14.2 L16 14.2 Z');
    mark.setAttribute('fill', '#fff'); mark.setAttribute('stroke', '#111');
    mark.setAttribute('stroke-width', '1.6'); mark.setAttribute('stroke-linejoin', 'round');
    svg.appendChild(mark); c.appendChild(svg);
    const s0 = st(); if (s0.x == null) c.style.display = 'none';
    c.style.left = (s0.x ?? 0) + 'px'; c.style.top = (s0.y ?? 0) + 'px';
    document.documentElement.appendChild(c);
    if (s0.click && Date.now() - s0.click.t < 1500) ripple(s0.click.x, s0.click.y, Math.min(250, Date.now() - s0.click.t)); // finish the ripple on the new page
    addEventListener('mousemove', e => { c.style.display = ''; c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; save({ x: e.clientX, y: e.clientY }); }, true);
    addEventListener('mousedown', e => { c.style.transform = 'scale(.85)'; ripple(e.clientX, e.clientY); save({ click: { x: e.clientX, y: e.clientY, t: Date.now() } }); }, true);
    addEventListener('mouseup', () => { c.style.transform = ''; }, true);
  };
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', mount); else mount();
}

// Smooth scroll on animation frames so the viewer can follow it.
export async function smoothScroll(page, dy) {
  await page.evaluate(({ dy, ms }) => new Promise(r => {
    const y0 = scrollY, s = performance.now(), e = p => (p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2);
    const f = () => { const p = Math.min(1, (performance.now() - s) / ms); scrollTo(0, y0 + dy * e(p)); p < 1 ? requestAnimationFrame(f) : r(); };
    requestAnimationFrame(f);
  }), { dy, ms: Math.min(1600, 500 + Math.abs(dy) * 1.2) });
}

// Bring a locator through its scrollable ancestors, then confirm the point hits it.
export async function aimAt(page, locator, viewportH, anchor = null) {
  await locator.waitFor({ state: 'visible', timeout: 15000 });
  await locator.scrollIntoViewIfNeeded();
  let box = await locator.boundingBox();
  if (!box) throw new Error('target has no box');
  const top = viewportH * 0.2, bottom = viewportH * 0.7;
  if (anchor != null || box.y < top || box.y + box.height > bottom) {
    await smoothScroll(page, box.y - viewportH * (anchor ?? 0.35));
    await locator.scrollIntoViewIfNeeded();
    box = await locator.boundingBox();
    if (!box) throw new Error('target has no box');
  }
  const x = box.x + box.width / 2, y = box.y + Math.min(box.height / 2, 18);
  const ok = await locator.evaluate((el, pt) => {
    const at = document.elementFromPoint(pt.x, pt.y);
    return !!at && (at === el || el.contains(at));
  }, { x, y });
  if (!ok) throw new Error(`point ${Math.round(x)},${Math.round(y)} misses the target`);
  return { x, y };
}

const SENTINEL_CATCH_MS = 8000;
const SENTINEL_TAKES = 3;
const SENTINEL_FPS = 30;
const SENTINEL_PX = 16;
const SENTINEL_MAX_START = 0.5;
const SENTINEL_BLANK = '/__mvv_blank';

function isBluePixel(r, g, b) {
  return r < 80 && g < 80 && b > 170;
}

function isMagentaPixel(r, g, b) {
  return r > 170 && g < 80 && b > 170;
}

// Left half blue, right half magenta. A plain blue page matches only the left half.
function frameIsSentinel(buf) {
  let left = 0;
  let right = 0;
  const w = SENTINEL_PX;
  for (let y = 0; y < w; y++) {
    for (let x = 0; x < w / 2; x++) {
      const p = (y * w + x) * 3;
      if (isBluePixel(buf[p], buf[p + 1], buf[p + 2])) left += 1;
    }
    for (let x = w / 2; x < w; x++) {
      const p = (y * w + x) * 3;
      if (isMagentaPixel(buf[p], buf[p + 1], buf[p + 2])) right += 1;
    }
  }
  return left >= 100 && right >= 100;
}

function readSentinelFrames(video, fps, maxSeconds) {
  let raw;
  const args = ['-v', 'error', '-i', video];
  if (maxSeconds) args.push('-t', String(maxSeconds));
  args.push('-vf', `fps=${fps},scale=${SENTINEL_PX}:${SENTINEL_PX}:flags=area`, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-');
  try {
    raw = execFileSync('ffmpeg', args, { encoding: 'buffer', maxBuffer: 32 * 1024 * 1024, timeout: maxSeconds ? 3000 : 8000, stdio: ['ignore', 'pipe', 'pipe'] });
  } catch (e) {
    raw = e.stdout;
  }
  return Buffer.isBuffer(raw) ? raw : Buffer.alloc(0);
}

// The clock starts before Playwright's first frame, and that frame's timestamp is 0.
// The end of the marker is the offset. File duration is not: recording continues after the last scene.
// A run that starts late is an app splash, not the cover, so it is not a sync frame.
export function sentinelSpan(video) {
  const raw = readSentinelFrames(video, SENTINEL_FPS);
  const frame = SENTINEL_PX * SENTINEL_PX * 3;
  let start = null;
  for (let i = 0, n = 0; i + frame <= raw.length; i += frame, n++) {
    const hit = frameIsSentinel(raw.subarray(i, i + frame));
    if (start == null) {
      if (!hit) continue;
      const t = n / SENTINEL_FPS;
      if (t > SENTINEL_MAX_START) return null;
      start = t;
    } else if (!hit) {
      return { start: Math.round(start * 1000) / 1000, end: Math.round((n / SENTINEL_FPS) * 1000) / 1000 };
    }
  }
  return null;
}

export function sentinelEndTime(video) {
  const span = sentinelSpan(video);
  return span ? span.end : null;
}

function growingWebmHasSentinel(dir) {
  let names;
  try { names = fs.readdirSync(dir); } catch { return false; }
  const frame = SENTINEL_PX * SENTINEL_PX * 3;
  for (const name of names) {
    if (!name.endsWith('.webm') || name === 'raw.webm') continue;
    const file = path.join(dir, name);
    try { if (fs.statSync(file).size < 1024) continue; } catch { continue; }
    const raw = readSentinelFrames(file, 10, 1);
    for (let i = 0; i + frame <= raw.length; i += frame) {
      if (frameIsSentinel(raw.subarray(i, i + frame))) return true;
    }
  }
  return false;
}

export function shiftMarksBySentinel(video, marks, sentinelWall) {
  const videoT = sentinelEndTime(video);
  if (videoT == null || !Number.isFinite(sentinelWall)) {
    console.error('make-verification-video: could not find the sentinel frame; marks were not shifted');
    return false;
  }
  const lead = Math.round((sentinelWall - videoT) * 1000) / 1000;
  const shift = t => Math.max(0, Math.round((t - lead) * 1000) / 1000);
  for (const sc of marks.scenes) {
    sc.start = shift(sc.start);
    sc.act_start = Math.max(sc.start, shift(sc.act_start));
    sc.act_end = Math.max(sc.act_start, shift(sc.act_end));
    sc.end = Math.max(sc.act_end, shift(sc.end));
    for (const c of sc.clicks) c.t = shift(c.t);
    for (const w of sc.waits) { w.start = Math.max(0, shift(w.start)); w.end = Math.max(w.start, shift(w.end)); }
  }
  return true;
}

export async function main(scriptPath = process.argv[2], work = process.argv[3], options = {}) {
  scriptPath = path.resolve(scriptPath);
  work = path.resolve(work);
  const ahead = Number.isFinite(options.aheadMs) && options.aheadMs > 0 ? options.aheadMs : 0;
  const S = JSON.parse(fs.readFileSync(scriptPath, 'utf8'));
  for (const { id, expect } of S.scenes) {
    if (expect === undefined) continue;
    if (!Array.isArray(expect) || !expect.length || !expect.every(s => typeof s === 'string' && s.trim())) {
      throw new Error(`Scene '${id}': set expect to a non-empty array of visible text, such as ["Saved"]`);
    }
  }
  const durations = JSON.parse(fs.readFileSync(path.join(work, 'vo', 'durations.json'), 'utf8'));
  const home = process.env.MVV_HOME || path.join(os.homedir(), '.cache', 'make-verification-video');
  const { chromium } = await import(path.join(home, 'node_modules', 'playwright', 'index.mjs'));
  const [W, H] = S.viewport ?? [1280, 720];

  let server, base = S.base_url;
  if (S.serve) {
    const root = path.resolve(path.dirname(scriptPath), S.serve);
    server = createPreviewServer(root);
    const addr = await listenPreview(server);
    base = `http://${PREVIEW_HOST}:${addr.port}`;
  }
  if (!base) throw new Error('script needs "serve" (a local directory) or "base_url"');
  const url = p => new URL(p, base.endsWith('/') ? base : base + '/').toString();
  const warn = typeof options.warn === 'function' ? options.warn : msg => console.error(msg);

  async function recordOneTake() {
  for (const name of fs.readdirSync(work)) {
    if (name.endsWith('.webm')) fs.rmSync(path.join(work, name), { force: true });
  }
  const browser = await chromium.launch({ args: ['--hide-scrollbars'] });
  const context = await browser.newContext({
    viewport: { width: W, height: H }, deviceScaleFactor: 1,
  });
  const blocked = S.block ?? ['googletagmanager.com', 'google-analytics.com', 'plausible.io', 'segment.io', 'hotjar.com'];
  await context.route(u => blocked.some(h => u.hostname.endsWith(h)), r => r.abort());
  await context.addInitScript(installCursor);

  const t0 = Date.now() - ahead;
  const page = await context.newPage();
  // Playwright's own webm stays empty until the recording closes, so the cover gate cannot see it.
  // This file is flushed while the page is still open.
  const liveWebm = path.join(work, 'live.webm');
  const ff = spawn('ffmpeg', [
    '-loglevel', 'error', '-y',
    '-f', 'image2pipe', '-vcodec', 'mjpeg', '-framerate', '20', '-i', 'pipe:0',
    '-an', '-c:v', 'libvpx-vp9', '-deadline', 'realtime', '-cpu-used', '8', '-lag-in-frames', '0',
    '-b:v', '2M', '-g', '1', '-flush_packets', '1',
    '-f', 'webm', '-cluster_time_limit', '100', liveWebm,
  ], { stdio: ['pipe', 'ignore', 'pipe'] });
  let ffError = '';
  ff.stderr.on('data', chunk => { ffError += chunk.toString(); });
  const cdp = await context.newCDPSession(page);
  let latestFrame = null;
  cdp.on('Page.screencastFrame', event => {
    latestFrame = Buffer.from(event.data, 'base64');
    cdp.send('Page.screencastFrameAck', { sessionId: event.sessionId }).catch(() => {});
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 70, maxWidth: W, maxHeight: H, everyNthFrame: 1 });
  const pump = setInterval(() => {
    if (latestFrame && ff.stdin.writable) ff.stdin.write(latestFrame);
  }, 50);
  const stopVideo = async () => {
    clearInterval(pump);
    await cdp.send('Page.stopScreencast').catch(() => {});
    if (ff.stdin.writable) ff.stdin.end();
    await new Promise(resolve => ff.once('close', resolve));
  };
  const now = () => (Date.now() - t0) / 1000;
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

  const marks = { viewport: [W, H], base, scenes: [] };
  let ms;
  async function run(a) {
    if (a.goto) { await page.goto(url(a.goto), { waitUntil: 'domcontentloaded' }); }
    else if (a.click || a.hover) {
      const { x, y } = await aimAt(page, loc(a.click ?? a.hover), H);
      await moveTo(x, y);
      if (a.click) {
        await frames(T.pre_click * 1000);                // let the eye land before the click
        ms.clicks.push({ t: now(), x, y });
        const want = a.url ? new URL(url(a.url)) : null, before = page.url();
        const nav = want ? page.waitForURL(u => u.href !== before && u.pathname === want.pathname, { waitUntil: 'domcontentloaded', timeout: 20000 }) : null;
        await page.mouse.down();
        await page.evaluate(({ x, y }) => globalThis.__mvvRipple?.(x, y), { x, y }).catch(e => { if (!/context was destroyed|navigation/i.test(e.message)) throw e; });
        await frames((nav ? T.click_down_nav : T.click_down) * 1000);
        await page.mouse.up();
        if (nav) await nav;
      }
    }
    else if (a.type) { await loc(a.into).pressSequentially(a.type, { delay: a.delay ?? 90 }); }
    else if (a.press) { await page.keyboard.press(a.press); }
    else if (a.scroll) {
      if (typeof a.scroll === 'number') await smoothScroll(page, a.scroll);
      else await aimAt(page, loc(a.scroll), H, a.at ?? 0.25);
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

  async function showSentinel() {
    if (options.paintSentinel === false) return { wall: now(), saw: false };
    // Adopted stylesheet, same as the cursor, so a page that blocks inline styles still shows the frame.
    // The halves repaint on every animation frame. A static cover never reaches the file.
    await page.evaluate(() => {
      const sheet = new CSSStyleSheet();
      sheet.replaceSync('#__mvv_sentinel{position:fixed;inset:0;z-index:2147483647;display:flex}#__mvv_sentinel_l,#__mvv_sentinel_r{flex:1 1 50%}');
      document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet];
      const el = document.createElement('div');
      el.id = '__mvv_sentinel';
      const left = document.createElement('div');
      left.id = '__mvv_sentinel_l';
      const right = document.createElement('div');
      right.id = '__mvv_sentinel_r';
      el.append(left, right);
      document.documentElement.appendChild(el);
      let flip = false;
      const tick = () => {
        if (!el.isConnected) return;
        flip = !flip;
        left.style.background = flip ? '#0000ff' : '#0000fe';
        right.style.background = flip ? '#ff00ff' : '#fe00ff';
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
    // Remove the cover only after a decoded frame shows it. 8 seconds is the cap.
    const deadline = Date.now() + SENTINEL_CATCH_MS;
    let saw = false;
    while (Date.now() < deadline) {
      if (growingWebmHasSentinel(work)) { saw = true; break; }
      await frames(200);
    }
    if (!saw) saw = growingWebmHasSentinel(work);
    if (!saw) return { wall: now(), saw: false };
    await page.evaluate(() => { document.getElementById('__mvv_sentinel')?.remove(); });
    await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
    const wall = now();
    // White frames after the marker, so the run has an end before the app.
    await frames(300);
    return { wall, saw: true };
  }

  let recordError;
  let sentinelWall = null;
  try {
    // The recorder answers this path. The app's own /blank.html is never loaded, so a dialog on the app cannot cover the marker.
    await page.route(u => u.pathname === SENTINEL_BLANK, route => route.fulfill({
      status: 200,
      contentType: 'text/html; charset=utf-8',
      body: '<!doctype html><html><head><meta charset="utf-8"><title>Blank</title></head><body style="margin:0;background:#fff"></body></html>',
    }));
    await page.goto(url(SENTINEL_BLANK), { waitUntil: 'domcontentloaded' });
    const sentinel = await showSentinel();
    sentinelWall = sentinel.wall;
    if (!sentinel.saw) {
      recordError = new Error('make-verification-video: could not find the sentinel frame; marks were not shifted');
      recordError.retryable = true;
    } else {
      await page.goto(url(S.scenes[0].open ?? '/'), { waitUntil: 'domcontentloaded' });
      await page.mouse.move(cur.x, cur.y);
      for (const [i, sc] of S.scenes.entries()) {
        const last = i === S.scenes.length - 1;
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
    }
  } catch (e) {
    recordError = e;
  } finally {
    if (ahead) {
      try { await frames(ahead); } catch { /* the page may already be gone */ }
    }
    await stopVideo();
    await context.close();
    const saved = path.join(work, 'raw.webm');
    if (fs.existsSync(liveWebm)) await fs.promises.rename(liveWebm, saved);
    if (!recordError && ffError.trim()) recordError = new Error(`make-verification-video: ffmpeg failed (${ffError.trim()})`);
    if (!recordError && (!fs.existsSync(saved) || !shiftMarksBySentinel(saved, marks, sentinelWall))) {
      recordError = new Error('make-verification-video: could not find the sentinel frame; marks were not shifted');
    }
    fs.writeFileSync(path.join(work, 'marks.json'), JSON.stringify(marks, null, 2));
    await browser.close();
  }
  if (recordError) throw recordError;
  console.log(`recorded ${marks.scenes.length} scenes, ${now().toFixed(1)} s raw`);
  }

  try {
    for (let take = 1; take <= SENTINEL_TAKES; take++) {
      try {
        await recordOneTake();
        return;
      } catch (e) {
        const retryable = e instanceof Error && e.retryable === true;
        if (!retryable || take === SENTINEL_TAKES) throw e;
        warn(`no sync frame in recording, retrying (${take + 1}/${SENTINEL_TAKES})`);
      }
    }
  } finally {
    server?.close();
  }
}

const isMain = process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href;
if (isMain) await main();
