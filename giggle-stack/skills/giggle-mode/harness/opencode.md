# pstack in OpenCode

Read this adapter once per session in place of pstack's Claude Code adapter. Resolve `<pstack>` two levels above poteto-mode's directory. Report and omit unmapped fields. Respect each tool's schema.

## Tools

| Cursor | OpenCode |
| --- | --- |
| `Task` | The `subagent` tool. |
| `AskQuestion` | The `question` tool. |
| Open a todolist, or copy steps into the todolist tool | Keep the list in your reply and update it at each phase. |
| Run another pstack skill (`/<name>` or "the **name** skill") | Load it with the `skill` tool by ID. Hidden skills still load by ID. If one does not, read `<pstack>/skills/<name>/SKILL.md`. For commands a user can type, follow the [command map](../../../pstack-commands.json). |
| An inline example or widget (`show_widget`, a Visualize render) | With `opencode-show-html` installed, call `show-html_show_html` directly with self-contained HTML. The MCP App renders in OpenCode Desktop; the paired web UI gets text. For phone readers, offer a self-contained file, but call it delivered only after checking they can retrieve it on that device. |
| `Grep`, `Glob` | The `glob` tool, or `shell` with `rg`. |

## Subagent fields

| Cursor | OpenCode |
| --- | --- |
| `subagent_type: generalPurpose` | Agent `general`, or the role's agent from Models. |
| `poteto-agent`, `comment-sicko` | Agent `general`, or the role's agent from Models. The brief's first line is the `worker.md` line. The second tells it to read `<pstack>/agents/<name>.md` as its instructions. |
| The `model:` line in `poteto-agent`'s file | It holds a Cursor slug. Never pass it. Choose the agent from Models. |
| `readonly: true` | Agent `explore` when no role agent is set. When the step also selects a role agent from Models (such as `arena cross-judge pool`), spawn that role agent so it keeps its configured model. In both cases, the brief says "do not edit files", and you check `git status` afterward. |
| `readonly: false` | Agent `general`. |
| `environment: "cloud"` | A git worktree of its own for each worker that writes: run `git worktree add -b <branch> <dir> <ref>` with `shell`, with a new branch name, since git refuses a branch that another worktree has checked out, then give the worker the absolute `<dir>`. A subagent starts in your directory, so the brief says to run every read, edit, shell command and git command in `<dir>`. Check afterward that your own checkout is unchanged. |
| `environment: "local"` | Omit. |
| `cloud_base_branch: <b>` | Start the worktree from `<b>`: `git worktree add -b <branch> <dir> <b>`, with a new branch name. |
| `run_in_background: true` | Omit. A subagent runs in the background and reports back when it finishes. |
| `resume` | Spawn a new agent and paste the earlier result into its brief. |
| `file_attachments` | List the paths in the brief. |

## Models

| Cursor | OpenCode |
| --- | --- |
| `claude-<family>-<version>-<effort>[-fast]`, such as `claude-opus-5-5-xhigh` | Never pass a slug. Spawn the role's agent from the rule below. |
| A `gemini-*` or other non-Claude slug | Never pass it. Spawn the role's agent, or `general`. |
| `auto` or `inherit-parent` | Agent `general`. |
| The `pstack-models.mdc` rule, `~/.cursor/rules/pstack-models.mdc` | `~/.config/opencode/pstack-models.md`. Read it. Each role's line names OpenCode agents or `inherit-parent`: spawn the named agent in place of `general` (or `general` for `inherit-parent`), one per entry for `arena runners` and `interrogate reviewers`. `arena cross-judge pool` lists judges in order of preference: skip `inherit-parent`, and spawn only the first named agent whose agent file's `model` is from a vendor other than this session's. If the file or the role's line is missing, use agent `general`. |
| A role value `<model> <effort>`, such as `opus high` | The rule names agents, not models. An older file with such a value: use `general`, and tell the user once to rerun `/setup-giggle-stack`. |

## setup-pstack

Use `/setup-giggle-stack` to write OpenCode agents and model rules.

## Paths

| Cursor | OpenCode |
| --- | --- |
| `.cursor/skills/`, `~/.cursor/skills/` | The `skills` folders listed in `~/.config/opencode/opencode.jsonc`. |
| `~/.cursor/plugins/`, `.cursor-plugin/plugin.json` | Find pstack from poteto-mode's base directory, as `<pstack>` above. |
| `.cursor/rules/*.mdc`, always-applied rules | `AGENTS.md`. OpenCode never reads `.mdc` files. The model rule is the exception. See Models. |
| `https://github.com/cursor/plugins/blob/main/pstack/<path>` | `<pstack>/<path>` when that file exists. Read the local copy and never fetch it. Give the user the URL when they need a link. |
| Transcripts in `~/.cursor/projects/<slug>/agent-transcripts/` | `opencode session list` shows this project's sessions, newest first. `opencode session export <id>` prints one as JSON. |

## Cursor-only features

OpenCode has no Cursor Automations, Bugbot, Cursor cloud agents, or built-in PR tool. When a step needs one, put one line in your reply, `Skipped in OpenCode: <step>. <reason>.`, then go on to the next step. Do not stop, ask, or retry. When a later step needs what the skipped step made, such as a URL or a key, leave a placeholder and name it in the line.

| Cursor | OpenCode |
| --- | --- |
| Cursor Automations: routines, `update_state` routine calls, `api2.cursor.sh/automations` webhooks, routine wakes, and `SendToUser` secret requests | Skip with the line. |
| Bugbot | Bugbot comments on a GitHub PR are ordinary review threads, so triage them with the forge command that the step gives. Skip a step that starts, waits for, or configures Bugbot when the PR has no Bugbot check or comment. |
| Cursor cloud agents | `environment: "cloud"` maps to a worktree, as in Subagent fields. Skip a step that needs the cloud agent itself, such as its dashboard status or its own machine. |
| A built-in PR tool | Use the forge command that the step gives, such as `gh pr create`. That is not a skip, so write no line. |
