---
name: verify-giggle-stack
description: Prove a giggle-stack change works the way a user meets it. Runs a real headless Claude Code session with only this checkout's plugin loaded, in a scratch git repo with a gh stub, and captures the skills it loaded, the PR body hook's verdicts, and what actually executed. Use before calling a change to a skill, hook, or plugin manifest done.
---

# verify-giggle-stack

giggle-stack is a plugin, so a user meets it inside an agent harness: its skills show up as slash commands, and its hook blocks `gh pr create` and `gh pr edit` calls whose body skips the pr-description headings. Unit tests feed the hook JSON by hand. This skill goes one layer up: a real Claude Code session loads the checkout's plugin, a real model makes the tool call, and the real hook decides.

The primary surface is Claude Code. OpenCode, Codex, Cursor and Antigravity load the same skills and hook script through their own manifests. Only Claude Code has a proven recipe here. See [features/README.md](features/README.md) for what is and is not mapped.

Every step below uses `verify.sh`, which sits next to this file. Run it from anywhere:

```bash
V=.agents/skills/verify-giggle-stack/verify.sh   # from the repo root
```

## Launch

```bash
RUN_ID=$(date +%Y%m%d-%H%M%S) $V launch
```

This creates a run dir at `${TMPDIR:-/tmp}/verify-giggle-stack-<uid>/run-$RUN_ID`. Inside are:

- `work/`, a scratch git repo with one empty commit and the body fixtures from `fixtures/`;
- `bin/gh`, a stub that appends its arguments to a log and exits 0, so an allowed `gh pr create` never reaches GitHub.

It also creates the evidence dir `${TMPDIR:-/tmp}/verify-giggle-stack-<uid>/evidence-$RUN_ID`. To put evidence somewhere else, set `VERIFY_EVIDENCE`. The run is ready once `launch` prints `RUN_ID=...`. Nothing stays running between drives: each `claude` drive is one headless session that exits. Keep the same `RUN_ID` in your env for the rest of the steps.

A drive puts `bin/` first on PATH, so the root, the run dir and `bin/` must be yours, real directories (not links), and closed to other users. `launch` creates them mode 700. `doctor`, `claude` and `cleanup` refuse to go on if any of the three fails that check. A `RUN_ID` with a `/`, or one that starts with `.`, is refused too.

The run dir and the evidence dir are named by `RUN_ID`, so two runs can go side by side. They share your Claude Code login and use real model calls, so each drive costs tokens.

## Doctor

```bash
RUN_ID=<id> $V doctor
```

This is read-only. It checks that `claude`, `python3` and `jq` are on PATH, that the run dir exists, and that the gh stub wins on PATH inside the run. It also checks that `plugin.json` parses and that `claude plugin validate` passes on the checkout. It prints the plugin version and the checkout's commit and dirty-file count, so the evidence records which tree was driven. Run it first, and run it again whenever a drive looks wrong.

## Drive

```bash
RUN_ID=<id> $V claude <name> "<prompt>" ["<allowedTools>"]
```

This runs one headless Claude Code turn in `work/`. These are the flags that make it a proof of the checkout, not of whatever you have installed:

- `--setting-sources project,local` skips user settings, so your installed `giggle-stack@giggle-stack` and both pstack copies do not load. Your login still works.
- `--plugin-dir <repo>/giggle-stack` loads the checkout. In the init event it shows up as `giggle-stack@inline` with the checkout's path.
- `--allowedTools` defaults to `Bash(gh:*)`, so the model can call `gh` and nothing else that needs a prompt.
- `--debug-file` records each hook run with its script path and exit status.

Write prompts that pin the exact command and forbid retries: `Run exactly this one Bash command, once, and do not retry or change it if it fails: <command>. Then report the tool result verbatim.` Without that, the model fixes a blocked body and retries, and you lose the blocked state.

`VERIFY_MAX_TURNS` (default 4) and `VERIFY_TIMEOUT` in seconds (default 300) bound a drive.

The feature recipes, with real commands and expected results, are in [features/](features/README.md).

## Evidence

Each drive writes these files to the evidence dir, prefixed with `<name>`:

| File | What it proves |
| --- | --- |
| `<name>.jsonl` | The full stream-json transcript: init event, every tool call, every tool result. |
| `<name>.debug.log` | Claude Code's debug log, including `Hooks: PreToolUse:Bash [python3 "<path>/check-pr-body.py"] (plugin giggle-stack@inline) finished with status N`. |
| `<name>.gh.log` | Every `gh` call that actually executed. Empty means the hook stopped it. |
| `<name>.summary.txt` | Plugins loaded, giggle-stack slash commands, the Bash calls the model made, tool results, hook statuses, gh stub calls, and the final reply. The drive also prints it. |

Proof standards:

- Drive the real path. A model in a real session makes the call, and the plugin's own hook judges it. Piping JSON into `check-pr-body.py` is a unit test, not a proof. The tests in `tests/` already do that.
- Show the action and the result: the command the model ran, the hook's status, and whether `gh` executed. A block is status 2, the hook's message in the tool result, and an empty `gh.log`. An allow is status 0 and the call in `gh.log`.
- Show the checkout is what ran. The summary's plugin line must read `giggle-stack@inline <this repo>/giggle-stack`, and the debug log's hook path must sit under this repo. If you see `giggle-stack@giggle-stack`, you drove the installed copy, and the proof does not count.
- The gh stub is the only mock. It sits where giggle-stack's job ends: the hook decides, and GitHub is out of scope.

## Cleanup

```bash
RUN_ID=<id> $V cleanup
```

This removes only `run-$RUN_ID`, which holds the scratch repo and the stub. It refuses any path outside `${TMPDIR:-/tmp}/verify-giggle-stack-<uid>/run-*`. The evidence dir stays. Nothing runs in the background, so there are no processes to kill. If a drive hangs, `timeout` ends it.

## Helpers

- `verify.sh launch | doctor | claude NAME PROMPT [ALLOWED_TOOLS] | cleanup`. Every subcommand but `launch` needs `RUN_ID`.
- `fixtures/good-body.md` has all four headings and an undo answer. `fixtures/no-undo-body.md` has the headings but no undo answer. `launch` copies both into `work/`.
