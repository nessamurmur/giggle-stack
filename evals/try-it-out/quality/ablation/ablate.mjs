// try-it-out ablation. Authors build an explainer under one skill arm; readers explore it and answer
// transfer questions scored against the scenario's real code.
//   node ablate.mjs select <out> <scenario>            none-readers pick the questions priors get wrong
//   node ablate.mjs grid <out> [reps] [arms] [scenarios] authors, checker and readers for each cell (resumable)
//   node ablate.mjs report <out>
// Env: BUDGET (USD, default 170), PARALLEL (default 6), AUTHOR_MODEL (opus), READER_MODEL (sonnet), READERS (3).
import { spawn } from "node:child_process";
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { arms as armTexts } from "./arms.mjs";
import { check } from "../check.mjs";

const here = new URL(".", import.meta.url).pathname;
const view = resolve(here, "../pilot/view.mjs");
const BUDGET = Number(process.env.BUDGET || 170);
const READERS = Number(process.env.READERS || 3);
const AUTHOR = process.env.AUTHOR_MODEL || "opus", READER = process.env.READER_MODEL || "sonnet";
const read = f => readFileSync(f, "utf8");
const json = f => JSON.parse(read(f));
const norm = s => String(s ?? "").toLowerCase().replace(/\s+/g, "");
const scen = name => {
  const d = resolve(here, "scenarios", name);
  return { d, request: read(d + "/request.md").trim(), frame: read(d + "/frame.txt").trim(), format: read(d + "/format.txt").trim() };
};

let spent = 0, limited = false;
function claude(args, cwd, label) {
  if (spent > BUDGET || limited) return Promise.resolve({ error: limited ? "usage limit" : "budget" });
  return new Promise(done => {
    const p = spawn("claude", ["-p", "--output-format", "json", "--setting-sources", "project,local", "--strict-mcp-config", ...args],
      { cwd, stdio: ["ignore", "pipe", "pipe"] });
    let o = "", e = "";
    p.stdout.on("data", d => (o += d)); p.stderr.on("data", d => (e += d));
    const t = setTimeout(() => p.kill("SIGKILL"), 1500000);
    p.on("close", code => {
      clearTimeout(t);
      let r; try { r = JSON.parse(o); } catch { r = { error: `${label} exit ${code}: ${e.slice(0, 200)} ${o.slice(0, 200)}` }; }
      spent += r.total_cost_usd || 0;
      if (/hit your .*limit|out of usage credits/i.test(r.result || r.error || "")) { limited = true; r = { error: "usage limit" }; }
      done(r);
    });
  });
}

function ask(s, questions) {
  return `${s.frame} Without the explanation, answer each question below. ${s.format}\n\n` +
    questions.map((q, i) => `### q${i + 1}\n\n${q.input}`).join("\n\n") +
    "\n\nIf you aren't sure, give your best guess: every question needs an answer. Reply with only a JSON object mapping each id (q1, q2, ...) to your answer.";
}
// A reader's value matches when its text or its JSON form equals the answer: 8, "8" and ["a"] all compare as written.
const same = (v, answer) => v !== undefined && [typeof v === "string" ? v : JSON.stringify(v), JSON.stringify(v)].some(x => norm(x) === norm(answer));
export const parse = raw => {
  const text = ((raw || "").match(/\{[\s\S]*\}/) || ["{}"])[0];
  try { return JSON.parse(text); } catch {}
  try { return JSON.parse(text.replace(/:\s*(missing|giveup|ok|passes|blocked)\b/g, ': "$1"')); } catch { return {}; }
};
// Scored against the questions the reader was asked (asked), counting only those in the scored set.
export const score = (asked, raw, scored = asked) => {
  const a = parse(raw), keep = new Set(scored.map(q => q.id));
  const per = Object.fromEntries(asked.map((q, i) => [q.id, same(a["q" + (i + 1)], q.answer)]).filter(([id]) => keep.has(id)));
  return { per, score: Object.values(per).filter(Boolean).length, of: Object.keys(per).length };
};

