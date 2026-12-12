---
name: verify-giggle-stack
description: Prove a giggle-stack change works the way a user meets it. Runs a real headless Claude Code session with only this checkout's plugin loaded, in a scratch git repo with a gh stub, and captures the skills it loaded, the PR body hook's verdicts, and what actually executed. Use before calling a change to a skill, hook, or plugin manifest done.
---

# verify-giggle-stack

Drive this checkout in a real Claude Code session. Only `gh` is a stub. Read the [verification map](features/README.md) and the recipe for the feature you changed.

## Launch and check

From the repository root, run these commands in one shell.

```bash
V=.agents/skills/verify-giggle-stack/verify.sh
export RUN_ID=$(date +%Y%m%d-%H%M%S)-$$
$V launch
$V doctor
```

Keep the run ID. If `doctor` fails or a drive looks wrong, resolve the failed checks before continuing. Each drive uses your Claude Code login and costs tokens.

## Drive

```bash
$V claude NAME "PROMPT" [ALLOWED_TOOLS]
```

Use a fresh name for each drive. Omit the last argument for `gh` calls. Pass `""` for a reply without tools. Set `VERIFY_PSTACK` to a local pstack plugin directory for skills that need it. Use `VERIFY_MAX_TURNS` and `VERIFY_TIMEOUT` to adjust the turn and time limits.

For a hook drive, pin the command exactly as in the [hook recipe](features/pr-body-hook.md). A retry or rewrite can hide the block.

## Evidence

Read `NAME.summary.txt` in the evidence directory printed by `launch`. Check the call and result against `NAME.jsonl`, the hook path and status in `NAME.debug.log`, and actual executions in `NAME.gh.log`.

- For a block, show status 2, the hook message and an empty stub log.
- For an allow, show status 0 and the exact command in the stub log.
- If the agent changed the command, report that and rerun. Report any unverified entry point separately.

## Cleanup

Run `$V cleanup` with the same `RUN_ID`. Keep the evidence private. Set `VERIFY_EVIDENCE` before launch to choose its location.
