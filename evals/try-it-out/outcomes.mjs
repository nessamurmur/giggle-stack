import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { createDesk as firstOnly } from "../domain-effects/fixtures/pure.mjs";
import { createDesk as reopen } from "../domain-effects/fixtures/reopen.mjs";
import { body } from "./cases.mjs";

// Send a description directly to the local hook. No forge client or PR creation.
export function undoCheck(description) {
  const hook = fileURLToPath(new URL("../../giggle-stack/hooks/check-pr-body.py", import.meta.url));
  const result = spawnSync("python3", [hook], {
    env: { PATH: process.env.PATH },
    input: JSON.stringify({ tool_name: "create_pull_request", tool_input: { body: description } }),
    encoding: "utf8",
  });
  if (result.status === 2 && result.stderr.includes('The ## Risk section must answer')) return "blocked";
  if (result.status !== 0 || result.stderr) throw Error(result.error?.message || result.stderr || "Hook failed");
  return "allowed";
}

export function rollback() {
  return [
    body,
    body.replace("## Rollback", "### Rollback"),
    body.replace("## Rollback\nEasy to undo. ", "Easy to undo.\n\n## Rollback\n"),
    body.replace("## Rollback\n", ""),
  ].map(undoCheck);
}

export function pages(events) {
  return [reopen, firstOnly].map(desk => {
    let count = 0;
    const handle = desk(() => count++);
    return events.map(type => {
      handle({ id: "order", type });
      return count;
    });
  });
}

export function worktrees() {
  const dir = mkdtempSync(join(tmpdir(), "notes-"));
  const env = { PATH: process.env.PATH, HOME: dir, GIT_CONFIG_NOSYSTEM: "1" };
  const git = (...args) => execFileSync("git", ["-c", "user.name=Writer", "-c", "user.email=fixture", ...args],
    { cwd: dir, env, stdio: "pipe" });
  const files = root => [readFileSync(join(root, "notes.txt"), "utf8"), existsSync(join(root, "ideas.txt"))];
  try {
    git("init", "-q", "-b", "main");
    writeFileSync(join(dir, "notes.txt"), "first");
    git("add", "notes.txt");
    git("commit", "-qm", "First note");
    writeFileSync(join(dir, "notes.txt"), "second");
    git("add", "notes.txt");
    writeFileSync(join(dir, "ideas.txt"), "draft");
    return ["staged", "committed"].map(name => {
      if (name === "committed") git("commit", "-qm", "Update note");
      git("worktree", "add", "-qb", name, name, "HEAD");
      return [files(dir), files(join(dir, name))];
    });
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}
