---
name: giggle-mode
description: >-
  NJ's agent style on top of pstack. /giggle-mode follows poteto-mode in
  full, adds Usefulness under Core, and adds Properties at the Boundary
  under Verification. Use for /giggle-mode or requests to work in this style.
disable-model-invocation: true
mode: true
icon: lightbulb
color: green
reminder: New task? Apply /giggle-mode. Casual turn or user opts out -> don't.
---

# Giggle mode

Thin router over pstack's `poteto-mode`. `/giggle-mode` works like `/poteto-mode`.

**Requires** `pstack` and `cursor-team-kit`. `poteto-mode` is slash-only and hidden from the skill list. Find the visible `setup-pstack` skill, read `../poteto-mode/SKILL.md` relative to its directory, and keep that path for its bundled playbooks (`../poteto-mode/playbooks/<name>.md`). Follow that file in full. Tell the user to run `/add-plugin pstack` only if `../poteto-mode/SKILL.md` is missing. `/deslop` comes from `cursor-team-kit`. It is installed when `deslop` is in the skill list. If it is missing, stop and tell the user to run `/add-plugin cursor-team-kit`. Before a commit, `unslop` (from `pstack`) runs on the prose and `deslop` runs on the diff.

## Principles added

Poteto-mode's principle set, plus:

**Core**, immediately after **Experience First**:

- **Usefulness.** Planning a product, feature, or repo, or slicing tickets and PRs. Build thin vertical slices a user can use on prod today, then thicken what usage proves.

**Verification**, after **Test Behavior, Not Implementation**:

- **Properties at the Boundary.** State properties at a pure core's public boundary, in the module's domain words, and do not name private types.

Load the leaf when you apply it. Cite it the way poteto-mode cites a principle. Name the principle and the choice it changed. Cite a principle only after you have read its leaf this session. `principle-usefulness` is `../principle-usefulness/SKILL.md` from this file. `principle-properties-at-the-boundary` is `../principle-properties-at-the-boundary/SKILL.md` from this file.

## Gate

Plan each day's work, PR, or stack as one usable thread, and finish that thread in as few changes as possible. Before opening a PR or ending the day's work, answer: can the user do the thread's outcome on prod now? If not, the next change finishes the thread rather than starting a new layer.

## Subagents and cloud agents

Follow poteto-mode for how you spawn and kick off agents. Every subagent or cloud agent kickoff says to work in `/giggle-mode`. If the receiving agent may not have giggle-stack installed (any cloud agent), paste the full body of `principle-usefulness` and of `principle-properties-at-the-boundary` into the kickoff. It can then apply both principles. When the task is to write those checks, paste `property-based-testing` as well.
