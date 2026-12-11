# Running a pstack skill from a giggle-stack command

A giggle-stack command such as `/why` runs pstack's skill of the same name with giggle-stack's rules. Read pstack's copy by path, never by skill ID, since the giggle-stack command has the same ID: find the visible `setup-pstack` skill and read `../<name>/SKILL.md` relative to its directory. Follow it in full, with these rules:

- In OpenCode, read `harness/opencode.md` in this folder in place of pstack's Claude Code adapter.
- Every agent you start gets `Read <path>/worker.md before anything else.` as the first line of its kickoff, with `<path>` the absolute path of this folder.
- Every PR body follows `pr-description` (`../pr-description/SKILL.md` from this file).
