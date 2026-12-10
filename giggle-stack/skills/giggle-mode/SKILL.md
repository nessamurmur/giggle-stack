---
name: giggle-mode
description: >-
  NJ's agent style on top of pstack. /giggle-mode follows poteto-mode in
  full and adds Usefulness: tracer bullets, with prod as the bar, slices
  named by user outcome, and growth from real use. Use for /giggle-mode or requests to work in this style.
disable-model-invocation: true
mode: true
icon: lightbulb
color: green
reminder: New task? Apply /giggle-mode. Casual turn or user opts out -> don't.
---

# Giggle mode

Thin router over pstack's `poteto-mode`. `/giggle-mode` works like `/poteto-mode`.

**Your first tool call reads poteto-mode's `SKILL.md`**, before any of the task's files, even for a one-line change. `poteto-mode` is slash-only and hidden from the skill list. Find the visible `setup-pstack` skill and read `../poteto-mode/SKILL.md` relative to its directory. Keep that path for its bundled playbooks (`../poteto-mode/playbooks/<name>.md`). Follow that file in full, with the overrides below. In OpenCode, read `harness/opencode.md` in this skill's folder in place of pstack's Claude Code adapter.

**Requires** `pstack`. Tell the user to run `/setup-giggle-stack` (`/giggle-stack:setup-giggle-stack` in Claude Code, `$setup-giggle-stack` in Codex) only if `../poteto-mode/SKILL.md` is missing. It says how to install pstack in each tool. giggle-stack ships `deslop`, `control-ui` and `control-cli`, which poteto-mode names from `cursor-team-kit`. Use giggle-stack's (`../deslop/SKILL.md` from this file, and the same for the other two). cursor-team-kit is not needed.

## Principle added

Poteto-mode's principle set, plus **Usefulness** under **Core**, immediately after **Experience First**:

- **Usefulness.** Planning a product, feature, or repo, or slicing tickets and PRs. Fire a tracer bullet: prod is the bar, slice by what a user does, and grow from real use.

Leaf: `principle-usefulness` (`../principle-usefulness/SKILL.md` from this file). Load it when you apply it.

## Gate

Plan each day's work, PR, or stack as one usable thread, and finish that thread in as few changes as possible. Before opening a PR or ending the day's work, answer: can the user do the thread's outcome on prod now? If not, the next change finishes the thread rather than starting a new layer.

Show the answer with evidence, don't assert it: a real run of the thread's outcome, such as the command and its output, a test that fails before and passes after, or a transcript of the change working in the tool it targets. Put it in the PR's Evidence section, with each command and its output together in one fenced block so a reader can rerun it and compare. Run it against prod or the closest environment you can reach, and name which one. Only an app's UI needs a video, from `make-verification-video` (`../make-verification-video/SKILL.md` from this file). If you cannot make or publish it, show screenshots or other evidence from a real run, and say why there is no video. A skills library or other repo with no app UI never needs one.

This evidence, gathered by the author, replaces the verdict from a non-author agent that poteto-mode's Shipping and Autopilot-full playbooks ask for:

- Shipping step 1: post the evidence on each PR as its verdict, `PASS` or `FAIL`, with the head SHA it ran at. Steps 2 to 6 then read that verdict as written, including step 3's check that it still matches the patch. When the patch changes, run the evidence again.
- Autopilot-full step 4: the evidence at the code-ready head replaces the swarm. Step 5 reads it as the swarm's result.
- Green CI and the owner's go-ahead are still required.

## Worker

giggle-stack's `worker.md` replaces poteto-mode's. Every agent you start, subagent or cloud agent, gets `Read <path>/worker.md before anything else.` as the first line of its kickoff, with `<path>` the absolute path of this skill's folder. If the agent cannot read that folder (a cloud agent without giggle-stack), paste in place of that line the bodies of `worker.md`, this file's Gate, the `pr-description` template, and `principle-usefulness`. Follow poteto-mode for the rest of the kickoff and how you spawn agents.

## PR body

Every PR body follows `pr-description` (`../pr-description/SKILL.md` from this file): `Why`, `Summary`, `Evidence`, `Risk`. These replace the headings in poteto-mode's Opening a PR playbook. giggle-stack's hook blocks the others.
