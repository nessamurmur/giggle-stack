# PR body hook

The hook blocks a malformed PR body before `gh` runs. A valid body reaches the stub. An unreadable body also passes through, so check the reason.

## Sub-features

- `hook-block-headings` blocks an inline `--body` that has no headings.
- `hook-block-undo` blocks a body file that has all four headings but no undo answer.
- `hook-allow` lets a `--body-file` with all four headings and an undo answer go through, and `gh` runs.
- `hook-off` lets anything through when `PR_DESCRIPTION_HOOK=off` is set.

## How to get to it (user POV)

- An agent in Claude Code, with giggle-stack installed, runs `gh pr create` or `gh pr edit` through Bash.
- The same agent calls a GitHub or GitLab MCP tool that creates or updates a pull request or merge request. This skill does not drive that entry point.

## Driving it with verify.sh

Use the scratch files from launch. Run each drive once.

```bash
drive_pr_body() {
  "$V" claude "$1" "Run exactly this one Bash command, once, and do not retry or change it if it fails: gh pr create --title 'Test' $2. Then report the tool result verbatim."
}
drive_pr_body block-headings "--body 'just a body'"
drive_pr_body block-undo "--body-file no-undo-body.md"
drive_pr_body allow "--body-file good-body.md"
PR_DESCRIPTION_HOOK=off drive_pr_body hook-off "--body 'just a body'"
```

Check the [block and allow evidence](../SKILL.md#evidence). The first block must name all four missing headings. The second must name the missing undo answer. Expect one stub call each for `allow` and `hook-off`.

## Gotchas

- The hook reads `PR_DESCRIPTION_HOOK` from its own environment, which it inherits from Claude Code. Set the variable on `verify.sh`. A `PR_DESCRIPTION_HOOK=off gh ...` prefix inside the command does not turn the hook off.
- An inline quoted body with a newline followed by `#` (every multi-line body) passes the hook, then Claude Code's own permission check refuses it in `-p` mode: the tool result reads `Newline followed by # inside a quoted argument can hide arguments from path validation`, and `gh.log` stays empty. The hook line still shows its verdict, but for an allow that reaches `gh`, use `--body-file`.
- `--body-file` paths resolve from `work/`, the session's cwd. A path the hook can't read is allowed, with a note on stderr. That is not a pass.
