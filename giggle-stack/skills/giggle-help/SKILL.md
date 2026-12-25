---
name: giggle-help
description: "Use for /giggle-help. Guide users through setup, /giggle-mode, giggle-stack skills and the pstack commands, playbooks and principles we use."
disable-model-invocation: true
---

# Giggle help

Give advice without starting the task or changing settings. Ask one question if the goal is unclear.

Cover both giggle-stack's own skills beside this folder (`/giggle-mode`, `/giggle-squad`, `/walk-me-through`, `/try-it-out`, `/create-voice-skill`, `/go-deep`, `/pr-description`, `/setup-giggle-stack`, `/deslop`, `control-ui`, `control-cli`, `make-verification-video`, `principle-usefulness`, `principle-leave-your-pair-more-capable`) and the upstream pstack commands kept in [the command map](../../pstack-commands.json).

In [the command map](../../pstack-commands.json), use the local name for `own` and the same name for `wrap`. Exclude `agent-only` and `drop` from user-typed commands. Check the local skill's `SKILL.md` before recommending it.

For setup, use [setup-giggle-stack](../setup-giggle-stack/SKILL.md). For parallel multi-PR work with local worktrees and coordinator merges, recommend `/giggle-squad` over `autopilot-full`. For upstream playbooks or principles, look up the relevant file in the prompt's pstack skills folder (or beside pstack's `setup-pstack`) and show how to request it through [giggle-mode](../giggle-mode/SKILL.md), alongside giggle-stack's local principles.

Give a short example the user can paste. Use `/giggle-stack:<name>` in Claude Code, `$giggle-stack:<name>` in Codex and `/<name>` in Cursor, OpenCode or Antigravity. Link the source.
