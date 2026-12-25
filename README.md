# giggle-stack

`/giggle-mode` builds on [pstack](https://github.com/cursor/plugins/tree/main/pstack) with Usefulness and Leave your pair more capable. `/walk-me-through` explains a decision through working code. `/try-it-out` lets you change an example and see the result. `/create-voice-skill` measures writing samples with stylometry to build a voice skill that delegates writing quality to pstack's `technical-writing`. `/giggle-squad` runs parallel giggle-mode workers from one conversation with you. `/go-deep` rewrites a prompt so the task is deeper, not bigger. `/pr-description` sets the body of every pull request, and a hook checks it. `make-verification-video` records a short narrated video that shows a change working, for a pull request or a review. `/setup-giggle-stack` sets all of it up on a new machine. `deslop`, `control-ui` and `control-cli` adapt the three cursor-team-kit skills that poteto-mode names, so cursor-team-kit is not needed. Use `/giggle-help` to choose a local skill or a [pstack command](#pstack-commands).

Official pstack stays installed. This repo does not copy pstack's principles, playbooks, or other skills.

## Requires

The official `pstack` plugin. pstack holds `poteto-mode` and `unslop`. giggle-stack ships `/deslop`, and `control-ui` and `control-cli` for proving UI and CLI changes, which poteto-mode names from cursor-team-kit ([credits](giggle-stack/skills/deslop/CREDITS.md)). Before a commit, `/giggle-mode` runs `unslop` on the prose and `deslop` on the diff. If you installed cursor-team-kit for giggle-stack, you can remove it.

## Install

- **Claude Code**. Run `/plugin marketplace add nessamurmur/giggle-stack`, then `/plugin install giggle-stack@giggle-stack`. This includes the pinned pstack.
- **Codex**. Run `codex plugin marketplace add nessamurmur/giggle-stack`, then `codex plugin add giggle-stack@giggle-stack` and `codex plugin add pstack@giggle-stack`. Codex needs both commands.
- **Cursor**. Run `/add-plugin pstack` and [import giggle-stack](#cursor-team-marketplace).
- **OpenCode**. Follow [the local setup](#opencode).
- **Antigravity CLI**. From a local clone, run `agy plugin install ./giggle-stack`. Giggle Mode also needs pstack.

Then run `/setup-giggle-stack` (`/giggle-stack:setup-giggle-stack` in Claude Code, `$giggle-stack:setup-giggle-stack` in Codex). It uses giggle-stack's own role defaults to pick a model and reasoning budget for each role from the models your tool lists, in Claude Code, Cursor and OpenCode. In OpenCode, whose subagent tool takes an agent rather than a model, it writes one agent per role to `~/.config/opencode/agents/giggle-*.md`, and `/giggle-mode` starts those. It then checks that pstack and the hook's `python3` are in place, says when cursor-team-kit is still installed, warns when Claude Code has loaded a second pstack, and offers to install what verification videos need. Rerun it after a giggle-stack or pstack update.

### pstack version

giggle-stack is tested on one pstack. The pstack entry in `.claude-plugin/marketplace.json` pins it, by cursor/plugins commit and pstack version. CI tests against that commit, and the eval in `evals/pstack-baseline-2026-12` ran on it. A newer pstack arrives as a pull request that moves the pin, after CI and the eval pass ([CONTRIBUTING.md](CONTRIBUTING.md#bumping-pstack)).

- **Claude Code** installs pstack from this marketplace, at the pinned commit, when you install giggle-stack. Uninstall `pstack@cursor-plugins` if you have it, or both copies load.
- **Cursor** has no way to pin a plugin version, so `/add-plugin pstack` installs the newest. A weekly CI job fails when cursor/plugins ships a pstack newer than the pin, so the gap shows up.

### Cursor team marketplace

Import this repo as a Team Marketplace (Teams or Enterprise). On Enterprise, a team admin does this.

1. Open Dashboard → Plugins & MCPs.
2. Under Team Marketplaces, click Add Marketplace.
3. Choose Import from Repo and paste `https://github.com/nessamurmur/giggle-stack`.
4. Review the detected plugin, `giggle-stack`.
5. Under Marketplace Settings, set Marketplace Access. Turn on Auto Refresh if you want pushes to `main` to update the listing. Save.
6. Set the plugin to Default Off, Default On, or Required.

Default Off: each person installs `giggle-stack` from the team marketplace. Default On and Required install it for the group.

The marketplace install hasn't been verified yet and will be checked after merge, by re-importing or refreshing it in the dashboard. Until then, Grok Bot uses a shared-skills copy of giggle-mode and principle-usefulness.

### OpenCode

OpenCode (2.x) loads the skills from local clones and the rest from one plugin, `giggle-stack/opencode/`. The plugin adds commands for giggle-stack and any cursor-team-kit skills you keep. Each command attaches its skill to your prompt. A command that already exists keeps its name. The PR body hook needs `python3`.

Clone giggle-stack, the separate HTML plugin, and pstack at the pinned commit:

```sh
git clone https://github.com/nessamurmur/giggle-stack ~/src/giggle-stack
git clone https://github.com/nessamurmur/opencode-show-html ~/src/opencode-show-html
git clone --filter=blob:none --sparse https://github.com/cursor/plugins ~/src/cursor-plugins
git -C ~/src/cursor-plugins sparse-checkout set harness/pstack
git -C ~/src/cursor-plugins checkout "$(jq -r '.plugins[] | select(.name == "pstack") | .source.sha' ~/src/giggle-stack/.claude-plugin/marketplace.json)"
```

Then add this to `~/.config/opencode/opencode.jsonc`:

```jsonc
{
  // Later entries win on duplicate skill IDs, so giggle-stack comes last.
  "skills": [
    "~/src/cursor-plugins/harness/pstack/claude-code/skills",
    "~/src/giggle-stack/giggle-stack/skills",
  ],
  // OpenCode resolves a relative plugin path from this file. Use the absolute path of your clone.
  "plugins": [
    "/path/to/giggle-stack/giggle-stack/opencode",
    "/path/to/opencode-show-html",
  ],
  "experimental": { "mcp_apps": true },
}
```

The separate [opencode-show-html](https://github.com/nessamurmur/opencode-show-html) plugin registers a direct `show-html_show_html` tool and a `show-html` fenced-block renderer for OpenCode Desktop 2.5.1+. Check the **running service** with `opencode api get /api/info` before setup; a desktop app on 2.5.1 can still be connected to an older service. The tool's MCP App needs `experimental.mcp_apps`; do not call it through Code Mode's `execute`, which hides the app metadata. The paired phone web UI does not render either hook. `/try-it-out` can provide a self-contained HTML file, but a host-local path is not a phone-accessible link. Pull the plugin clone to update it. The Git-package spec failed in the tested 2.5.1 setup, so use the local path.

OpenCode picks up the config change and new skills without a restart. To move to a new pin, pull giggle-stack and run the last `checkout` line again. When a pull changes `giggle-stack/opencode/`, run `opencode service restart`, since the running service keeps the plugin code it loaded.

## Use

In chat:

```text
/giggle-mode
```

The agent loads pstack's `poteto-mode` and follows it (principles, triggers, playbooks, subagents). It adds Usefulness and Leave your pair more capable under Core, after Experience First. Agents it starts read giggle-stack's own worker rules (`giggle-stack/skills/giggle-mode/worker.md`) in place of poteto-mode's. Every PR body uses the pr-description headings, including in poteto-mode's Opening a PR playbook.

```text
/giggle-squad
Add search and an export button to the reports page.
```

`/giggle-squad` makes the agent a coordinator, and you talk only to it. It interviews you one question at a time until you agree on a done line, then shows a table of parallel tasks with the model and effort each worker gets. Once you approve the table, it starts one `/giggle-mode` worker per task, each in its own worktree, and asks you the questions only you can answer. It shows you each worker's evidence, with a video when a task changes an app's UI, then merges the PRs, lists the friction the run hit with a test, hook or script that would prevent each one, and removes the run's worktrees. Approving the table is your go-ahead to merge its PRs once their evidence passes and CI is green. It runs only when you type it. In Codex, type `$giggle-squad`. Its ablation eval is in `evals/giggle-squad-2026-12/`, and a second eval on a five-part task, scored on what it promises, is in `evals/giggle-squad-v2-2026-12/`.

```text
/go-deep
Explain how this feature works.
```

`/go-deep` rewrites the prompt you give it so the task is deeper, not bigger. It asks what a top professional would do, which raw material they would start from, which methods and tools they would use, and what independent evidence would show the result is right. It shows you the rewritten prompt and waits for you to edit it or say run. It runs only when you type it. In Codex, type `$go-deep`.

`/go-deep` replaces pstack's `/sharpen`, which asks the same four questions. Use `/go-deep`. It also says to stop until you edit the prompt or say run, which `/sharpen` does not.

### Leave your pair more capable

```text
/walk-me-through
Our pager times out. Should we move the call so the next order event retries it?
```

The [walkthrough](giggle-stack/skills/walk-me-through/SKILL.md) starts with what a customer could experience. It points to the code behind that result and shows what would change the advice. A direct lookup stays short. [How we check collaboration](evals/collaboration/PREREG.md) explains the follow-up.

Giggle-mode uses the local workflow for ordinary explanations. Explicit `/teach`, `/how` and `/why` commands still run pstack's skills. Investigations can still use upstream history checks. See the [worked example and pilot results](evals/collaboration/RESULTS.md).

### Interactive explanations

```text
/try-it-out
My PR says "Easy to undo" and the hook still blocks it. Let me move that line between Summary and Risk.
```

In Codex, use `$giggle-stack:try-it-out`. Ask for an interactive explainer, an inline HTML prototype, a teaching game or an animation that shows how something works. A walkthrough can also choose it when changing an input or watching events unfold helps.

Codex can render the example inline with OpenAI's Visualize skill. OpenCode Desktop can show it inline with the separate `opencode-show-html` plugin; the paired phone web UI needs a self-contained HTML file opened separately. If chat can't run it, open the linked HTML file in a browser. Edit [the examples](giggle-stack/skills/try-it-out/SKILL.md#choose-the-experience) to teach giggle-stack what helps you understand a problem.

### Voice skills

```text
/create-voice-skill
Build a skill for Alice's voice using her posts in docs/blog/ and her recent PR descriptions.
```

In Codex, use `$giggle-stack:create-voice-skill`. Point it at local files, folders, git history, URLs, or pasted writing samples. It measures the corpus with [stylometry.py](giggle-stack/skills/create-voice-skill/scripts/stylometry.py), delegates writing-quality rules to pstack's `technical-writing` and `unslop` skills, records only corpus-backed style overrides in the generated voice skill, and checks a calibration draft against the saved `profile.json` before finishing.

### pstack commands

Ask `/giggle-help` which command to use. It covers giggle-stack's own skills alongside the pstack commands, playbooks and principles we keep. In Claude Code use `/giggle-stack:giggle-help`, and in Codex use `$giggle-stack:giggle-help`.

The [command map](giggle-stack/pstack-commands.json) classifies each upstream skill except principles.

- `own` uses a local skill. Help keeps its name. The local guide reads the commands this plugin ships.
- `wrap` runs pstack's skill with [local rules](giggle-stack/skills/giggle-mode/pstack-command.md). For example, `/reflect` proposes plugin changes in this repository and waits for approval.
- `agent-only` stays available to workflows.
- `drop` stays out of giggle-stack.

### Verification videos

`make-verification-video` makes a 20 to 60 second narrated MP4 that shows a user doing the changed thing and seeing it work. An agent loads it when a change needs a video. It records a web page with Playwright, draws a cursor and a ripple at each click, narrates with Kokoro on the CPU, and holds each result for at least 2 seconds. Its `verify.py` checks the sound, the pacing, the captions, the ripples, and the screen text before anyone watches. It runs on Linux (Debian or Ubuntu) only. Run `giggle-stack/skills/make-verification-video/setup.sh` once. It needs Python 3, Node.js 20 or newer, `ffmpeg`, and `tesseract`.

## Usefulness

Usefulness is the tracer bullet from *The Pragmatic Programmer*: one thin thread through every part of the system, kept and grown, unlike a prototype. It says three things pstack does not:

- **Prod is the bar.** A thread counts when a user can run it end to end on prod.
- **Slice by what a user does.** Tickets and PRs are named as user outcomes, not layers.
- **Grow from real use.** What users do on prod aims the next change.

A chat app's first tracer is one hardcoded room with no auth, where a message one user posts on prod shows up for another.

## PR descriptions

`/pr-description` sets the body of a pull request or merge request to four sections: Why, Summary, Evidence, and Risk. It adapts Matt Pocock's `pr` skill. [CREDITS.md](giggle-stack/skills/pr-description/CREDITS.md) has the credits and licences.

A hook enforces it. The hook runs when an agent calls `gh pr create`, `gh pr edit`, `glab mr create`, `glab mr update`, or a GitHub or GitLab tool that creates or edits a pull request. It checks the body for the H2 headings (## Why, ## Summary, ## Evidence, ## Risk). It also checks that the ## Risk section answers "Can we undo it?" with Easy to undo, Hard to undo, or Can't undo. If one is missing, the hook blocks the call and tells the agent to load the skill and try again. If the hook cannot read the body, for example because the body comes from a variable, it allows the call. A crash also allows the call. The script is `giggle-stack/hooks/check-pr-body.py`. It needs `python3` and nothing else.

| Tool | Skill | Hook |
| --- | --- | --- |
| Antigravity CLI | Loads from the plugin (`giggle-stack/plugin.json`). | `giggle-stack/hooks.json` loads with the plugin. |
| Claude Code | Loads from the plugin as `giggle-stack:pr-description`. | `giggle-stack/hooks/hooks.json` loads with the plugin. |
| Codex | Loads from the plugin. | `giggle-stack/hooks/hooks.json`, named in `giggle-stack/.codex-plugin/plugin.json`. Codex skips a hook until you review it once. Open `/hooks` and trust it. |
| Cursor | Loads from the plugin. | `giggle-stack/hooks/cursor.json`, named in `giggle-stack/.cursor-plugin/plugin.json`. |
| Cursor cloud agents | Unconfirmed. | Use the project hook below. Cloud agents run hooks from the repository's `.cursor/hooks.json`. |
| OpenCode | Loads from the `skills` folders in `opencode.jsonc`. | `giggle-stack/opencode/index.js` runs it before shell calls and PR or MR tool calls. |

See [Install](#install) for each tool. The marketplace installs and Cursor hook remain unverified.

To turn the hook off, set `PR_DESCRIPTION_HOOK=off` in the environment. To see why the hook allowed a call it could not read, set `PR_DESCRIPTION_HOOK_LOG` to a file path.

Review the content yourself. The hook skips `gh api` calls.

### When the hook is not available

Cursor cloud agents run hooks from the repository's `.cursor/hooks.json`. Copy `check-pr-body.py` to `.cursor/hooks/` in the repository, and add this `.cursor/hooks.json`:

```json
{
  "version": 1,
  "hooks": {
    "beforeShellExecution": [
      {
        "command": "python3 .cursor/hooks/check-pr-body.py",
        "matcher": "(?:gh|glab)(?:\\s+\\S+)*?\\s+(?:pr|mr)\\s+(?:create|new|edit|update)\\b"
      }
    ]
  }
}
```

If a tool runs no hooks at all, add these two lines to the repository's `AGENTS.md` or `CLAUDE.md`:

```markdown
Write every pull request or merge request body with these H2 headings (## Why, ## Summary, ## Evidence, ## Risk).
Under Risk, answer "Can we undo it?" with easy to undo, hard to undo, or can't undo, and say why in one sentence.
```

## Layout

```text
CHANGELOG.md
.cursor-plugin/marketplace.json
.claude-plugin/marketplace.json
giggle-stack/plugin.json
giggle-stack/pstack-commands.json
giggle-stack/hooks.json
giggle-stack/.cursor-plugin/plugin.json
giggle-stack/.codex-plugin/plugin.json
giggle-stack/hooks/
giggle-stack/opencode/
giggle-stack/skills/
eval
evals/
.agents/skills/
.claude/skills/
tests/
scripts/
.github/workflows/
```

`.agents/skills/` holds skills for working on this repo, which the plugin does not ship. `verify-giggle-stack` drives the plugin in a real headless Claude Code session to prove a change works. `prove-pr-hook-parser` checks that the PR body hook judges the body bash will actually pass to `gh`, across thousands of generated commands. `.claude/skills/` links to them, so Claude Code finds them too.

Run `./eval check` to exercise the grader and quota guard or `./eval report` to see the saved results. [Run an eval](evals/README.md) covers setup and Elixir replay. [Migrating a pstack rule](evals/MIGRATION.md) explains how to try a replacement before changing the plugin. The [pstack upgrade gate](CONTRIBUTING.md#bumping-pstack) still uses `pstack-baseline-2026-12`.

Each dated evaluation folder has a pre-registration (PREREG.md) and results (RESULTS.md). `pstack-baseline-2026-12` compares giggle-stack with stock pstack and sets the bar a change to the pstack layer must clear. Its `harness.py` reruns it with a new arm. `giggle-squad-2026-12` compares `/giggle-squad` with `/giggle-mode` alone on two multi-part tasks from this repo's history, with a simulated user answering both. `routing-2026-12` checks that giggle-stack opens the right skill, playbook or wrapper at the right point in a task as reliably as stock pstack, from the transcripts, with no judge.

CI runs the checks in `.github/workflows/`, ported from the ones [cursor/plugins](https://github.com/cursor/plugins) runs on pstack. They check out cursor/plugins at `PSTACK_REF` to read Cursor's manifest schemas and the pstack that giggle-mode builds on. [CONTRIBUTING.md](CONTRIBUTING.md) runs them locally.

Same split as [cursor/plugins](https://github.com/cursor/plugins): marketplace manifest at the repo root, plugin manifest inside the plugin directory, skills at `skills/<name>/SKILL.md`.

## License

MIT. New material copyright NJ. pstack-derived material remains copyright Lauren Tan. `pr-description` adapts material copyright Matt Pocock and HumanLayer. See [LICENSE](LICENSE) and [CREDITS.md](giggle-stack/skills/pr-description/CREDITS.md).
