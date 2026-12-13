// Explicit, one-session client. Replaying the archive never calls this file.
import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { copyFileSync, cpSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { decide } from "../quota.mjs";
import { disposable, limits, receipt } from "../runner/codex.mjs";
import { cases, controls, conversation, cues, fresh, handoffs, leads, openings, variants } from "./cases.mjs";

const model = "gpt-6.3-astra";
const read = file => readFileSync(file, "utf8");
const sha = s => createHash("sha256").update(s).digest("hex");
const base = "giggle-stack/skills";
const common = "You work for the operator who requested this run. Work alone. Leave project files unchanged.";
const worker = common + " For a walkthrough or diagram, follow the walk-me-through skill. Save any chat artifacts in the working directory.";
const neutral = common + " Save any chat artifacts in the working directory.";

export function packet([name, cue, variant = "current", ...extra]) {
  const control = Object.hasOwn(controls, variant);
  const discover = ["discover", "stock"].includes(variant);
  const choices = name === "opening" ? openings : name === "panel" ? variants : { ...variants, ...openings, ...leads };
  if (extra.length || !(Object.hasOwn(choices, variant) || (name === "panel" && control) ||
      (discover && ["sheet", "hook"].includes(name) && ["example", "adjective"].includes(cue)))) {
    throw Error("Unknown arguments");
  }
  const advice = [read(base + "/try-it-out/SKILL.md").trimEnd(), choices[variant]].filter(Boolean).join("\n\n") + "\n";
  if (["panel", "opening"].includes(name) && ["1", "2", "3"].includes(cue)) {
    const body = control ? controls[variant] : advice.replace(/^---\n.*?\n---\n/s, "");
    return { prompts: [handoffs(Number(cue) - 1, name === "opening" ? fresh : undefined)], guide: common + "\n\n" + body };
  }
  if (control || !Object.hasOwn(cases, name) || !Object.hasOwn(cues, cue) ||
      (cue === "action" && !cases[name].action) || (["game", "motion"].includes(cue) && name !== "pickup")) {
    throw Error("Expected a case and cue or panel 1..3");
  }
  return { prompts: conversation(name, cue), guide: discover ? neutral : worker, advice: variant === "stock" ? undefined : advice };
}

function prepare(box, { guide, advice }) {
  writeFileSync(box.work + "/worker.md", guide);
  if (!advice) return;
  for (const name of ["walk-me-through", "principle-leave-your-pair-more-capable", "make-verification-video"]) {
    mkdirSync(resolve(box.skills, name), { recursive: true });
    copyFileSync(`${base}/${name}/SKILL.md`, resolve(box.skills, name, "SKILL.md"));
  }
  mkdirSync(resolve(box.skills, "try-it-out"));
  writeFileSync(resolve(box.skills, "try-it-out/SKILL.md"), advice);
}

function turn(box, prompt, previous) {
  const args = ["exec", ...(previous ? ["resume"] : []), "--json", "--skip-git-repo-check",
    ...(previous ? [previous] : []), "-"];
  const proc = spawnSync("bwrap", [...box.args, ...args], {
    input: prompt, encoding: "utf8", timeout: 180000, killSignal: "SIGKILL", maxBuffer: 4 * 1024 * 1024,
  });
  const { complete, items, usage } = receipt(proc);
  const id = JSON.parse(proc.stdout.split("\n")[0] || "{}").thread_id;
  const answer = items.findLast(i => i.type === "agent_message" && i.phase === "final_answer")?.text;
  return { id, complete: complete && !!answer && !!id, items, usage, answer, exit: proc.status, signal: proc.signal };
}

async function drive(argv) {
  const live = argv[0] === "--run";
  const spec = live ? argv.slice(1) : argv;
  const input = packet(spec);
  const render = input.prompts.length === 2;
  if (render && !process.env.VISUALIZE_DIR) throw Error("Set VISUALIZE_DIR to the installed visualize skill folder");
  const visualize = render ? resolve(process.env.VISUALIZE_DIR) : undefined;
  const record = { spec, model, client: execFileSync("/usr/bin/codex", ["--version"], { encoding: "utf8" }).trim(),
    input: sha(JSON.stringify(input)), renderer: visualize && sha(read(resolve(visualize, "SKILL.md"))),
    readings: [], turns: [] };
  const box = disposable(model, { visualize });
  let dir;
  try {
    prepare(box, input);
    for (const prompt of input.prompts) {
      record.readings.push(await limits(model));
      const gate = decide(record.readings);
      if (!gate.startsWith("eligible:")) throw Error(gate);
      if (!live) {
        console.log(record.input, gate, "Dry run. No model session started.");
        return;
      }
      if (!dir) {
        const parent = resolve(process.env.XDG_STATE_HOME || homedir() + "/.local/state", "giggle-stack/try-it-out");
        mkdirSync(parent, { recursive: true, mode: 0o700 });
        dir = mkdtempSync(parent + "/run-");
        console.log(dir);
      }
      writeFileSync(dir + "/record.json", JSON.stringify(record));
      const previous = record.turns[0]?.id;
      const result = turn(box, prompt, previous);
      record.turns.push(result);
      if (!result.complete) throw Error("Incomplete turn");
      if (previous && result.id !== previous) throw Error("Follow-up lost its thread");
      const file = box.work + "/worker.md";
      if (!lstatSync(file).isFile() || read(file) !== input.guide) throw Error("Changed worker guide");
      if (record.turns.length === 1 && readdirSync(box.work).length !== 1) throw Error("Unexpected file");
    }
    record.readings.push(await limits(model));
    if (decide(record.readings, { closing: true }) !== "recorded") throw Error("Closing reading unavailable");
    record.finished = true;
  } finally {
    try {
      if (dir) {
        writeFileSync(dir + "/record.json", JSON.stringify(record));
        cpSync(box.work, dir + "/files", { recursive: true, filter(path) {
          const stat = lstatSync(path);
          return stat.isDirectory() || stat.isFile();
        }});
      }
    } finally { box.clean(); }
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) await drive(process.argv.slice(2));
