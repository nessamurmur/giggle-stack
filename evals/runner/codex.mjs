import { spawn, spawnSync } from "node:child_process";
import { copyFileSync, cpSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { resolve } from "node:path";
import { createInterface } from "node:readline";

const home = "/home/runner";
const auth = `${home}/.codex/auth.json`;
const codex = "/usr/bin/codex";

const sharedSandboxArgs = [
  "--die-with-parent", "--unshare-pid", "--unshare-ipc", "--unshare-uts",
  "--new-session", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
  "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
  "--ro-bind-try", "/lib64", "/lib64", "--symlink", "usr/bin", "/bin",
  "--clearenv", "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "LANG", "C.UTF-8",
];

function invoke(args, input, timeout = 10000) {
  return spawnSync("bwrap", args, {
    encoding: "utf8", input, timeout, killSignal: "SIGKILL", maxBuffer: 4 * 1024 * 1024,
  });
}

function grade(work) {
  const result = invoke([...sharedSandboxArgs, "--unshare-net", "--ro-bind", work, "/work",
    "--ro-bind", resolve("evals/domain-effects/check.mjs"), "/check.mjs",
    "--chdir", "/work", "--", "node", "/check.mjs", "/work/desk.mjs"]);
  const passed = result.status === 0 && result.stdout.trim() === "1296 traces passed, paging checked after every event";
  const unavailable = result.error || result.signal || result.stderr?.startsWith("bwrap:");
  return {
    behavior: unavailable ? "unknown" : passed ? "pass" : "fail",
    evidence: (result.error?.message ?? (result.stderr || result.stdout)).trim().slice(0, 2000),
  };
}

export function disposable(model, { visualize } = {}) {
  const root = mkdtempSync(resolve(tmpdir(), "giggle-"));
  const work = `${root}/desk`;
  mkdirSync(work);
  mkdirSync(`${root}/home/.codex`, { recursive: true });
  writeFileSync(`${root}/home/.codex/config.toml`, `approval_policy = "never"
default_permissions = "local"
web_search = "disabled"
model = "${model}"
model_reasoning_effort = "low"
[permissions.local]
extends = ":workspace"
[permissions.local.filesystem]
"${auth}" = "deny"
[features]
apps = false
plugins = false
memories = false
[agents]
enabled = false
[projects."/work/desk"]
trust_level = "trusted"
`);
  const args = [...sharedSandboxArgs,
    ...["ssl", "ca-certificates", "resolv.conf"].flatMap(file => ["--ro-bind-try", "/etc/" + file, "/etc/" + file]),
    "--bind", `${root}/home`, home, "--ro-bind", resolve(homedir(), ".codex/auth.json"), auth,
    ...(visualize ? ["--ro-bind", visualize, home + "/.codex/skills/visualize"] : []),
    "--bind", work, "/work/desk", "--chdir", "/work/desk",
    "--setenv", "HOME", home, "--setenv", "CODEX_HOME", home + "/.codex",
    "--setenv", "USER", "runner", "--setenv", "SHELL", "/bin/bash", "--", codex,
  ];
  return { args, work, skills: `${root}/home/.codex/skills`, clean: () => rmSync(root, { recursive: true, force: true }) };
}

function sanitize({ ordinaryUsageAllowed, rateLimitsByLimitId, rateLimits }) {
  const { limitId, spendControlReached, rateLimitReachedType, credits, primary, secondary } =
    rateLimitsByLimitId?.codex ?? rateLimits;
  const window = w => w && ({
    usedPercent: w.usedPercent, windowDurationMins: w.windowDurationMins, resetsAt: w.resetsAt,
  });
  return { ordinaryUsageAllowed, rateLimits: {
    limitId, spendControlReached, rateLimitReachedType, credits: { hasCredits: credits?.hasCredits },
    primary: window(primary), secondary: window(secondary),
  } };
}

async function usage(args) {
  const child = spawn("bwrap", [...args, "app-server"], {
    stdio: ["pipe", "pipe", "ignore"], timeout: 15000, killSignal: "SIGKILL",
  });
  const lines = createInterface({ input: child.stdout });
  const send = message => child.stdin.write(JSON.stringify(message) + "\n");
  child.stdin.on("error", () => lines.close());
  try {
    send({ id: 1, method: "initialize", params: { clientInfo: { name: "usage", version: "1.0.0" } } });
    for await (const line of lines) {
      const { id, result, error } = JSON.parse(line);
      if (error) break;
      if (id === 1) {
        send({ method: "initialized", params: {} });
        send({ id: 2, method: "account/read", params: { refreshToken: false } });
      }
      if (id === 2) {
        if (result?.account?.type !== "chatgpt") break;
        send({ id: 3, method: "account/rateLimits/read", params: {} });
      }
      if (id === 3) return sanitize(result);
    }
    throw Error("No ChatGPT subscription reading");
  } finally {
    child.kill("SIGKILL");
  }
}

export async function limits(model) {
  const { args, clean } = disposable(model);
  try {
    const login = invoke([...args, "login", "status"]);
    if (login.status || login.stderr?.trim() !== "Logged in using ChatGPT") {
      throw Error("ChatGPT login unavailable in the isolated client");
    }
    const probe = invoke([...args, "sandbox", "--", "node", "-e", `
      const fs = require("node:fs");
      const cred = process.env.CODEX_HOME + "/auth.json";
      if (fs.statSync(cred, {throwIfNoEntry: false})?.size) process.exit(1);
      if (fs.readdirSync(".", {recursive: true, withFileTypes: true}).some(f => f.isFile())) process.exit(1);
      require("node:net").createServer().on("error", err => {
        process.exit(err.code === "EPERM" ? 0 : 1);
      }).listen(0, () => process.exit(1));
    `]);
    if (probe.status !== 0) throw Error("Candidate isolation check failed");
    return await usage(args);
  } finally {
    clean();
  }
}

export function checkGrader() {
  const dir = mkdtempSync(resolve(tmpdir(), "grader-"));
  try {
    for (const fixture of ["pure", "reopen"]) {
      copyFileSync(`evals/domain-effects/fixtures/${fixture}.mjs`, dir + "/desk.mjs");
      const { behavior, evidence } = grade(dir);
      if (fixture === "pure" ? behavior !== "pass" : !/ERR_ASSERTION.*placed.*ready.*placed.*ready/.test(evidence)) {
        throw Error("Isolated grader check failed for " + fixture);
      }
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

export function receipt(proc) {
  const events = (proc.stdout || "").split("\n").filter(Boolean).map(line => JSON.parse(line));
  const usage = events.find(e => e.type === "turn.completed")?.usage;
  const items = events.filter(e => e.type === "item.completed").map(e => e.item);
  const complete = proc.status === 0 && Number.isInteger(usage?.input_tokens) &&
    Number.isInteger(usage?.output_tokens) && !items.some(i => i.type === "error") &&
    !events.some(e => e.type === "error" || e.type === "turn.failed") &&
    !/usage limit|rate limit/i.test(proc.stderr);
  return { complete, usage, items };
}

export function handoff(items, unchanged) {
  if (!unchanged) return null;
  return items.findLast(item => item.type === "agent_message" && item.phase === "final_answer")?.text?.trim() || null;
}

export function candidate(model, prompt, folder, starter) {
  const { args, work, clean } = disposable(model);
  const started = Date.now();
  try {
    if (starter !== undefined) writeFileSync(work + "/desk.mjs", starter);
    const proc = invoke([...args, "exec", "--skip-git-repo-check", "--json", "--ephemeral",
      "--color", "never", "-m", model, "-"], prompt, 120000);
    const elapsed_ms = Date.now() - started;
    const { complete, usage, items } = receipt(proc);
    mkdirSync(folder);
    writeFileSync(folder + "/trace.json", JSON.stringify(items, null, 2));
    cpSync(work, folder + "/source", {
      recursive: true,
      filter(path) {
        const stat = lstatSync(path);
        return stat.isDirectory() || stat.isFile();
      },
    });
    if (!complete) {
      return { elapsed_ms, usage, behavior: "unknown", evidence: proc.error?.message || "session incomplete or warning" };
    }
    const valid = lstatSync(work + "/desk.mjs", { throwIfNoEntry: false })?.isFile();
    if (starter !== undefined) {
      const answer = handoff(items, valid && readFileSync(work + "/desk.mjs", "utf8") === starter);
      if (!answer) return { elapsed_ms, usage, behavior: "unknown", evidence: "missing reply or changed source" };
      writeFileSync(folder + "/reply.md", answer + "\n");
      return { elapsed_ms, usage, behavior: "submitted", evidence: "reply.md" };
    }
    const result = valid ? grade(work) : { behavior: "fail", evidence: "missing desk.mjs" };
    return { elapsed_ms, usage, ...result };
  } finally {
    clean();
  }
}
