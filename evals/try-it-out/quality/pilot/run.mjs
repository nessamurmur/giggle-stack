// Pilot: can transfer questions tell a weak explainer from a good one? Reader agents explore, then answer
// questions about new PR bodies without the explainer. Usage: node run.mjs <outdir> [readers per condition]
import { spawn } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

const here = new URL(".", import.meta.url).pathname;
const [out, n = "3"] = process.argv.slice(2);
const MODEL = process.env.READER_MODEL || "sonnet";
const view = resolve(here, "view.mjs");
// PILOT_SET=mutant uses a counterfactual hook whose rules a reader cannot guess from priors.
const SET = process.env.PILOT_SET ? "-" + process.env.PILOT_SET : "";
const questions = JSON.parse(readFileSync(here + `questions${SET}.json`, "utf8"));
const frame = "giggle-stack has a hook that checks a pull request's description (its body) before the PR is created, and blocks some bodies.";
const ask = frame + " Now, without the explanation, decide for each body below whether the hook lets it through.\n\n" +
  questions.map(q => `### ${q.id}\n\n~~~~text\n${q.body}\n~~~~`).join("\n\n") +
  '\n\nReply with only a JSON object mapping each id to "passes" or "blocked".';

const explore = {
  none: () => null,
  static: () => ({ prompt: frame + " A teammate wrote this explanation:\n\n" + readFileSync(here + `static${SET}.md`, "utf8") +
    "\n\nRead it, then reply with your understanding of the rule in under 100 words.", tools: [] }),
  ...Object.fromEntries(["weak", "good"].map(k => [k, dir => {
    copyFileSync(here + k + (k === "good" ? SET : "") + ".html", dir + "/example.html");
    const cmd = `node ${view} ${dir}/example.html`;
    return { tools: ["--tools", "Bash", "--allowedTools", `Bash(node ${view}:*)`], prompt: frame +
      ` A teammate built an interactive example to explain when the hook blocks a body. You can only see and use it through this command:\n\n    ${cmd} [action...]\n\n` +
      "With no actions it prints the example's visible text and its numbered controls. Each run replays from the start: `3` presses control 3, and `4=some text` types into control 4 (write \\n for a new line). Actions run in order, so to press 1 and then 2, add `1 2`.\n\n" +
      "Use the example to work out the rule. Run at most 12 commands and read no other files. Then reply with your understanding of the rule in under 100 words." };
  }])),
};

function claude(args, cwd) {
  return new Promise(done => {
    const p = spawn("claude", ["-p", "--model", MODEL, "--output-format", "json", "--setting-sources", "project,local", "--strict-mcp-config", ...args], { cwd, stdio: ["ignore", "pipe", "pipe"] });
    let o = "", e = "";
    p.stdout.on("data", d => (o += d)); p.stderr.on("data", d => (e += d));
    const t = setTimeout(() => p.kill("SIGKILL"), 600000);
    p.on("close", code => { clearTimeout(t); try { done(JSON.parse(o)); } catch { done({ error: `exit ${code}: ${e.slice(0, 300)} ${o.slice(0, 300)}` }); } });
  });
}

async function reader(cond, k) {
  const dir = mkdtempSync(resolve(out, `${cond}-${k}-`));
  const ex = explore[cond](dir);
  let first = null, session = [];
  if (ex) {
    first = await claude([...(ex.tools.length ? ex.tools : ["--tools", ""]), "--max-turns", "16", ex.prompt], dir);
    if (!first.session_id) return { cond, k, error: first.error || "no session" };
    session = ["--resume", first.session_id];
  }
  const second = await claude([...session, "--tools", "", "--max-turns", "1", ask], dir);
  const json = (second.result || "").match(/\{[\s\S]*\}/);
  let answers = {};
  try { answers = JSON.parse(json[0]); } catch {}
  const per = Object.fromEntries(questions.map(q => [q.id, (answers[q.id] || "").toLowerCase() === q.answer]));
  const rec = { cond, k, model: MODEL, score: Object.values(per).filter(Boolean).length, per, summary: first?.result, turns: first?.num_turns, cost: (first?.total_cost_usd || 0) + (second.total_cost_usd || 0), raw: second.result };
  writeFileSync(dir + "/record.json", JSON.stringify(rec, null, 1));
  return rec;
}

mkdirSync(out, { recursive: true });
const jobs = [];
for (const cond of (process.env.CONDS || Object.keys(explore).join(",")).split(",")) for (let k = 1; k <= Number(n); k++) jobs.push([cond, k]);
const results = [];
const pool = Array.from({ length: Number(process.env.PARALLEL || 6) }, async () => {
  while (jobs.length) { const [c, k] = jobs.shift(); const r = await reader(c, k); results.push(r); console.log(JSON.stringify({ cond: r.cond, k: r.k, score: r.score, error: r.error, turns: r.turns, cost: r.cost?.toFixed?.(3) })); }
});
await Promise.all(pool);
writeFileSync(resolve(out, "results.json"), JSON.stringify(results, null, 1));
