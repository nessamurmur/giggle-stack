---
name: setup-giggle-stack
description: "Use for /setup-giggle-stack or to configure giggle-stack. Check pstack and PR hooks, configure giggle-stack role models where supported and offer video setup."
---

# Setup giggle-stack

Run these steps in order on a new machine or after a giggle-stack or pstack update.

## 1. Check pstack and OpenCode HTML

Find pstack's skills folder in the prompt or via the visible `setup-pstack` skill so `/giggle-mode` can read `../poteto-mode/SKILL.md`. If pstack is missing, give the install command for this tool and note that `/giggle-mode` needs it, then continue to step 2.

- Claude Code. `/plugin install giggle-stack@giggle-stack` includes the pinned pstack.
- Cursor. `/add-plugin pstack`.
- OpenCode. Follow the clone steps under OpenCode in giggle-stack's README.
- Codex. Install pstack separately with `codex plugin add pstack@giggle-stack`.
- Antigravity CLI. Explain that `/giggle-mode` requires pstack, which lacks a plugin here.

In Claude Code, read `~/.claude/plugins/installed_plugins.json`. If it lists `pstack@cursor-plugins` as well as `pstack@giggle-stack`, both copies load and the unpinned one can win. Tell the user to run `/plugin uninstall pstack@cursor-plugins`. Don't run it yourself.

In OpenCode, run `opencode api get /api/info` and check the running service's `version` before offering HTML setup. If it is older than 2.5.1, explain that inline HTML needs a service upgrade and leave the HTML-specific config unchanged. Otherwise check for the separate `opencode-show-html` clone, its local path in `plugins`, and `experimental.mcp_apps: true` in `~/.config/opencode/opencode.json(c)`. If anything is missing, offer to clone it and add the entry and flag shown in the README's OpenCode setup, preserving all other config. This installs the direct HTML tool and desktop fenced-block renderer together. Say that the paired web UI cannot render them inline in OpenCode 2.5.1. Do not use the Git-package spec; it failed in the tested 2.5.1 setup.

## 2. Models

Skip this step in Codex and Antigravity CLI. Say why. Codex uses the session model and Antigravity lacks a per-role model rule.

Use giggle-stack's own defaults below as the starting table (do not read `setup-pstack`):

```text
# defaults: giggle-1
# budget: large (xhigh)
feature, refactoring: claude-opus-5-5-xhigh-fast
bug-fix: claude-opus-5-5-xhigh-fast
perf-issue: claude-opus-5-5-xhigh-fast
hillclimb: claude-opus-5-5-xhigh-fast
judgment and prose: claude-opus-5-5-xhigh-fast
arena runners: claude-fable-5-2-high, claude-opus-5-5-high-fast, gemini-4-neon-xhigh
arena cross-judge pool: claude-opus-5-5-high-fast, gemini-4-neon-xhigh
swarm workers: claude-opus-5-5-high-fast
interrogate reviewers: claude-fable-5-2-high, claude-opus-5-5-high-fast, gemini-4-neon-xhigh
```

`arena runners` and `interrogate reviewers` are panels. One subagent runs per entry, so the list's length is the count. `arena cross-judge pool` is not a panel. Arena runs one judge from it, the first entry from a vendor other than the session's, so its order is the preference. `inherit-parent` (and `auto` in Cursor) runs the role on the session's model and never judges in `arena cross-judge pool`.

**Detect.** List the models this tool can give a subagent. Never write one you have not seen listed.

- Claude Code: the `model` and `effort` values the `Agent` tool takes.
- Cursor: the slugs the `Task` tool takes.
- OpenCode: run `opencode models --verbose`. Each entry is `provider/model`, and its `variants` are the effort levels it takes.

