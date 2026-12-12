import assert from 'node:assert/strict';
import { execFile, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { pathToFileURL } from 'node:url';
import { PREVIEW_HOST, aimAt, createPreviewServer, listenPreview, main, resolveInside, sentinelEndTime, sentinelSpan, shiftMarksBySentinel } from './record.mjs';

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

test('an explicit empty expect cannot skip the screen check', async t => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-scenes-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const script = path.join(dir, 'scenes.json');
  fs.mkdirSync(path.join(dir, 'vo'));
  fs.writeFileSync(path.join(dir, 'vo', 'durations.json'), JSON.stringify({ save: [0.4] }));
  for (const expect of [[], 'Saved', [' '], [42]]) {
    fs.writeFileSync(script, JSON.stringify({ scenes: [{ id: 'save', say: 'Save.', expect }] }));
    await assert.rejects(main(script, dir), /save.*expect.*non-empty array/);
  }
});

async function recordPage(pageName, options) {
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
  try {
    await main(script, work, options);
  } catch (e) {
    fs.rmSync(dir, { recursive: true, force: true });
    throw e;
  }
  const marks = JSON.parse(fs.readFileSync(path.join(work, 'marks.json'), 'utf8'));
  return { dir, video: path.join(work, 'raw.webm'), click: marks.scenes[0].clicks[0], marks };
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

function webmWithSentinel(markerSeconds, totalSeconds) {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-sent-')), 'raw.webm');
  const rest = Math.max(0.2, totalSeconds - markerSeconds);
  execFileSync('ffmpeg', [
    '-y', '-v', 'error',
    '-f', 'lavfi', '-i', `color=c=0x0000ff:s=80x120:d=${markerSeconds}:r=30`,
    '-f', 'lavfi', '-i', `color=c=0xff00ff:s=80x120:d=${markerSeconds}:r=30`,
    '-f', 'lavfi', '-i', `color=c=black:s=160x120:d=${rest}:r=30`,
    '-filter_complex', '[0:v][1:v]hstack=inputs=2[s];[s][2:v]concat=n=2:v=1:a=0',
    '-c:v', 'libvpx-vp9', '-b:v', '1M', '-an', file,
  ]);
  return file;
}

function webmBlack(seconds) {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-black-')), 'raw.webm');
  execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 'lavfi', '-i', `color=c=black:s=160x120:d=${seconds}:r=30`, '-c:v', 'libvpx-vp9', '-an', file]);
  return file;
}

