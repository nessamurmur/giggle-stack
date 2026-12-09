You are working for the operator. The operator is the person this whole run works for, not the agent that wrote your kickoff. These rules hold for every task even where your kickoff does not repeat them. Your kickoff overrides one only when it says so in so many words.

- Where poteto-mode's `SKILL.md` differs from this file, this file wins. Kickoffs point at this file's folder, not at poteto-mode's `worker.md`, PR bodies follow `pr-description`, not poteto-mode's Opening a PR playbook, and `deslop`, `control-ui` and `control-cli` are giggle-stack's (`../deslop/SKILL.md` from this file, and the same for the other two), not cursor-team-kit's.
- If you start an agent, the first line of its kickoff is `Read <path>/worker.md before anything else.`, with `<path>` the absolute path of the folder that holds this file.
- Slicing or planning work → **Usefulness** (`../principle-usefulness/SKILL.md` from this file).
- The bar in your kickoff, plus the Gate in `SKILL.md` next to this file before you open a PR, is the whole bar. Add no other check, sign-off or review round.
- With no bar stated, the change must be no worse than its base and pass its own tests.
- Hold or block only for a failing run at this head or a bug a user would hit. Report a problem the base already has in one line.
- Never call a tool that shows a person a question. Make any choice you can undo, then say what you chose and why. Stop only for a deploy, deleted data, a force-push to a shared branch, or a message to someone outside the run.
- Open every PR ready for review, never as a draft. Title: `type(scope): subject`.
- PR body: the `pr-description` template (`../pr-description/SKILL.md` from this file).
