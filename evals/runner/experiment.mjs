import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { resolve } from "node:path";
import { decide } from "../quota.mjs";
import { question, source } from "../collaboration/desk.mjs";
import { toList } from "./build/dev/javascript/prelude.mjs";
import * as core from "./build/dev/javascript/giggle_eval/giggle_eval.mjs";

const read = path => readFileSync(path, "utf8");
const sha = text => createHash("sha256").update(text).digest("hex");

function body(markdown, name) {
  const content = markdown.match(/^---\n[\s\S]*?\n---\n([\s\S]+)$/)?.[1].trim();
  if (!content) throw Error("Missing advice for " + name);
  return content;
}

export function prompts(comparison, experiment = "domain-effects") {
  const collaboration = experiment === "collaboration";
  const prereg = read(`evals/${experiment}/PREREG.md`);
  const request = collaboration
    ? question + " Work alone, use the supplied desk.mjs and leave the files unchanged."
    : prereg.match(/^> (A pickup desk .+)$/m)?.[1];
  if (!request) throw Error("Missing pickup desk request");
  const draft = collaboration
    ? ["principle-leave-your-pair-more-capable", "walk-me-through"].map(name =>
        body(read(`giggle-stack/skills/${name}/SKILL.md`), name)).join("\n\n")
    : read("evals/domain-effects/rule.md").trim();
  if (!draft) throw Error("Missing draft advice");
  const advice = { default: "", draft };
  const pin = JSON.parse(read(".claude-plugin/marketplace.json")).plugins.find(p => p.name === "pstack").source.sha;
  if (core.pair(comparison).includes("pstack")) {
    const repo = process.env.PSTACK_REPO || (existsSync(".pstack") ? ".pstack" :
      resolve(homedir(), ".local/share/cursor-plugins"));
    const skills = collaboration ? ["teach", "how", "why", "unslop"]
      : ["principle-model-the-domain", "principle-boundary-discipline"];
    advice.pstack = skills.map(name => {
      const path = `pstack/skills/${name}/SKILL.md`;
      const raw = execFileSync("git", ["-C", repo, "show", pin + ":" + path], { encoding: "utf8" });
      return body(raw, name);
    }).join("\n\n");
  }
  const requests = {}, digests = {};
  for (const arm of core.pair(comparison)) {
    requests[arm] = core.prompt(request, advice[arm]);
    digests[arm] = sha(requests[arm]);
  }
  return {
    requests, starter: collaboration ? source : undefined,
    versions: { pstack: pin, draft: sha(draft), prereg: sha(prereg),
      source: collaboration ? sha(source) : undefined,
      checker: sha(read(collaboration ? "evals/collaboration/desk.mjs" : "evals/domain-effects/check.mjs")),
      prompts: digests },
  };
}

export async function compare(command, { limits, candidate }) {
  const observations = [], readings = [], results = [];
  while (true) {
    let allowance;
    try {
      readings.push(await limits(command.model) ?? null);
      allowance = decide(readings);
    } catch (err) {
      readings.push(null);
      allowance = "skip: " + err.message;
    }
    const action = core.next(command.comparison, toList(observations), allowance);
    if (action instanceof core.Stop) {
      return { status: action.status, reason: action.reason, readings, results };
    }
    if (command.dry_run) return { status: "ready", reason: allowance, readings, results };
    const result = await candidate(action.arm);
    results.push({ arm: action.arm, ...result });
    switch (result.behavior) {
      case "pass": observations.push(new core.Passed()); break;
      case "fail": observations.push(new core.Failed()); break;
      case "submitted": observations.push(new core.Submitted()); break;
      default: observations.push(new core.Unavailable());
    }
  }
}

export function pagingHistory(records) {
  const previous = new Map();
  return records.map(record => {
    if (record.experiment === "collaboration") return record;
    const results = record.results.map(result => {
      const { model, client, node, versions } = record;
      const key = [model, client, node, versions.prompts[result.arm], versions.checker].join("/");
      const regression = result.behavior === "fail" && previous.get(key) === "pass";
      if (record.status === "review") previous.set(key, result.behavior);
      return { ...result, regression };
    });
    return { ...record, results };
  });
}
