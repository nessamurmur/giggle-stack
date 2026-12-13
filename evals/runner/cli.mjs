import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { randomInt } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { resolve } from "node:path";
import { toList } from "./build/dev/javascript/prelude.mjs";
import * as core from "./build/dev/javascript/giggle_eval/giggle_eval.mjs";
import { compare, pagingHistory, prompts } from "./experiment.mjs";
import { candidate, checkGrader, limits } from "./codex.mjs";
import { pilot, readReply, replayCollaboration } from "../collaboration/replay.mjs";
import { readOpening, replayTryItOut } from "../try-it-out/replay.mjs";

const help = `./eval check
./eval replay allocation-2026-12
./eval replay collaboration [--reply A | --reply B]
./eval replay try-it-out [--reply A | --reply B]
./eval report
./eval run <domain-effects | collaboration> --model astra [--reverse | --unaided] [--dry-run]

Only run can start subscription sessions. --dry-run checks access without starting any.`;
const state = resolve(process.env.XDG_STATE_HOME || resolve(homedir(), ".local/state"), "giggle-stack/evals");
const read = path => readFileSync(path, "utf8");
const saved = () => JSON.parse(read("evals/allocation-2026-12/result.json"));
const output = (file, ...args) => execFileSync(file, args, { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] }).trim();

function replay() {
  const { experiment, results } = saved();
  console.log("Rebuilding Money and checking the archived patches...");
  const actual = JSON.parse(output("evals/allocation-2026-12/replay.sh"));
  const expected = results.map(({ arm, passed, defect_failures, cases }) => ({ arm, passed, defect_failures, cases }));
  assert.deepEqual(actual, { experiment, results: expected });
  for (const row of actual.results) {
    console.log(`${row.arm.padEnd(12)} ${row.cases} cases passed. ${row.defect_failures} tests caught the wrong recipient.`);
  }
  console.log("Both suites passed the rename. Replay matches the saved results.");
}

function report() {
  const rows = ["ablation-2026-12/data", "pstack-baseline-2026-12/data", "pstack-baseline-2026-12/data-step3"]
    .flatMap(dir => read(`evals/${dir}/det.jsonl`).trim().split("\n").map(line => JSON.parse(line)));
  const total = i => rows.reduce((n, row) => n + row.probe[i], 0);
  console.log(`Hook archive    ${rows.filter(r => r.committed).length}/${rows.length} commits, ${total(0)}/${total(1)} probes passed`);
  const { results, model } = saved();
  console.log(`Elixir archive  ${model}, ${results.filter(r => r.passed).length}/${results.length} caught the seeded defect`);
  console.log(`Walkthroughs    ${pilot.model}, ${pilot.replies.length} anonymous replies. Use ./eval replay collaboration --reply A`);
  console.log("Interactions    Use ./eval replay try-it-out to check the controls and wording trials.");
  const runs = existsSync(state) ? readdirSync(state).sort() : [];
  if (!runs.length) console.log("Local runs      None recorded.");
  const history = runs.map(run => {
    const file = resolve(state, run, "result.json");
    if (!existsSync(file)) {
      return { started: run, model: "", status: "incomplete", reason: "no final record", results: [] };
    }
    return JSON.parse(read(file));
  });
  for (const record of pagingHistory(history)) {
    console.log(record.started, record.experiment ?? "", record.model, record.status, record.reason);
    for (const r of record.results.toSorted(byLabel)) {
      console.log(" ", r.label, r.regression ? "PAGING REGRESSION" : r.behavior, r.elapsed_ms == null ? "" : r.elapsed_ms + "ms");
    }
  }
}

const byLabel = (a, b) => a.label.localeCompare(b.label);

async function live(command) {
  const started = new Date().toISOString();
  const plan = core.pair(command.comparison);
  const metadata = { started, experiment: command.experiment, model: command.model, effort: "low", plan };
  let dir;
  if (!command.dry_run) {
    mkdirSync(state, { recursive: true, mode: 0o700 });
    dir = mkdtempSync(resolve(state, started + "-"));
    console.log("Local evidence", dir);
  }
  const labels = randomInt(2) ? ["A", "B"] : ["B", "A"];
  let record;
  try {
    const { requests, versions, starter } = prompts(command.comparison, command.experiment);
    metadata.versions = versions;
    metadata.revision = output("git", "rev-parse", "HEAD");
    metadata.client = output("/usr/bin/codex", "--version");
    metadata.node = output("/usr/bin/node", "--version");
    if (!starter) checkGrader();
    console.log(metadata.client, command.model, "low effort,", plan.join(" then "));
    record = await compare(command, {
      limits,
      candidate(arm) {
        const label = labels.shift();
        try {
          return { label, ...candidate(command.model, requests[arm], resolve(dir, label), starter) };
        } catch (err) {
          return { label, behavior: "unknown", evidence: err.message };
        }
      },
    });
  } catch (err) {
    record = { status: labels.length === 2 ? "skipped" : "incomplete", reason: err.message, readings: [], results: [] };
  }
  if (dir) writeFileSync(resolve(dir, "result.json"), JSON.stringify({ ...metadata, ...record }, null, 2) + "\n");
  if (record.readings.length) {
    console.log("Usage", record.readings.map(s => {
      const limit = s?.rateLimits;
      const windows = [limit?.primary, limit?.secondary].filter(Boolean);
      return windows.map(w => w.usedPercent + "% used").join(", ") || "unknown";
    }).join(" -> "));
  }
  for (const result of record.results.toSorted(byLabel)) {
    const lines = result.evidence.split("\n");
    const message = lines.find(line => line.includes("ERR_ASSERTION")) || lines[0];
    console.log(result.label, result.behavior, message.replace(/\p{Cc}/gu, ""));
  }
  if (command.dry_run) console.log("Dry run. No model sessions started.");
  console.log(record.status, record.reason.replace(/^(skip|eligible): /, ""));
  if (record.status === "skipped" || record.status === "incomplete") process.exitCode = 1;
}

const command = core.parse(toList(process.argv.slice(2)));
try {
  if (command instanceof core.Check) {
    execFileSync(process.execPath, ["--test", "--test-reporter=spec",
      "evals/runner/runner.test.mjs", "evals/collaboration/cases.test.mjs", "evals/try-it-out/cases.test.mjs"],
      { stdio: "inherit" });
  } else if (command instanceof core.Replay) replay();
  else if (command instanceof core.ReplayCollaboration) await replayCollaboration();
  else if (command instanceof core.ReplayTryItOut) replayTryItOut();
  else if (command instanceof core.ReadOpening) console.log(readOpening(command.label));
  else if (command instanceof core.ReadReply) console.log(readReply(command.label));
  else if (command instanceof core.Report) report();
  else if (command instanceof core.Run) await live(command);
  else {
    console.log(help);
    if (command instanceof core.Invalid) process.exitCode = 2;
  }
} catch (err) {
  console.error(err.message);
  process.exitCode = 1;
}
