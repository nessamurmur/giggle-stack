import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { pathToFileURL } from 'node:url';
import { PREVIEW_HOST, aimAt, createPreviewServer, listenPreview, main, resolveInside } from './record.mjs';

function playwrightEntry() {
  const home = process.env.MVV_HOME || path.join(os.homedir(), '.cache', 'make-verification-video');
  return path.join(home, 'node_modules', 'playwright', 'index.mjs');
}

async function launchChromium() {
  const entry = playwrightEntry();
  assert.equal(fs.existsSync(entry), true, `playwright is not installed at ${entry}. Run setup.sh.`);
  const { chromium } = await import(pathToFileURL(entry).href);
  return chromium.launch();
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
    const handler = await get(addr.port, '/handler.html');
    assert.equal(handler.status, 200);
    assert.equal(handler.headers['content-security-policy'], "script-src 'self'");
    assert.match(handler.body, /onclick=/);
  } finally {
    server.close();
  }
});

test('a scrollable panel click hits the button', async () => {
  const browser = await launchChromium();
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

function countWhere(buf, pred) {
  let n = 0;
  for (let i = 0; i + 2 < buf.length; i += 3) if (pred(buf[i], buf[i + 1], buf[i + 2])) n += 1;
  return n;
}

function ffmpegFrame(video, t, vf) {
  return new Promise((resolve, reject) => {
    const args = ['-v', 'error', '-ss', t.toFixed(3), '-i', video, '-frames:v', '1'];
    if (vf) args.push('-vf', vf);
    args.push('-f', 'rawvideo', '-pix_fmt', 'rgb24', '-');
    execFile('ffmpeg', args, { encoding: 'buffer', maxBuffer: 16 * 1024 * 1024 }, (err, stdout) => {
      if (err) reject(err); else resolve(stdout);
    });
  });
}

async function recordPage(pageName) {
  const app = path.resolve(new URL('../fixture/app/', import.meta.url).pathname);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-rec-'));
  const script = path.join(dir, 'scenes.json');
  const work = path.join(dir, 'work');
  fs.mkdirSync(path.join(work, 'vo'), { recursive: true });
  fs.writeFileSync(path.join(work, 'vo', 'durations.json'), JSON.stringify({ shot: [0.4] }));
  fs.writeFileSync(script, JSON.stringify({
    title: 'CSP', synthetic: true, serve: app,
    scenes: [{ id: 'shot', open: '/' + pageName, say: 'Save.', actions: [{ click: { role: 'button', name: 'Save' } }] }],
  }));
  await main(script, work);
  const marks = JSON.parse(fs.readFileSync(path.join(work, 'marks.json'), 'utf8'));
  return { dir, video: path.join(work, 'raw.webm'), click: marks.scenes[0].clicks[0] };
}

test('csp page still shows a click ripple', async () => {
  const rec = await recordPage('csp.html');
  try {
    const crop = `crop=140:140:${Math.max(0, Math.round(rec.click.x) - 70)}:${Math.max(0, Math.round(rec.click.y) - 70)}`;
    let pink = 0;
    for (const dt of [0.08, 0.16, 0.28]) {
      const frame = await ffmpegFrame(rec.video, rec.click.t + dt, crop);
      pink = Math.max(pink, countWhere(frame, (r, g, b) => r > 190 && g < 150 && b > 80 && r - g > 80));
    }
    assert.ok(pink >= 40, `ripple pixels ${pink}`);
  } finally {
    fs.rmSync(rec.dir, { recursive: true, force: true });
  }
});

test('an inline handler stays blocked under script-src self', async () => {
  const rec = await recordPage('handler.html');
  try {
    const frame = await ffmpegFrame(rec.video, rec.click.t + 0.4);
    const green = countWhere(frame, (r, g, b) => g > 180 && r < 80 && b < 80);
    assert.ok(green < 500, `inline handler painted ${green} green pixels`);
  } finally {
    fs.rmSync(rec.dir, { recursive: true, force: true });
  }
});