**Map.** For each default, find the same model in that list by family and version. Fable (`claude-fable-*`) is its own family, separate from `claude-opus-*` and `claude-sonnet-*`, so a missing Fable seat never silently falls back to Opus. `claude-opus-5-5` is `opus` in Claude Code and an `anthropic/claude-opus-5-5` style entry in OpenCode. In Cursor, every Opus 5.5 value keeps its `-fast` suffix (`claude-opus-5-5-<effort>-fast`), while Fable 5.2 and Gemini have no `-fast` suffix. If a model is missing, take the newest listed model of the same family. If there is none, mark the role as needing a choice. In Claude Code a non-Claude seat is `inherit-parent`. If the rule file already exists and its `# defaults:` line is `giggle-1` or `3` (the previous giggle-stack rule format), carry forward its valid role values and budget into the proposal, filling any missing roles from the defaults above, and write `# defaults: giggle-1` after confirmation. If its `# defaults:` line is missing or another version, start from the defaults above and tell the user which values you dropped.

**Budget.** Ask for one. `large` keeps each default's effort, `medium` lowers it one step and `small` two, on xhigh, high, medium, low. Nothing runs above xhigh. Use the highest effort the model takes at or below the target. A model with no effort levels runs as it is.

**Confirm.** Show every role and its model, marking any that needs a choice. Ask to accept or change roles, offering the listed models plus `inherit-parent` (and `auto` in Cursor). Use the tool's question tool where it has one (`AskUserQuestion`, `AskQuestion`, `question`), else ask in text. Skip a question the user already answered in their message.

**Write.** Overwrite the whole file, so a rerun converges. Begin it with these lines, then one `<role>: <value>` line per role, panels comma-separated:

```text
# giggle-stack model configuration. One line per role. Delete a line to fall back to the skill default.
# Written by /setup-giggle-stack.
# defaults: giggle-1
# budget: <budget> (<effort>)
```

The budget line is `large (xhigh)`, `medium (high)` or `small (medium)`.

- Claude Code: `~/.claude/rules/pstack-models.md`, with no frontmatter. A value is `<model> <effort>`, such as `opus xhigh`.
- Cursor: `~/.cursor/rules/pstack-models.mdc`, with frontmatter `description: giggle-stack per-role model choices (overrides skill defaults)` and `alwaysApply: true`. A value is a slug.
- OpenCode: its subagent tool takes an agent, not a model, so each model gets an agent, one file per role or per entry of a list. Name it `giggle-<role>.md`, or `giggle-<role>-<n>.md` for a list's nth entry, with the role in kebab case (`giggle-feature-refactoring.md`, `giggle-arena-runners-2.md`):

  ```markdown
  ---
  description: giggle-stack role <role>. Written by /setup-giggle-stack.
  mode: subagent
  model: <provider/model>
  variant: <effort level>
  ---
  Follow your brief.
  ```

  Leave out `variant` for a model with none. Before writing, check each name in `~/.config/opencode/agents/`. If one exists without the text `Written by /setup-giggle-stack.`, it is the user's own: name it, change nothing, and skip the rest of this step. Otherwise delete each `giggle-*` file there that holds that text, then write the files. Then write `~/.config/opencode/pstack-models.md`, where each value is the role's agent names, or `inherit-parent`. Run `opencode agent list` and check that each agent you wrote is listed.

## 3. cursor-team-kit

If cursor-team-kit is installed, report duplicate copies of `deslop`, `control-ui` and `control-cli`. Leave it installed. In OpenCode suggest removing its skills entry from `opencode.jsonc`.

## 4. PR body hook

Run `python3 --version`. If it fails, explain that PR bodies go unchecked until Python 3 is installed. In Codex, ask the user to review and trust the giggle-stack hook in `/hooks`.

## 5. Verification videos

Skip this step outside Linux. Explain that the Gate accepts other evidence there.

On Linux, offer once: "Want me to install or check what verification videos need? It sets up Playwright, a local voice model, ffmpeg and tesseract, and skips what is already done." On yes, run `bash setup.sh` from the `make-verification-video` skill's folder (`../make-verification-video/` from this file) and report its last line, `Ready in ...` or `Not ready. Missing: ...`. Only `Ready` counts as installed. On no, say that video readiness was not checked.

## 6. Report

One line per step: found or missing, and the next action for anything missing. If step 2 wrote the model rule, say that it applies to new sessions.
