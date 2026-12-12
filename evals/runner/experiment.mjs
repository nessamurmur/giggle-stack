import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { resolve } from "node:path";
import { decide } from "../quota.mjs";
import { toList } from "./build/dev/javascript/prelude.mjs";
import * as core from "./build/dev/javascript/giggle_eval/giggle_eval.mjs";

const read = path => readFileSync(path, "utf8");
const sha = text => createHash("sha256").update(text).digest("hex");

export function prompts(comparison) {
  const prereg = read("evals/domain-effects/PREREG.md");
  const request = prereg.match(/^> (A pickup desk .+)$/m)?.[1];
  if (!request) throw Error("Missing pickup desk request");
  const draft = read("evals/domain-effects/rule.md").trim();
  if (!draft) throw Error("Missing draft advice");
  const advice = { default: "", draft };
  const pin = JSON.parse(read(".claude-plugin/marketplace.json")).plugins.find(p => p.name === "pstack").source.sha;
  if (core.pair(comparison).includes("pstack")) {
    const repo = process.env.PSTACK_REPO || (existsSync(".pstack") ? ".pstack" :
      resolve(homedir(), ".local/share/cursor-plugins"));
    advice.pstack = ["model-the-domain", "boundary-discipline"].map(name => {
      const path = `pstack/skills/principle-${name}/SKILL.md`;
      const raw = execFileSync("git", ["-C", repo, "show", pin + ":" + path], { encoding: "utf8" });
      const body = raw.match(/^---\n[\s\S]*?\n---\n([\s\S]+)$/)?.[1].trim();
      if (!body) throw Error("Missing upstream advice for " + name);
      return body;
    }).join("\n\n");
  }
  const requests = {}, digests = {};
  for (const arm of core.pair(comparison)) {
    requests[arm] = core.prompt(request, advice[arm]);
    digests[arm] = sha(requests[arm]);
  }
  return {
    requests,
    versions: { pstack: pin, draft: sha(draft), prereg: sha(prereg),
      checker: sha(read("evals/domain-effects/check.mjs")), prompts: digests },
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
    observations.push(result.behavior === "pass" ? new core.Passed()
      : result.behavior === "fail" ? new core.Failed() : new core.Unavailable());
  }
}

export function pagingHistory(records) {
  const previous = new Map();
  return records.map(record => {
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
