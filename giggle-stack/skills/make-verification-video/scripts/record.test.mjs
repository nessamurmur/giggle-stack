import assert from 'node:assert/strict';
import { execFile, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { pathToFileURL } from 'node:url';
import { PREVIEW_HOST, aimAt, createPreviewServer, listenPreview, main, resolveInside, firstFrameLead, shiftMarksByFirstFrame } from './record.mjs';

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

function typeEndingMarks() {
  return {
    scenes: [{
      id: 'search',
      start: 4,
      act_start: 5,
      act_end: 6.5,
      end: 8,
      clicks: [{ t: 5.5, x: 12, y: 18 }],
      waits: [{ start: 6, end: 6.4, wait_text: 'Saving' }],
      actions: [{ click: { role: 'searchbox' } }, { type: 'giz', into: { role: 'searchbox' } }],
    }],
  };
}

function webmWithLead(lead, seconds) {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-lead-')), 'raw.webm');
  const args = ['-y', '-v', 'error', '-f', 'lavfi', '-i', `color=c=black:s=160x120:d=${seconds}`];
  if (lead) args.push('-output_ts_offset', String(lead));
  args.push('-c:v', 'libvpx-vp9', '-an', file);
  execFileSync('ffmpeg', args);
  return file;
}

function fileDuration(video) {
  return parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video], { encoding: 'utf8' }));
}

function assertEarlierBy(before, after, lead) {
  const moved = t => Math.round((t - lead) * 1000) / 1000;
  const a = before.scenes[0], b = after.scenes[0];
  for (const key of ['start', 'act_start', 'act_end', 'end']) assert.equal(b[key], moved(a[key]));
  assert.equal(b.clicks[0].t, moved(a.clicks[0].t));
  assert.equal(b.waits[0].start, moved(a.waits[0].start));
  assert.equal(b.waits[0].end, moved(a.waits[0].end));
}

test('a scene that ends in type shifts earlier by the first frame, even when the file is longer', () => {
  const video = webmWithLead(0.08, 10);
  const duration = fileDuration(video);
  const before = typeEndingMarks();
  assert.equal(before.scenes[0].actions.at(-1).type, 'giz');
  assert.ok(duration > before.scenes[0].end);
  const marks = structuredClone(before);
  assert.equal(shiftMarksByFirstFrame(video, marks), true);
  assertEarlierBy(before, marks, 0.08);
});

test('a late first frame shifts every mark earlier by that lead', () => {
  const video = webmWithLead(1.398, 10);
  const before = typeEndingMarks();
  const marks = structuredClone(before);
  assert.equal(shiftMarksByFirstFrame(video, marks), true);
  assertEarlierBy(before, marks, 1.398);
});

test('a rebased file shifts earlier by the start the encoder removed', () => {
  const video = webmWithLead(0, 4);
  const duration = fileDuration(video);
  assert.equal(firstFrameLead(video), 0);
  const before = typeEndingMarks();
  const end = Math.round((duration + 1.2) * 1000) / 1000;
  const scene = before.scenes[0];
  scene.start = Math.round((end - 4) * 1000) / 1000;
  scene.act_start = Math.round((end - 3) * 1000) / 1000;
  scene.act_end = Math.round((end - 1.5) * 1000) / 1000;
  scene.end = end;
  scene.clicks[0].t = Math.round((end - 2.5) * 1000) / 1000;
  scene.waits[0].start = Math.round((end - 2) * 1000) / 1000;
  scene.waits[0].end = Math.round((end - 1.6) * 1000) / 1000;
  const marks = structuredClone(before);
  assert.equal(shiftMarksByFirstFrame(video, marks), true);
  assertEarlierBy(before, marks, 1.2);
});

test('a rebased file that runs past the last scene does not shift marks later', () => {
  const video = webmWithLead(0, 8);
  const duration = fileDuration(video);
  assert.equal(firstFrameLead(video), 0);
  const before = typeEndingMarks();
  before.scenes[0].end = Math.round((duration - 1.1) * 1000) / 1000;
  assert.ok(duration > before.scenes[0].end);
  const marks = structuredClone(before);
  assert.equal(shiftMarksByFirstFrame(video, marks), true);
  assert.deepEqual(marks, before);
});

test('a missing video leaves marks unshifted', () => {
  const marks = typeEndingMarks();
  const before = structuredClone(marks);
  const errors = [];
  const write = console.error;
  console.error = (...args) => errors.push(args.join(' '));
  try {
    assert.equal(shiftMarksByFirstFrame('/no/such/raw.webm', marks), false);
  } finally {
    console.error = write;
  }
  assert.deepEqual(marks, before);
  assert.match(errors.join('\n'), /marks were not shifted/);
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
