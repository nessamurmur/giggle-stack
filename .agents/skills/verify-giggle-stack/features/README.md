# giggle-stack verification map

[Launch and check the checkout](../SKILL.md#launch-and-check) before each run. Follow the matching recipe and [verify its evidence](../SKILL.md#evidence).

## Features

- [PR body hook](./pr-body-hook.md) blocks a `gh pr create` or `gh pr edit` body that is missing the headings, the undo answer, or that links to an agent conversation. It allows a good one. **Proven.**
- [Plugin load](./plugin-load.md) covers the checkout's skills showing up as `giggle-stack:*` slash commands in a fresh session. **Proven** as part of every drive's summary.
- [go-deep](./go-deep.md) rewrites a prompt so the task is deeper, then stops and waits for the user. **Proven** in a reply-only drive.
- [OpenCode plugin](./opencode-plugin.md) covers the OpenCode commands and hook. Only the mock is covered here.
- [create-voice-skill](./create-voice-skill.md) measures a sample corpus, generates a voice skill delegating quality to pstack's `technical-writing` and `unslop`, and calibrates a draft against `profile.json`. Needs `VERIFY_PSTACK`.

Not mapped yet: `giggle-mode` end to end (it needs pstack loaded too), `make-verification-video` (it ships its own `verify.py` and fixture), and the Codex, Cursor and Antigravity installs.
