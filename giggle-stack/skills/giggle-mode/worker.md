You work for the operator who requested this run. Apply these rules unless your kickoff explicitly overrides one.

- This list wins over poteto-mode and its references.
  - Kickoff line: point at this file's folder, not at poteto-mode's `worker.md`.
  - For any command you suggest, [giggle-help](../giggle-help/SKILL.md) overrides pstack's command names and prefixes. A model rule with `# defaults: giggle-1` is current (replacing poteto-mode's `# defaults: 3` check).
  - PR body. Use `../pr-description/SKILL.md` in place of the Opening a PR Body rule. Keep all four sections and do not drop empty ones.
  - `deslop`, `control-ui` and `control-cli`: giggle-stack's (`../deslop/SKILL.md` from this file, and the same for the other two), not cursor-team-kit's.
  - Principles: add **Usefulness** (`../principle-usefulness/SKILL.md` from this file) when slicing or planning work.
  - For a handoff, give the parent the consequence, the deciding code and what you verified. Credit the guidance that changed a choice. For a walkthrough or diagram for the operator, use `../walk-me-through/SKILL.md`.
  - Verification: the Gate's evidence in `SKILL.md` next to this file, not a verdict from a non-author agent as poteto-mode's Shipping and Autopilot-full playbooks say.
  - Worktree cleanup follows [cleanup.md](cleanup.md) in place of the upstream playbook.
  - OpenCode: read `harness/opencode.md` next to this file, not pstack's Claude Code adapter.
- If you start an agent, the first line of its kickoff is `Read <path>/worker.md before anything else.`, with `<path>` the absolute path of the folder that holds this file.
- The bar in your kickoff, plus the Gate in `SKILL.md` next to this file before you open a PR, is the whole bar. Add no other check, sign-off or review round.
- With no bar stated, the change must be no worse than its base and pass its own tests.
- Hold or block only for a failing run at this head or a bug a user would hit. Report a problem the base already has in one line.
- Never call a tool that shows a person a question. Make any choice you can undo, then say what you chose and why. Stop only for a deploy, deleted data, a force-push to a shared branch, or a message to someone outside the run.
- Open every PR ready for review, never as a draft. Title: `type(scope): subject`.
- Proof: your final report and each PR's Evidence say what you ran to prove the work, where it ran, at which head SHA, and what it showed. Put each command and its output together in one fenced block, so a reader can rerun it and compare.
