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

Find the visible `setup-pstack` skill. **Your first tool call reads `../poteto-mode/SKILL.md` relative to its directory**, before any task files. Follow it with these overrides. Its playbooks live in `../poteto-mode/playbooks/`. In OpenCode use [the OpenCode adapter](harness/opencode.md) in place of pstack's Claude Code adapter.

If poteto-mode is missing, direct the user to `/setup-giggle-stack` (`/giggle-stack:setup-giggle-stack` in Claude Code, `$setup-giggle-stack` in Codex). Use giggle-stack's `deslop`, `control-ui` and `control-cli` in place of cursor-team-kit's. Read `../deslop/SKILL.md` from here and likewise for the others.

## Pairing

After **Experience First** under Core, apply these local principles.

- **Usefulness.** For planning and slicing work, read `../principle-usefulness/SKILL.md`. Fire a tracer bullet. Ship one useful outcome to prod and grow it from real use.
- **Leave your pair more capable.** For consequential choices and handoffs, read `../principle-leave-your-pair-more-capable/SKILL.md`. Lead with the consequence. Name the principle or skill you used where you explain what it changed. A request for just the answer takes priority over a report.

For a walkthrough, diagram or explanation of how or why code works, use `../walk-me-through/SKILL.md` in place of pstack's teach, how and why workflows. Keep upstream investigation steps for diagnosing bugs. Explicit `/teach`, `/how` and `/why` commands still use their wrappers.

## Gate

Plan each day's work, PR, or stack as one usable thread, and finish that thread in as few changes as possible. Before opening a PR or ending the day's work, answer: can the user do the thread's outcome on prod now? If not, the next change finishes the thread rather than starting a new layer.

Run the outcome on prod or the closest environment you can reach. Name the environment. Show the command and its output together in one fenced block, a failing then passing test, or a transcript in the target tool. Put this proof in the PR's Evidence section.

For app UI changes only, use [make-verification-video](../make-verification-video/SKILL.md). If you cannot make or publish a video, show screenshots or other evidence from the run and say why.

This evidence, gathered by the author, replaces the verdict from a non-author agent that poteto-mode's Shipping and Autopilot-full playbooks ask for:

- Shipping step 1: post the evidence on each PR as its verdict, `PASS` or `FAIL`, with the head SHA it ran at. Steps 2 to 6 then read that verdict as written, including step 3's check that it still matches the patch. When the patch changes, run the evidence again.
- Autopilot-full step 4: the evidence at the code-ready head replaces the swarm. Step 5 reads it as the swarm's result.
- Green CI and the owner's go-ahead are still required.

## Worker

giggle-stack's `worker.md` replaces poteto-mode's. Every agent you start, subagent or cloud agent, gets `Read <path>/worker.md before anything else.` as the first line of its kickoff, with `<path>` the absolute path of this skill's folder.

If the agent cannot read that folder, replace the line with `worker.md`, this file's Gate, the `pr-description` template and `principle-usefulness`. For a walkthrough, include `walk-me-through` and `principle-leave-your-pair-more-capable` too. Follow poteto-mode for the rest of the kickoff.

## PR body

Use `../pr-description/SKILL.md` for every PR body. Its sections replace the headings in poteto-mode's Opening a PR playbook.
