# Running a pstack skill from a giggle-stack command

A giggle-stack command such as `/why` runs pstack's skill of the same name with giggle-stack's rules. Read pstack's copy by path, never by skill ID, since the giggle-stack command has the same ID. Read it directly, without checking first that the file exists. Your first tool call reads it:

- If the prompt names pstack's skills folder, as giggle-stack's OpenCode commands do, read `<that folder>/<name>/SKILL.md`.
- In Claude Code, read `~/.claude/plugins/cache/giggle-stack/pstack/0.15.51/skills/<name>/SKILL.md`, the pstack that giggle-stack installs. If it is missing, read the newest match of `~/.claude/plugins/cache/*/pstack/*/skills/<name>/SKILL.md`.
- Otherwise, find the `setup-pstack` skill and read `../<name>/SKILL.md` relative to its directory.

Follow it in full, with these rules:

- In OpenCode, read `harness/opencode.md` in this folder in place of pstack's Claude Code adapter.
- Every agent you start gets `Read <path>/worker.md before anything else.` as the first line of its kickoff, with `<path>` the absolute path of this folder.
- Every PR body follows `pr-description` (`../pr-description/SKILL.md` from this file).
- When pstack's skill tells the user to type a pstack command, name the one giggle-stack offers, from `../../pstack-commands.json` (from this file): for an `own` skill, its giggle-stack replacement, such as `/setup-giggle-stack` for `/setup-pstack`; a `wrap` skill by its own name. Never point the user at an `agent-only` or `drop` skill, which giggle-stack doesn't offer as a command.
- When pstack's skill edits or writes a skill, a rule, or a `-mode` skill for the user's own style, it edits giggle-stack's (`giggle-mode` is that `-mode` skill), never the installed pstack, which an update overwrites.
