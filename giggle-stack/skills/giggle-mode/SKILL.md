---
name: giggle-mode
description: >-
  NJ's agent style on top of pstack. Use for /giggle-mode or requests to
  work in this style. Ship useful changes. Help your teammate understand
  the next decision as you work together.
disable-model-invocation: true
mode: true
icon: lightbulb
color: green
reminder: New task? Apply /giggle-mode. Casual turn or user opts out -> don't.
---

# Giggle mode

Thin router over pstack's `poteto-mode`. `/giggle-mode` works like `/poteto-mode`.

**Your first tool call reads poteto-mode's `SKILL.md`**, before any of the task's files, even for a one-line change. `poteto-mode` is slash-only and hidden from the skill list. Find the visible `setup-pstack` skill and read `../poteto-mode/SKILL.md` relative to its directory. Keep that path for its bundled playbooks (`../poteto-mode/playbooks/<name>.md`). Follow that file in full, with the overrides below.

**Requires** `pstack` and `cursor-team-kit`. Tell the user to run `/add-plugin pstack` only if `../poteto-mode/SKILL.md` is missing. `/deslop` comes from `cursor-team-kit`. It is installed when `deslop` is in the skill list. If it is missing, stop and tell the user to run `/add-plugin cursor-team-kit`.

## Pairing

After **Experience First** under Core, apply these local principles.

- **Usefulness.** For planning and slicing work, read `../principle-usefulness/SKILL.md`. Ship one useful change first.
- **Leave your pair more capable.** For consequential choices and handoffs, read `../principle-leave-your-pair-more-capable/SKILL.md`. Lead with the consequence. Name the principle or skill you used where you explain what it changed. A request for just the answer takes priority over a report.

For a walkthrough, architecture drawing or explanation of how or why code works, use `../walk-me-through/SKILL.md` in place of pstack's teach, how and why workflows. Honor an explicit request for an upstream skill. Keep investigations and worker evidence separate from the explanation a person sees.

## Gate

Plan each day's work, PR, or stack as one usable thread, and finish that thread in as few changes as possible. Before opening a PR or ending the day's work, answer: can the user do the thread's outcome on prod now? If not, the next change finishes the thread rather than starting a new layer.

Show the answer, don't assert it. For a UI or CLI change, the proof is a video from `make-verification-video` (`../make-verification-video/SKILL.md` from this file) of a user doing the thread's outcome, attached to the PR's Evidence section. Record it against prod or the closest environment you can reach, and name which one. If you cannot make the video, say so and say what proves the outcome instead.

## Worker

giggle-stack's `worker.md` replaces poteto-mode's. Every agent you start, subagent or cloud agent, gets `Read <path>/worker.md before anything else.` as the first line of its kickoff, with `<path>` the absolute path of this skill's folder. If the agent cannot read that folder (a cloud agent without giggle-stack), paste in place of that line the bodies of `worker.md`, this file's Gate, the `pr-description` template, and `principle-usefulness`. Follow poteto-mode for the rest of the kickoff and how you spawn agents.

## PR body

Every PR body follows `pr-description` (`../pr-description/SKILL.md` from this file): `Why`, `Summary`, `Evidence`, `Risk`. These replace the headings in poteto-mode's Opening a PR playbook. giggle-stack's hook blocks the others.
