---
description: Follow poteto-mode plus Usefulness (giggle-stack)
---

Load the `giggle-mode` skill with the `skill` tool and follow it in full for this session.

You are in OpenCode, not Cursor or Claude Code. To read poteto-mode, load the `poteto-mode` skill with the `skill` tool by ID. It is hidden from the skill list but loads by ID. pstack is the folder two levels above poteto-mode's base directory. Call it `<pstack>`. pstack skills say to read the Claude Code adapter, `<pstack>/docs/harness/claude-code.md`. Read it, but use these OpenCode names in place of its Claude Code ones.

- `Task` / `Agent` → the `subagent` tool. `generalPurpose` or `readonly: false` → agent `general`. `readonly: true` → agent `explore`, and say "do not edit files" in the brief.
- `poteto-agent`, `comment-sicko` → agent `general`. The brief's first line points it at the absolute path of the agent file in `<pstack>/agents/` and at giggle-mode's `worker.md`.
- The `pstack-models` rule and model slugs → read `~/.config/opencode/pstack-models.md`, which `/setup-giggle-stack` writes. Each role's line names OpenCode agents. Spawn the agent it names in place of `general`, one per entry for `arena runners` and `interrogate reviewers`. `arena cross-judge pool` lists judges in order of preference: spawn only the first whose agent file's `model` is from a vendor other than this session's. A missing file or line, `inherit-parent` or `auto` → agent `general`. Never pass a model or a Cursor slug.
- `AskQuestion` → the `question` tool. Todo list → keep it in your reply.
- Run another pstack or cursor-team-kit skill (`/name`, "the **name** skill") → load it with the `skill` tool by ID. Hidden skills still load by ID. If one does not, read its `SKILL.md` directly.
- `environment: "cloud"` → `tools.opencode.worktree_create` in Code Mode, then run the worker there.
- `~/.cursor/rules/*.mdc`, `CLAUDE.md` → `AGENTS.md`. Cursor-only features (Automations, Bugbot, cloud agent dashboards) → skip with one line, as the adapter says.

$ARGUMENTS
