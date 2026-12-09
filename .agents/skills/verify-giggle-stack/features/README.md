# giggle-stack verification map

This map is the maintained source for verifying what a giggle-stack user meets. Read this index before driving, then use the matching feature file as the recipe.

## Baseline preconditions

- Run `verify.sh launch` from [../SKILL.md](../SKILL.md), keep its `RUN_ID`, and make sure `verify.sh doctor` prints only `ok` lines.
- The scratch repo `work/` holds `good-body.md` and `no-undo-body.md`.
- Every drive loads the checkout as `giggle-stack@inline` and nothing from user settings.

## Driving conventions

- Pin each command in the prompt with `Run exactly this one Bash command, once, and do not retry or change it if it fails: ...`.
- Give each drive a unique `NAME`. The evidence files are keyed by it.
- Treat every command as literal. Keep quoted titles and flags unchanged.
- Before you trust a drive, read its `summary.txt`: the plugin line, the Bash call the model actually made, the hook status, and the gh stub calls.

## Proof and skip reporting

- A block needs three things: hook status 2 in the debug log, the hook's message in the tool result, and an empty `gh.log`.
- An allow needs two things: hook status 0, and the exact call in `gh.log`.
- If the model changed the command before running it, the drive proves nothing. Report it and rerun.
- An entry point with no proven recipe stays unverified. Report it as skipped, and never as covered by another harness's run.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph on the behavior a user sees. Then come exactly four H2 sections, in this order: `Sub-features`, `How to get to it (user POV)`, `Driving it with verify.sh`, and `Gotchas`.

## Features

- [PR body hook](./pr-body-hook.md) blocks a `gh pr create` or `gh pr edit` body that is missing the headings, the undo answer, or that links to an agent conversation. It allows a good one. **Proven.**
- [Plugin load](./plugin-load.md) covers the checkout's skills showing up as `giggle-stack:*` slash commands in a fresh session. **Proven** as part of every drive's summary.
- [go-deep](./go-deep.md) rewrites a prompt so the task is deeper, then stops and waits for the user.
- [OpenCode plugin](./opencode-plugin.md) covers the OpenCode commands and hook. No real-OpenCode recipe yet.

Not mapped yet: `giggle-mode` end to end (it needs pstack loaded too), `make-verification-video` (it ships its own `verify.py` and fixture), and the Codex, Cursor and Antigravity installs.
