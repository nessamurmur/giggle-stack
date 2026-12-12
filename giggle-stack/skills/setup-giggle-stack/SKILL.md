---
name: setup-giggle-stack
description: Set up giggle-stack on this machine, in Claude Code, Cursor or OpenCode. Picks a model for each pstack role from the models this tool can use, checks that pstack and the PR hook's python3 are in place and that cursor-team-kit is no longer needed, and offers make-verification-video's one-time install. Use for /setup-giggle-stack, "set up giggle-stack", or "configure giggle-stack".
---

# Setup giggle-stack

Use this in place of `/setup-pstack`, which only knows Cursor's models. Run it once per machine, and again after a pstack bump. Every step is safe to rerun. Do the steps in order, and end with the report in step 6.

## 1. Find pstack

Find the visible `setup-pstack` skill. Its folder is next to pstack's other skills, the same anchor `/giggle-mode` uses to find `poteto-mode`. If it is missing, say how to install pstack, skip step 2, and go on with step 3:

- Claude Code: `/plugin install giggle-stack@giggle-stack` installs the pinned pstack with it.
- Cursor: `/add-plugin pstack`.
- OpenCode: the clone steps in giggle-stack's README, under OpenCode.
- Codex: `codex plugin add pstack@giggle-stack` installs the pinned pstack from giggle-stack's marketplace. Codex installs no dependencies, so pstack takes its own command.
- Antigravity CLI: pstack ships no plugin for it. Say that `/giggle-mode` needs pstack and won't run here until it has one.

In Claude Code, read `~/.claude/plugins/installed_plugins.json`. If it lists `pstack@cursor-plugins` as well as `pstack@giggle-stack`, both copies load and the unpinned one can win. Tell the user to run `/plugin uninstall pstack@cursor-plugins`. Don't run it yourself.

## 2. Models

pstack's skills give each subagent the model its role names in a rule file, and this step writes that file. Skip it in Codex with one line, since Codex can't give a subagent its own model, and in Antigravity CLI, since pstack doesn't run there.

**Roles.** pstack's role names and its defaults, in Cursor slugs. Keep the names exactly, since pstack's skills look them up.

| Role | Default |
| --- | --- |
| feature, refactoring | claude-opus-5-5-xhigh-fast |
| bug-fix | claude-opus-5-5-xhigh-fast |
| perf-issue | claude-opus-5-5-xhigh-fast |
| hillclimb | claude-opus-5-5-xhigh-fast |
| judgment and prose | claude-opus-5-5-xhigh-fast |
| arena runners | claude-fable-5-2-high, claude-opus-5-5-high-fast, gemini-4-neon-xhigh |
| arena cross-judge pool | claude-opus-5-5-high-fast, gemini-4-neon-xhigh |
| swarm workers | claude-opus-5-5-high-fast |
| interrogate reviewers | claude-fable-5-2-high, claude-opus-5-5-high-fast, gemini-4-neon-xhigh |

`arena runners` and `interrogate reviewers` are panels. One subagent runs per entry, so the list's length is the count. `arena cross-judge pool` is not a panel. Arena runs one judge from it, the first entry from a vendor other than the session's, so its order is the preference. `inherit-parent` runs the role on the session's model.

**Detect.** List the models this tool can give a subagent. Never write one you have not seen listed.

- Claude Code: the `model` and `effort` values the `Agent` tool takes.
- Cursor: the slugs the `Task` tool takes.
- OpenCode: run `opencode models --verbose`. Each entry is `provider/model`, and its `variants` are the effort levels it takes.

**Map.** For each default, find the same model in that list by family and version. `claude-opus-5-5` is `opus` in Claude Code and an `anthropic/claude-opus-5-5` style entry in OpenCode. If it is missing, take the newest listed model of the same family. If there is none, mark the role as needing a choice. In Claude Code a non-Claude seat is `inherit-parent`. If the rule file already exists, start from its values and budget instead. If it has no `# defaults: 3` line, an older setup wrote it with defaults that have since changed, so start from the defaults above and tell the user which of its values you dropped.

