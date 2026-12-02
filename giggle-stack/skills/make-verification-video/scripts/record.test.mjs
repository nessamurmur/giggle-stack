import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { PREVIEW_HOST, aimAt, createPreviewServer, installCursor, listenPreview, resolveInside } from './record.mjs';

async function launchChromium(t) {
  let chromium;
  try { ({ chromium } = await import('playwright')); }
  catch { t.skip('playwright is not installed'); return null; }
  try { return await chromium.launch(); }
  catch (e) { t.skip(e.message.split('\n')[0]); return null; }
}

function get(port, urlPath) {
  return new Promise((resolve, reject) => {
    const req = http.get({ host: PREVIEW_HOST, port, path: urlPath }, res => {
      const chunks = [];
      res.on('data', c => chunks.push(c));
      res.on('end', () => resolve({ status: res.statusCode, headers: res.headers, body: Buffer.concat(chunks).toString() }));
    });
    req.on('error', reject);
  });
}

test('resolveInside refuses traversal and a sibling prefix', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-root-'));
  const sibling = root + '-evil';
  fs.mkdirSync(sibling);
  fs.writeFileSync(path.join(sibling, 'secret.txt'), 'nope');
  fs.writeFileSync(path.join(root, 'ok.txt'), 'yes');
  assert.equal(resolveInside(root, '/ok.txt'), path.join(root, 'ok.txt'));
  assert.equal(resolveInside(root, '/../secret.txt'), null);
  assert.equal(resolveInside(root, '/%2e%2e/secret.txt'), null);
  assert.equal(resolveInside(root, '/%2e%2e%2fsecret.txt'), null);
  assert.equal(resolveInside(root, '/..%2f' + path.basename(sibling) + '/secret.txt'), null);
  fs.rmSync(root, { recursive: true, force: true });
  fs.rmSync(sibling, { recursive: true, force: true });
});

test('preview server returns 403 for a traversal path and stays on loopback', async () => {
  const parent = fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-srv-'));
  const root = path.join(parent, 'root');
  fs.mkdirSync(root);
  fs.writeFileSync(path.join(root, 'ok.txt'), 'yes');
  fs.writeFileSync(path.join(parent, 'secret.txt'), 'nope');
  const sibling = path.join(parent, 'root-evil');
  fs.mkdirSync(sibling);
  fs.writeFileSync(path.join(sibling, 'secret.txt'), 'sibling');
  const server = createPreviewServer(root);
  const addr = await listenPreview(server);
  try {
    assert.equal(addr.address, '127.0.0.1');
    const ok = await get(addr.port, '/ok.txt');
    assert.equal(ok.status, 200);
    assert.equal(ok.body, 'yes');
    const leaked = await get(addr.port, '/..%2fsecret.txt');
    assert.equal(leaked.status, 403);
    assert.equal(leaked.body.includes('nope'), false);
    const encoded = await get(addr.port, '/%2e%2e%2fsecret.txt');
    assert.equal(encoded.status, 403);
    const siblingHit = await get(addr.port, '/..%2froot-evil/secret.txt');
    assert.equal(siblingHit.status, 403);
    assert.equal(siblingHit.body.includes('sibling'), false);
  } finally {
    server.close();
    fs.rmSync(parent, { recursive: true, force: true });
  }
});

test('csp fixture is served with style-src self', async () => {
  const root = path.resolve(new URL('../fixture/app/', import.meta.url).pathname);
  const server = createPreviewServer(root);
  const addr = await listenPreview(server);
  try {
    const res = await get(addr.port, '/csp.html');
    assert.equal(res.status, 200);
    assert.equal(res.headers['content-security-policy'], "style-src 'self'");
    assert.match(res.body, /Save/);
  } finally {
    server.close();
  }
});

test('recording context bypasses page style policy', () => {
  const src = fs.readFileSync(new URL('./record.mjs', import.meta.url), 'utf8');
  assert.match(src, /bypassCSP:\s*true/);
  assert.equal((src.match(/\.listen\(/g) || []).length, 1);
  assert.match(src, /\.listen\(0,\s*PREVIEW_HOST/);
});

test('a scrollable panel click hits the button', async t => {
  const browser = await launchChromium(t);
  if (!browser) return;
  const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
  try {
    await page.setContent(`<!doctype html><body style="margin:0">
      <div id="panel" style="height:140px;overflow:auto;border:1px solid #000">
        <div style="height:500px">spacer</div>
        <button id="save" style="height:40px">Save</button>
      </div>
      <script>document.getElementById('save').addEventListener('click', () => { document.body.dataset.hit = 'yes'; });</script>
      </body>`);
    const point = await aimAt(page, page.getByRole('button', { name: 'Save' }), 600);
    await page.mouse.click(point.x, point.y);
    assert.equal(await page.evaluate(() => document.body.dataset.hit), 'yes');
  } finally {
    await browser.close();
  }
});

test('csp page still shows a click ripple', async t => {
  const browser = await launchChromium(t);
  if (!browser) return;
  const root = path.resolve(new URL('../fixture/app/', import.meta.url).pathname);
  const server = createPreviewServer(root);
  const addr = await listenPreview(server);
  const context = await browser.newContext({ bypassCSP: true });
  await context.addInitScript(installCursor);
  const page = await context.newPage();
  try {
    await page.goto(`http://${PREVIEW_HOST}:${addr.port}/csp.html`);
    const box = await page.getByRole('button', { name: 'Save' }).boundingBox();
    await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
    const ripple = await page.evaluate(() => {
      const el = document.querySelector('.__mvv_rip');
      if (!el) return null;
      const s = getComputedStyle(el);
      return { w: s.width, border: s.borderTopWidth, color: s.borderTopColor };
    });
    assert.ok(ripple, 'ripple element missing');
    assert.equal(ripple.w, '20px');
    assert.equal(ripple.border, '3px');
  } finally {
    await browser.close();
    server.close();
  }
});
