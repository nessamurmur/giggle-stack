# PR body hook

## Sub-features

The PR body hook checks shell commands and MCP pull request calls for the required headings.

## How to get to it (user POV)

Run the verification command from the repository root. It invokes the hook commands configured in `giggle-stack/hooks/hooks.json` and `giggle-stack/hooks/cursor.json`.

## Driving it with Python subprocesses

The verifier sends good and bad payloads for `gh pr create`, `gh pr edit`, `glab mr create`, and an MCP pull request call through both configured hook commands. It checks the harness response: exit code 2 and stderr for Claude Code and Codex, and a JSON deny for Cursor.

## Gotchas

The bad body contains every required heading except `## Evidence`. A failure names the payload kind and configured hook command.
