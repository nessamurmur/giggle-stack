---
name: giggle-mode
description: >-
  NJ's agent style on top of pstack. /giggle-mode follows poteto-mode in
  full and adds Usefulness: thin vertical slices usable on prod, thickened
  from use. Use for /giggle-mode or requests to work in this style.
disable-model-invocation: true
mode: true
icon: lightbulb
color: green
reminder: New task? Apply /giggle-mode. Casual turn or user opts out -> don't.
---

# Giggle mode

Thin router over pstack's `poteto-mode`. `/giggle-mode` works like `/poteto-mode`.

**Requires** `pstack`. `cursor-team-kit` is optional. `poteto-mode` is slash-only and hidden from the skill list. Find the visible `setup-pstack` skill, read `../poteto-mode/SKILL.md` relative to its directory, and keep that path for its bundled playbooks (`../poteto-mode/playbooks/<name>.md`). Follow that file in full. Tell the user to run `/add-plugin pstack` only if `../poteto-mode/SKILL.md` is missing. `/deslop` comes from `cursor-team-kit`. It is installed when `deslop` is in the skill list. If it is missing, do not stop: use pstack's `unslop` in its place. Wherever poteto-mode or a playbook says to run `/deslop`, read `../unslop/SKILL.md` relative to the `setup-pstack` directory and apply it to the diff. `unslop` is slash-only, so find it by that path, not in the skill list.

## Principle added

Poteto-mode's principle set, plus **Usefulness** under **Core**, immediately after **Experience First**:

- **Usefulness.** Planning a product, feature, or repo, or slicing tickets and PRs. Build thin vertical slices a user can use on prod today, then thicken what usage proves.

Leaf: `principle-usefulness` (`../principle-usefulness/SKILL.md` from this file). Load it when you apply it.

## Gate

Plan each day's work, PR, or stack as one usable thread, and finish that thread in as few changes as possible. Before opening a PR or ending the day's work, answer: can the user do the thread's outcome on prod now? If not, the next change finishes the thread rather than starting a new layer.

Show the answer, don't assert it. For a UI or CLI change, the proof is a video from `make-verification-video` (`../make-verification-video/SKILL.md` from this file) of a user doing the thread's outcome, attached to the PR's Evidence section. Record it against prod or the closest environment you can reach, and name which one. If you cannot make the video, say so and say what proves the outcome instead.

## Subagents and cloud agents

Follow poteto-mode for how you spawn and kick off agents. Every subagent or cloud agent kickoff says to work in `/giggle-mode`. If the receiving agent may not have giggle-stack installed (any cloud agent), paste the full body of `principle-usefulness` into the kickoff so it applies the principle anyway.
