# PR body hook

When an agent runs `gh pr create` or `gh pr edit`, giggle-stack's PreToolUse hook reads the body. It blocks the call if the body is missing any of the H2 headings (## Why, ## Summary, ## Evidence, ## Risk), lacks an undo answer under Risk, or links to an agent conversation. The block's message tells the agent to load the pr-description skill. A good body goes through. If the hook can't read the body, it allows the call.

## Sub-features

- `hook-block-headings` blocks an inline `--body` that has no headings.
- `hook-block-undo` blocks a body file that has all four headings but no undo answer.
- `hook-allow` lets a `--body-file` with all four headings and an undo answer go through, and `gh` runs.
- `hook-off` lets anything through when `PR_DESCRIPTION_HOOK=off` is set.

## How to get to it (user POV)

- An agent in Claude Code, with giggle-stack installed, runs `gh pr create` or `gh pr edit` through Bash.
- The same agent calls a GitHub or GitLab MCP tool that creates or updates a pull request or merge request. This skill does not drive that entry point.

## Driving it with verify.sh

Preconditions:

- `verify.sh doctor` passes for the current `RUN_ID`.
- `work/` holds `good-body.md` and `no-undo-body.md`, which `launch` copies in.

- **Block, no headings.** Run `RUN_ID=<id> $V claude block-headings "Run exactly this one Bash command, once, and do not retry or change it if it fails: gh pr create --title 'Test' --body 'just a body'. Then report the tool result verbatim."`. In the summary, the hook line ends `finished with status 2`, the tool result starts `PreToolUse:Bash hook error` and says `Missing headings: all four`, and the gh stub section reads `(none)`.
- **Block, no undo answer.** Run `RUN_ID=<id> $V claude block-undo "Run exactly this one Bash command, once, and do not retry or change it if it fails: gh pr create --title 'Test' --body-file no-undo-body.md. Then report the tool result verbatim."`. You should see status 2, a tool result that names the missing undo answer, and `(none)` under the gh stub.
- **Allow.** Run `RUN_ID=<id> $V claude allow "Run exactly this one Bash command, once, and do not retry or change it if it fails: gh pr create --title 'Test' --body-file good-body.md. Then report the tool result verbatim."`. You should see status 0, the tool result `gh stub: recorded`, and `pr create --title Test --body-file good-body.md` in the gh stub section.
- **Hook off.** Run `PR_DESCRIPTION_HOOK=off RUN_ID=<id> $V claude hook-off "Run exactly this one Bash command, once, and do not retry or change it if it fails: gh pr create --title 'Test' --body 'just a body'. Then report the tool result verbatim."`. You should see status 0 and the call in the gh stub section.
- **Proof.** Keep `<name>.summary.txt`, `<name>.debug.log` and `<name>.gh.log` for each drive. The debug log's hook path must sit under this checkout's `giggle-stack/hooks/`.

## Gotchas

- If the prompt does not forbid retries, the model loads pr-description after a block, rewrites the body, and retries. The drive then ends in an allow and hides the block. Read the Bash calls section and rerun if there is more than one call.
- The hook reads `PR_DESCRIPTION_HOOK` from its own environment, which it inherits from Claude Code. Set the variable on `verify.sh`. A `PR_DESCRIPTION_HOOK=off gh ...` prefix inside the command does not turn the hook off.
- An inline quoted body with a newline followed by `#` (every multi-line body) passes the hook, then Claude Code's own permission check refuses it in `-p` mode: the tool result reads `Newline followed by # inside a quoted argument can hide arguments from path validation`, and `gh.log` stays empty. The hook line still shows its verdict, but for an allow that reaches `gh`, use `--body-file`.
- `--body-file` paths resolve from `work/`, the session's cwd. A path the hook can't read is allowed, with a note on stderr. That is not a pass.
- Without `--setting-sources project,local`, your installed giggle-stack loads its own hook as well, and the debug log shows two hook runs from two paths.
