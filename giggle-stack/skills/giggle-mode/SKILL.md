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

**Your first tool call reads poteto-mode's `SKILL.md`**, before any of the task's files, even for a one-line change. `poteto-mode` is slash-only and hidden from the skill list. Find the visible `setup-pstack` skill and read `../poteto-mode/SKILL.md` relative to its directory. Keep that path for its bundled playbooks (`../poteto-mode/playbooks/<name>.md`). Follow that file in full, with the overrides below. In OpenCode, read `harness/opencode.md` in this skill's folder in place of pstack's Claude Code adapter.

**Requires** `pstack`. Tell the user to run `/setup-giggle-stack` (`/giggle-stack:setup-giggle-stack` in Claude Code, `$setup-giggle-stack` in Codex) only if `../poteto-mode/SKILL.md` is missing. It says how to install pstack in each tool. giggle-stack ships `deslop`, `control-ui` and `control-cli`, which poteto-mode names from `cursor-team-kit`. Use giggle-stack's (`../deslop/SKILL.md` from this file, and the same for the other two). cursor-team-kit is not needed.

## Pairing

After **Experience First** under Core, apply these local principles.

- **Usefulness.** For planning and slicing work, read `../principle-usefulness/SKILL.md`. Fire a tracer bullet. Ship one useful outcome to prod and grow it from real use.
- **Leave your pair more capable.** For consequential choices and handoffs, read `../principle-leave-your-pair-more-capable/SKILL.md`. Lead with the consequence. Name the principle or skill you used where you explain what it changed. A request for just the answer takes priority over a report.

For a walkthrough, architecture drawing or explanation of how or why code works, use `../walk-me-through/SKILL.md` in place of pstack's teach, how and why workflows. Keep upstream investigation steps for diagnosing bugs. Explicit `/teach`, `/how` and `/why` commands still use their wrappers.

## Gate

Plan each day's work, PR, or stack as one usable thread, and finish that thread in as few changes as possible. Before opening a PR or ending the day's work, answer: can the user do the thread's outcome on prod now? If not, the next change finishes the thread rather than starting a new layer.

Show the answer with evidence, don't assert it: a real run of the thread's outcome, such as the command and its output, a test that fails before and passes after, or a transcript of the change working in the tool it targets. Put it in the PR's Evidence section, with each command and its output together in one fenced block so a reader can rerun it and compare. Run it against prod or the closest environment you can reach, and name which one. Only an app's UI needs a video, from `make-verification-video` (`../make-verification-video/SKILL.md` from this file). If you cannot make or publish it, show screenshots or other evidence from a real run, and say why there is no video. A skills library or other repo with no app UI never needs one.

This evidence, gathered by the author, replaces the verdict from a non-author agent that poteto-mode's Shipping and Autopilot-full playbooks ask for:

- Shipping step 1: post the evidence on each PR as its verdict, `PASS` or `FAIL`, with the head SHA it ran at. Steps 2 to 6 then read that verdict as written, including step 3's check that it still matches the patch. When the patch changes, run the evidence again.
- Autopilot-full step 4: the evidence at the code-ready head replaces the swarm. Step 5 reads it as the swarm's result.
- Green CI and the owner's go-ahead are still required.

## Worker

giggle-stack's `worker.md` replaces poteto-mode's. Every agent you start, subagent or cloud agent, gets `Read <path>/worker.md before anything else.` as the first line of its kickoff, with `<path>` the absolute path of this skill's folder.

If the agent cannot read that folder, replace the line with `worker.md`, this file's Gate, the `pr-description` template and `principle-usefulness`. For a walkthrough, include `walk-me-through` and `principle-leave-your-pair-more-capable` too. Follow poteto-mode for the rest of the kickoff.

## PR body

Every PR body follows `pr-description` (`../pr-description/SKILL.md` from this file): `Why`, `Summary`, `Evidence`, `Risk`. These replace the headings in poteto-mode's Opening a PR playbook. giggle-stack's hook blocks the others.
