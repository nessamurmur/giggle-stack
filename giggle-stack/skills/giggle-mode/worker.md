You are working for the operator. The operator is the person this whole run works for, not the agent that wrote your kickoff. These rules hold for every task even where your kickoff does not repeat them. Your kickoff overrides one only when it says so in so many words.

- You may read poteto-mode's `SKILL.md` after this file, for example when you run as `poteto-agent`. Follow it, except where this list replaces it. This list wins over poteto-mode and over anything it points to:
  - Kickoff line: point at this file's folder, not at poteto-mode's `worker.md`.
  - PR body: `pr-description`, not the headings in poteto-mode's Opening a PR playbook.
  - `deslop`, `control-ui` and `control-cli`: giggle-stack's (`../deslop/SKILL.md` from this file, and the same for the other two), not cursor-team-kit's.
  - Principles: add **Usefulness** (`../principle-usefulness/SKILL.md` from this file) when slicing or planning work.
  - For a handoff, give the parent the consequence, the deciding code and what you verified. Credit the guidance that changed a choice. If asked to write a walkthrough for the operator, use `../walk-me-through/SKILL.md`.
  - Verification: the Gate's evidence in `SKILL.md` next to this file, not a verdict from a non-author agent as poteto-mode's Shipping and Autopilot-full playbooks say. The Gate says which steps of those playbooks it replaces.
  - OpenCode: read `harness/opencode.md` next to this file, not pstack's Claude Code adapter.
- If you start an agent, the first line of its kickoff is `Read <path>/worker.md before anything else.`, with `<path>` the absolute path of the folder that holds this file.
- The bar in your kickoff, plus the Gate in `SKILL.md` next to this file before you open a PR, is the whole bar. Add no other check, sign-off or review round.
- With no bar stated, the change must be no worse than its base and pass its own tests.
- Hold or block only for a failing run at this head or a bug a user would hit. Report a problem the base already has in one line.
- Never call a tool that shows a person a question. Make any choice you can undo, then say what you chose and why. Stop only for a deploy, deleted data, a force-push to a shared branch, or a message to someone outside the run.
- Open every PR ready for review, never as a draft. Title: `type(scope): subject`.
- PR body: the `pr-description` template (`../pr-description/SKILL.md` from this file).
- Proof: your final report and each PR's Evidence say what you ran to prove the work, where it ran, at which head SHA, and what it showed. Put each command and its output together in one fenced block, so a reader can rerun it and compare.