// One reader: explore the widget (or nothing), then answer without it.
async function reader(s, questions, dir, widget) {
  mkdirSync(dir, { recursive: true });
  let session = [], first = null;
  if (widget) {
    cpSync(widget, dir + "/example.html");
    const cmd = `node ${view} ${dir}/example.html`;
    first = await claude(["--model", READER, "--tools", "Bash", "--allowedTools", `Bash(node ${view}:*)`, "--max-turns", "16",
      `${s.frame} A teammate built an interactive example to explain how it behaves. You can only see and use it through this command:\n\n    ${cmd} [action...]\n\n` +
      "With no actions it prints the example's visible text and its numbered controls. Each run replays from the start: `3` presses control 3, and `4=some text` types into control 4 (write \\n for a new line). Actions run in order, so to press 1 and then 2, add `1 2`.\n\n" +
      "Use the example to work out how it behaves. Run at most 12 commands and read no other files. Then reply with your understanding of the rules in under 120 words."], dir, "reader");
    if (!first.session_id) return { error: first.error || "no session" };
    session = ["--resume", first.session_id];
  }
  const second = await claude(["--model", READER, ...session, "--tools", "", "--max-turns", "1", ask(s, questions)], dir, "answer");
  return { ...score(questions, second.result), summary: first?.result, turns: first?.num_turns ?? 0,
    cost: (first?.total_cost_usd || 0) + (second.total_cost_usd || 0), raw: second.result };
}

async function select(out, name) {
  const s = scen(name), cands = json(s.d + "/candidates.json");
  const runs = await Promise.all(Array.from({ length: 3 }, (_, k) => reader(s, cands, `${out}/select/${name}/${k}`)));
  const misses = Object.fromEntries(cands.map(q => [q.id, runs.filter(r => r.per && !r.per[q.id]).length]));
  const keep = cands.filter(q => misses[q.id] >= 2);
  writeFileSync(`${s.d}/questions.json`, JSON.stringify(keep, null, 1));
  mkdirSync(`${out}/select`, { recursive: true });
  writeFileSync(`${out}/select/${name}.json`, JSON.stringify(runs, null, 1));
  console.log(name, "none-reader scores", runs.map(r => `${r.score}/${r.of}`).join(" "), "→ kept", keep.length, "of", cands.length,
    "\n", cands.map(q => `${q.id}:${misses[q.id]}`).join(" "), `\n$${spent.toFixed(2)}`);
}

const NOTE = "\n\nThis run has no chat widget tool and no artifact publishing. Save the example as one self-contained HTML file named widget.html in this folder (no network access when it runs). The reader will see it inline in chat, 320 to 680 pixels wide, with your reply.";

async function cell(out, name, arm, rep) {
  const dir = `${out}/cells/${name}/${arm}/${rep}`, rec = dir + "/cell.json";
  if (existsSync(rec)) return json(rec);
  const s = scen(name), work = dir + "/work";
  mkdirSync(work + "/.claude/skills/try-it-out", { recursive: true });
  cpSync(s.d + "/code", work, { recursive: true });
  writeFileSync(work + "/.claude/skills/try-it-out/SKILL.md", armTexts()[arm]);
  const a = await claude(["--model", AUTHOR, "--max-turns", "40", "--allowedTools", "Read Write Edit Bash Glob Grep Skill",
    "--disallowedTools", "Artifact ArtifactComments ArtifactData WebFetch WebSearch", "--", `/try-it-out ${s.request}${NOTE}`], work, "author");
  const out1 = { name, arm, rep, author: { cost: a.total_cost_usd, turns: a.num_turns, reply: a.result, error: a.error } };
  const widget = work + "/widget.html";
  if (!existsSync(widget)) { out1.error = a.error || "no widget.html"; if (!limited) writeFileSync(rec, JSON.stringify(out1, null, 1)); return out1; }
  out1.check = await check(read(widget)).catch(e => ({ error: String(e) }));
  const questions = json(s.d + "/questions.json");
  out1.readers = await Promise.all(Array.from({ length: READERS }, (_, k) => reader(s, questions, `${dir}/reader-${k}`, widget)));
  out1.cost = (a.total_cost_usd || 0) + out1.readers.reduce((x, r) => x + (r.cost || 0), 0);
  if (spent <= BUDGET && !limited) writeFileSync(rec, JSON.stringify(out1, null, 1));
  return out1;
}

