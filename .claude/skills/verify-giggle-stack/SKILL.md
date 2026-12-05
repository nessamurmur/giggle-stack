---
name: verify-giggle-stack
description: Run the Giggle Stack plugin's PR body hook, repository rules, and deterministic ablation checks from a clean checkout without network or model calls.
disable-model-invocation: true
---

# Verify Giggle Stack

Run this skill when you need to prove the plugin hook and repository rules work.

## Run

From the repository root, run:

```sh
python3 .claude/skills/verify-giggle-stack/scripts/verify.py
```

The command creates temporary hook payloads and stores its captured evidence in a new directory under the system temporary directory. It removes the payload directory after the run. Evidence remains available at the path printed at the end.

The command runs the PR body hook through the commands in `giggle-stack/hooks/hooks.json` and `giggle-stack/hooks/cursor.json`. It checks a valid body and a body without `## Evidence` for `gh pr create`, `gh pr edit`, `glab mr create`, and an MCP pull request call. Each invalid body must be blocked. Claude Code and Codex command hooks must exit with code 2 and write a message to stderr. Cursor hooks must return a JSON deny.

It then runs the Ready-to-merge command from `CONTRIBUTING.md` and the deterministic probes in `evals/ablation-2026-12/`. The probes replay recorded cases and make no model calls. `probe_t1.py`, `probe_t2.py`, `regress_t1.py`, and `regress_t2.py` are replayable. Do not run model judging or start new model evaluations.

The command exits non-zero if any check fails. It prints each failed check name and keeps the complete output in the evidence directory.

## Evidence

Review the printed check table and the captured `run.log`. The hook checks exercise the configured commands with payloads shaped like `tests/test_check_pr_body.py`. The repository check runs the exact command from `CONTRIBUTING.md`. The eval checks run each replayable probe with the current hook path.

## Cleanup

The command removes its temporary payload directory, including on failure. It keeps `run.log` and `checks.tsv` in the evidence directory. Remove that evidence directory after you have recorded the result.

## Maintenance

Keep the feature map aligned with the hook, repository rules, and deterministic ablation probes. Use `/maintain-verification-skill` when those behaviors change.