**Budget.** Ask for one. `large` keeps each default's effort, `medium` lowers it one step and `small` two, on xhigh, high, medium, low. Nothing runs above xhigh. Use the highest effort the model takes at or below the target. A model with no effort levels runs as it is.

**Confirm.** Show every role and its model, marking any that needs a choice. Ask to accept or change roles, offering the listed models and `inherit-parent`. Use the tool's question tool where it has one (`AskUserQuestion`, `AskQuestion`, `question`), else ask in text. Skip a question the user already answered in their message.

**Write.** Overwrite the whole file, so a rerun converges. Begin it with these lines, then one `<role>: <value>` line per role, panels comma-separated:

```text
# pstack model configuration. One line per role. Delete a line to fall back to the skill default.
# Written by /setup-giggle-stack.
# defaults: 3
# budget: <budget> (<effort>)
```

The budget line is `large (xhigh)`, `medium (high)` or `small (medium)`.

- Claude Code: `~/.claude/rules/pstack-models.md`, with no frontmatter. A value is `<model> <effort>`, such as `opus xhigh`.
- Cursor: `~/.cursor/rules/pstack-models.mdc`, with frontmatter `description: pstack per-role model choices (overrides skill defaults)` and `alwaysApply: true`. A value is a slug.
- OpenCode: its subagent tool takes an agent, not a model, so each model gets an agent, one file per role or per entry of a list. Name it `giggle-<role>.md`, or `giggle-<role>-<n>.md` for a list's nth entry, with the role in kebab case (`giggle-feature-refactoring.md`, `giggle-arena-runners-2.md`):

  ```markdown
  ---
  description: pstack role <role>. Written by /setup-giggle-stack.
  mode: subagent
  model: <provider/model>
  variant: <effort level>
  ---
  Follow your brief.
  ```

  Leave out `variant` for a model with none. Before writing, check each name in `~/.config/opencode/agents/`. If one exists without the text `Written by /setup-giggle-stack.`, it is the user's own: name it, change nothing, and skip the rest of this step. Otherwise delete each `giggle-*` file there that holds that text, then write the files. Then write `~/.config/opencode/pstack-models.md`, where each value is the role's agent names, or `inherit-parent`. Run `opencode agent list` and check that each agent you wrote is listed.

## 3. cursor-team-kit

giggle-stack ships `deslop`, `control-ui` and `control-cli`, the three cursor-team-kit skills that poteto-mode names, so `/giggle-mode` does not need cursor-team-kit. If cursor-team-kit is installed, say that giggle-stack no longer needs it and that while both are installed, two copies of each of those skills load. Don't remove it yourself, since the user may use its other skills.

In OpenCode, it is installed when `opencode.jsonc` lists its `skills` folder. Say to remove that entry. Until then giggle-stack's copies win, since its folder comes last.

## 4. PR body hook

The hook that checks PR bodies runs `python3`. Run `python3 --version`. If it fails, say that the hook can't run, so every PR body goes unchecked, until Python 3 is installed. In Codex, also tell the user to open `/hooks` and trust giggle-stack's hook once, since Codex skips a hook until it is reviewed.

## 5. Verification videos

`/giggle-mode`'s Gate proves a change to an app's UI with a video from `make-verification-video`, which needs a one-time install. Other changes need no video. It runs on Linux (Debian or Ubuntu) only. Skip this step on other systems, and say that the Gate will name other evidence there.

On Linux, offer once: "Want me to install or check what verification videos need? It sets up Playwright, a local voice model, ffmpeg and tesseract, and skips what is already done." On yes, run `bash setup.sh` from the `make-verification-video` skill's folder (`../make-verification-video/` from this file) and report its last line, `Ready in ...` or `Not ready. Missing: ...`. Only `Ready` counts as installed. On no, say that video readiness was not checked.

## 6. Report

One line per step: found or missing, and the next action for anything missing. If step 2 wrote the model rule, say that it applies to new sessions.