function firstRipple(video, click) {
  const fps = 30;
  const x = Math.max(0, Math.min(1280 - 140, Math.round(click.x) - 70));
  const y = Math.max(0, Math.min(720 - 140, Math.round(click.y) - 70));
  const raw = execFileSync('ffmpeg', [
    '-v', 'error', '-i', video, '-vf', `fps=${fps},crop=140:140:${x}:${y}`,
    '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-',
  ], { encoding: 'buffer', maxBuffer: 64 * 1024 * 1024 });
  const frame = 140 * 140 * 3;
  for (let i = 0, n = 0; i + frame <= raw.length; i += frame, n++) {
    if (countWhere(raw.subarray(i, i + frame), (r, g, b) => r > 190 && g < 150 && b > 80 && r - g > 80) >= 40) {
      return Math.round((n / fps) * 1000) / 1000;
    }
  }
  return null;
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

function webmBlueThenSplash() {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-splash-')), 'raw.webm');
  execFileSync('ffmpeg', [
    '-y', '-v', 'error',
    '-f', 'lavfi', '-i', 'color=c=0x0000ff:s=80x120:d=0.4:r=30',
    '-f', 'lavfi', '-i', 'color=c=0xff00ff:s=80x120:d=0.4:r=30',
    '-f', 'lavfi', '-i', 'color=c=white:s=160x120:d=0.3:r=30',
    '-f', 'lavfi', '-i', 'color=c=0x0000ff:s=160x120:d=1:r=30',
    '-filter_complex', '[0:v][1:v]hstack=inputs=2[s];[s][2:v][3:v]concat=n=3:v=1:a=0',
    '-c:v', 'libvpx-vp9', '-b:v', '1M', '-an', file,
  ]);
  return file;
}

function webmLateBlue() {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-late-')), 'raw.webm');
  execFileSync('ffmpeg', [
    '-y', '-v', 'error',
    '-f', 'lavfi', '-i', 'color=c=white:s=160x120:d=1:r=30',
    '-f', 'lavfi', '-i', 'color=c=0x0000ff:s=160x120:d=1.5:r=30',
    '-f', 'lavfi', '-i', 'color=c=white:s=160x120:d=0.5:r=30',
    '-filter_complex', '[0:v][1:v][2:v]concat=n=3:v=1:a=0',
    '-c:v', 'libvpx-vp9', '-b:v', '1M', '-an', file,
  ]);
  return file;
}

test('a later blue splash is not the sync frame', () => {
  const videoT = sentinelEndTime(webmBlueThenSplash());
  assert.ok(videoT != null && Math.abs(videoT - 0.4) <= 0.05, `sentinel end ${videoT}`);
});

test('a blue splash that starts late does not move the marks', () => {
  const before = typeEndingMarks();
  const marks = structuredClone(before);
  assert.equal(shiftMarksBySentinel(webmLateBlue(), marks, 8.3), false);
  assert.equal(marks.scenes[0].clicks[0].t, before.scenes[0].clicks[0].t);
});

test('a sentinel end shifts marks by the clock gap, even when the file is longer', () => {
  const video = webmWithSentinel(0.4, 10);
  const videoT = sentinelEndTime(video);
  assert.ok(videoT != null && Math.abs(videoT - 0.4) <= 0.05, `sentinel end ${videoT}`);
  const before = typeEndingMarks();
  assert.equal(before.scenes[0].actions.at(-1).type, 'giz');
  assert.ok(fileDuration(video) > before.scenes[0].end);
  const marks = structuredClone(before);
  const wall = Math.round((videoT + 0.6) * 1000) / 1000;
  assert.equal(shiftMarksBySentinel(video, marks, wall), true);
  assertEarlierBy(before, marks, 0.6);
});

test('a video with no sentinel leaves marks unshifted', () => {
  const marks = typeEndingMarks();
  const before = structuredClone(marks);
  const errors = [];
  const write = console.error;
  console.error = (...args) => errors.push(args.join(' '));
  try {
    assert.equal(shiftMarksBySentinel(webmBlack(2), marks, 1), false);
    assert.equal(shiftMarksBySentinel('/no/such/raw.webm', marks, 1), false);
  } finally {
    console.error = write;
  }
  assert.deepEqual(marks, before);
  assert.match(errors.join('\n'), /marks were not shifted/);
});

test('a take with no blue frame retries and then fails', async () => {
  const lines = [];
  await assert.rejects(
    () => recordPage('csp.html', { paintSentinel: false, warn: msg => lines.push(msg) }),
    /could not find the sentinel frame/,
  );
  assert.match(lines.join('\n'), /no sync frame in recording, retrying \(2\/3\)/);
  assert.match(lines.join('\n'), /no sync frame in recording, retrying \(3\/3\)/);
  assert.equal(lines.length, 2);
});

test('click mark meets the ripple when the file runs past the last scene', async () => {
  // aheadMs starts the clock early and holds the page open for the same time after the last scene.
  // The file is then long enough that a duration comparison hides the offset.
  const rec = await recordPage('csp.html', { aheadMs: 800 });
  try {
    const ripple = firstRipple(rec.video, rec.click);
    assert.ok(ripple != null, 'no ripple in the recording');
    assert.ok(Math.abs(rec.click.t - ripple) <= 0.12, `click ${rec.click.t} ripple ${ripple}`);
    const duration = fileDuration(rec.video);
    const end = rec.marks.scenes[0].end;
    assert.ok(duration - end >= 0.5, `duration ${duration} scene end ${end}`);
  } finally {
    fs.rmSync(rec.dir, { recursive: true, force: true });
  }
});

test('the sync frame is in the file before the cover comes off', async () => {
  const rec = await recordPage('csp.html');
  try {
    const span = sentinelSpan(rec.video);
    assert.ok(span != null, 'no sync frame in the finished file');
    assert.ok(span.start <= 0.5, `sync frame starts at ${span.start}`);
    assert.ok(span.end < rec.click.t - 0.3, `sentinel ${span.end} click ${rec.click.t}`);
  } finally {
    fs.rmSync(rec.dir, { recursive: true, force: true });
  }
});

test('a dialog on the app cannot hide the sync frame', async () => {
  const html = `<!doctype html><html><head><meta charset="utf-8"><title>Dialog</title>
<style>dialog{position:fixed;inset:0;width:100%;height:100%;border:0;background:#111}dialog::backdrop{background:#111}</style>
</head><body>
<dialog id="hi"><p>Start here.</p><button id="go">Continue</button></dialog>
<button id="save">Save</button>
<script>
document.getElementById('hi').showModal();
document.getElementById('go').addEventListener('click', () => document.getElementById('hi').close());
</script></body></html>`;
  const server = http.createServer((req, res) => {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    res.end(html);
  });
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  const port = server.address().port;
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mvv-dialog-'));
  const work = path.join(dir, 'work');
  fs.mkdirSync(path.join(work, 'vo'), { recursive: true });
  fs.writeFileSync(path.join(work, 'vo', 'durations.json'), JSON.stringify({ shot: [0.4] }));
  const script = path.join(dir, 'scenes.json');
  fs.writeFileSync(script, JSON.stringify({
    title: 'Dialog', synthetic: true, base_url: `http://127.0.0.1:${port}/`,
    scenes: [{ id: 'shot', open: '/', say: 'Continue.', actions: [{ click: { role: 'button', name: 'Continue' } }] }],
  }));
  try {
    await main(script, work);
    const marks = JSON.parse(fs.readFileSync(path.join(work, 'marks.json'), 'utf8'));
    const span = sentinelSpan(path.join(work, 'raw.webm'));
    assert.ok(span != null && span.start <= 0.5, `sync frame ${JSON.stringify(span)}`);
    assert.ok(span.end < marks.scenes[0].clicks[0].t - 0.3, `sentinel ${span.end} click ${marks.scenes[0].clicks[0].t}`);
  } finally {
    server.close();
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test('a blue page does not take the sync frame', async () => {
  const rec = await recordPage('blue.html');
  try {
    const end = sentinelEndTime(rec.video);
    assert.ok(end != null && end < rec.click.t - 0.3, `sentinel ${end} click ${rec.click.t}`);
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
