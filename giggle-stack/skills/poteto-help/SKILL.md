---
name: poteto-help
description: "Use for /poteto-help. Guide users through setup, /giggle-mode and choosing a giggle-stack command, playbook or principle."
disable-model-invocation: true
---

# Poteto help

Give advice without starting the task or changing settings. Ask one question if the goal is unclear.

Read [the command map](../../pstack-commands.json). Use the local name for `own` and the same name for `wrap`. Exclude principles, `agent-only` and `drop`. Check the local skill's SKILL.md before recommending it. For setup, use [setup-giggle-stack](../setup-giggle-stack/SKILL.md). For playbooks or principles, look up the relevant file beside pstack's `setup-pstack` and show how to request it through [giggle-mode](../giggle-mode/SKILL.md).

Give a short example the user can paste. Use `/giggle-stack:<name>` in Claude Code, `$giggle-stack:<name>` in Codex and `/<name>` in Cursor or OpenCode. Link the source.