async function grid(out, reps = 3, armList, scenList) {
  const arms = armList ? armList.split(",") : Object.keys(armTexts());
  const scens = scenList ? scenList.split(",") : readdirSync(resolve(here, "scenarios")).filter(n => existsSync(resolve(here, "scenarios", n, "questions.json")));
  const jobs = [];
  for (let r = 1; r <= reps; r++) for (const n of scens) for (const a of arms) jobs.push([n, a, r]);
  let done = 0;
  await Promise.all(Array.from({ length: Number(process.env.PARALLEL || 6) }, async () => {
    while (jobs.length && spent <= BUDGET && !limited) {
      const [n, a, r] = jobs.shift();
      const c = await cell(out, n, a, r);
      console.log(`${++done} ${n} ${a} #${r} ` + (c.error || c.readers?.map(x => x.error || `${x.score}/${x.of}`).join(" ")) + ` $${(c.cost || 0).toFixed(2)} total $${spent.toFixed(2)}`);
    }
  }));
  if (limited) console.log(`Stopped at a usage limit with ${jobs.length} cells left; rerun the same command to resume.`);
  if (spent > BUDGET) console.log(`Stopped at the $${BUDGET} budget with ${jobs.length} cells left.`);
}

// The questions a scenario is scored on: those at least two of three no-explanation readers miss, rescored with
// the current scorer from the saved select runs. Hook keeps all candidates (its hard set had one answer only).
function scoredSet(out, name) {
  const s = scen(name), asked = json(s.d + "/questions.json");
  const sel = `${out}/select/${name}.json`;
  if (name === "hook" || !existsSync(sel)) return { asked, scored: asked, none: null };
  const cands = json(s.d + "/candidates.json"), runs = json(sel).map(r => score(cands, r.raw));
  const hard = new Set(cands.filter(q => runs.filter(r => !r.per[q.id]).length >= 2).map(q => q.id));
  const scored = asked.filter(q => hard.has(q.id));
  const none = runs.map(r => scored.filter(q => r.per[q.id]).length / scored.length);
  return { asked, scored, none };
}

function report(out) {
  const sets = {};
  for (const n of readdirSync(`${out}/cells`)) sets[n] = scoredSet(out, n);
  for (const [n, x] of Object.entries(sets)) console.log(`${n}: scored on ${x.scored.length} of ${x.asked.length} asked` + (x.none ? `, no-explanation readers ${x.none.map(v => (100 * v).toFixed(0) + "%").join(" ")}` : ""));
  const rows = [];
  for (const n of readdirSync(`${out}/cells`)) for (const a of readdirSync(`${out}/cells/${n}`)) for (const r of readdirSync(`${out}/cells/${n}/${a}`)) {
    const f = `${out}/cells/${n}/${a}/${r}/cell.json`; if (existsSync(f)) rows.push(json(f));
  }
  const by = {};
  for (const c of rows) {
    const b = (by[c.arm] ??= { cells: 0, missing: 0, acc: [], by: {}, fails: 0, cost: 0, turns: [] });
    b.cells++; b.cost += c.cost || c.author.cost || 0; b.turns.push(c.author.turns || 0);
    if (c.error) { b.missing++; continue; }
    for (const r of c.readers) if (!r.error) { const x = score(sets[c.name].asked, r.raw, sets[c.name].scored); b.acc.push(x.score / x.of); (b.by[c.name] ??= []).push(x.score / x.of); }
    if (c.check && Object.values(c.check).some(v => v.status === "fail")) b.fails++;
  }
  const mean = a => a.reduce((x, y) => x + y, 0) / (a.length || 1);
  const scens = Object.keys(sets);
  console.log("arm         cells  no-widget  transfer  " + scens.map(n => n.slice(0, 7).padStart(8)).join("") + "  readers  checker-fails  $/cell  turns");
  for (const [a, b] of Object.entries(by).sort((x, y) => mean(y[1].acc) - mean(x[1].acc)))
    console.log(a.padEnd(11), String(b.cells).padStart(5), String(b.missing).padStart(10), (100 * mean(b.acc)).toFixed(1).padStart(8) + "%", scens.map(n => ((100 * mean(b.by[n] || [])).toFixed(0) + "%").padStart(8)).join(""),
      String(b.acc.length).padStart(8), String(b.fails).padStart(14), (b.cost / b.cells).toFixed(2).padStart(7), mean(b.turns).toFixed(1).padStart(12));
}

const [cmd, out, ...rest] = process.argv.slice(2);
if (import.meta.url !== `file://${process.argv[1]}`) {}
else if (cmd === "select") await select(out, rest[0]);
else if (cmd === "grid") await grid(out, Number(rest[0] || 3), rest[1], rest[2]);
else if (cmd === "report") report(out);
else console.error("usage: node ablate.mjs select|grid|report <out> ...");
