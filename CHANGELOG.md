# Changelog

Notable changes to giggle-stack, starting at 0.3.7.

## 0.4.3

- The PR body hook checks a body piped in from a file (`cat pr.md | gh pr create -F -`, `gh pr create -F - < pr.md`). It used to allow these unchecked.

## 0.4.2

- Antigravity CLI installs `giggle-stack` directly with `agy plugin install ./giggle-stack` via `giggle-stack/plugin.json` and root `giggle-stack/hooks.json`.
- `check-pr-body.py` reads Antigravity's `PreToolUse` `toolCall` payloads and returns JSON `allow` or `deny` decisions.

## 0.4.1

- The PR body hook blocks a body that links to an agent conversation: a claude.ai session or project link, a `Claude-Session:` line, or a projects attribution comment. CI runs the same pattern over commit messages, tracked files, and PR titles and bodies.

## 0.4.0

- giggle-mode has its own worker. Agents it starts read `giggle-stack/skills/giggle-mode/worker.md`, not poteto-mode's. The worker keeps pstack's rules, adds Usefulness and the Gate, and asks for the `pr-description` body.
- PR bodies use Why, Summary, Evidence, Risk everywhere. giggle-mode overrides the headings in poteto-mode's Opening a PR playbook, so the hook no longer blocks a body pstack asked for.
- giggle-mode's first tool call reads poteto-mode. Sonnet skipped it in 7 of 9 baseline runs.

## 0.3.8

- Verification videos convert full-range recordings to limited range, so the MP4 is `yuv420p` and passes `verify.py` on the Playwright Chromium that a fresh `setup.sh` installs. CI found this.
- CI runs on every pull request: manifest schemas, docs links and slash commands, the repo tests, a contract test against pstack, and the video tests when that skill changes.

## 0.3.7

- Verification videos shift click marks from a blue and magenta frame recorded on a blank page before the app loads. If that frame is missing from the file, the recorder tries again, up to 3 times, before it opens the app.
- The sample build test fails when the video toolchain is missing.
