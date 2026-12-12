# Running a pstack skill from a giggle-stack command

Use the command name for `<name>`. Your first tool call reads pstack's skill directly by path. A lookup by ID can load this wrapper again.

- If the prompt names pstack's skills folder, as giggle-stack's OpenCode commands do, read `<that folder>/<name>/SKILL.md`.
- In Claude Code, read `../../../../pstack/0.15.51/skills/<name>/SKILL.md` from this file.
- If that file is missing, or in any other tool, find the `setup-pstack` skill and read `../<name>/SKILL.md` relative to its directory.

Follow it in full, with these rules:

- In OpenCode, read `harness/opencode.md` in this folder in place of pstack's Claude Code adapter.
- Every agent you start gets `Read <path>/worker.md before anything else.` as the first line of its kickoff, with `<path>` the absolute path of this folder.
- Every PR body follows `pr-description` (`../pr-description/SKILL.md` from this file).
- When showing a diagram, follow [Diagrams](../walk-me-through/SKILL.md#diagrams) even when the upstream skill suggests Mermaid.
- For user commands, consult `../../pstack-commands.json`. Use the replacement for `own` and the same name for `wrap`. Never direct users to `agent-only` or `drop` commands.
- Never edit installed plugins. Updates replace those files. For plugin skill or personal mode changes, edit [giggle-stack](https://github.com/nessamurmur/giggle-stack) and open a pull request. The user's mode is `giggle-mode`. Leave project-specific skills and rules where pstack puts them.
