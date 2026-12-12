# giggle-stack

`/giggle-mode` builds on [pstack](https://github.com/cursor/plugins/tree/main/pstack) with Usefulness and Leave your pair more capable. `/walk-me-through` explains a decision through working code. `/giggle-squad` runs parallel giggle-mode workers from one conversation with you. `/go-deep` rewrites a prompt so the task is deeper, not bigger. `/pr-description` sets the body of every pull request, and a hook checks it. `make-verification-video` records a short narrated video that shows a change working, for a pull request or a review. `/setup-giggle-stack` sets all of it up on a new machine. `deslop`, `control-ui` and `control-cli` are copies of the three cursor-team-kit skills that poteto-mode names, so cursor-team-kit is not needed. Each of the [pstack commands you type](#pstack-commands), such as `/why`, `/ketchup` and `/swarm`, has a giggle-stack entry point that runs pstack's skill with giggle-stack's rules.

Official pstack stays installed. This repo does not copy pstack's principles, playbooks, or other skills.

## Requires

The official `pstack` plugin. pstack holds `poteto-mode` and `unslop`. giggle-stack ships `/deslop`, and `control-ui` and `control-cli` for proving UI and CLI changes, which poteto-mode names from cursor-team-kit ([credits](giggle-stack/skills/deslop/CREDITS.md)). Before a commit, `/giggle-mode` runs `unslop` on the prose and `deslop` on the diff. If you installed cursor-team-kit for giggle-stack, you can remove it.

## Install

Install pstack from the Cursor marketplace, and leave it installed:

```text
/add-plugin pstack
```

Then run `/setup-giggle-stack` (`/giggle-stack:setup-giggle-stack` in Claude Code, `$setup-giggle-stack` in Codex) in place of `/setup-pstack`, which only knows Cursor's models. It picks a model and reasoning budget for each pstack role from the models your tool lists, in Claude Code, Cursor and OpenCode. In OpenCode, whose subagent tool takes an agent rather than a model, it writes one agent per role to `~/.config/opencode/agents/giggle-*.md`, and `/giggle-mode` starts those. It then checks that pstack and the hook's `python3` are in place, says when cursor-team-kit is still installed, warns when Claude Code has loaded a second pstack, and offers to install what verification videos need. Rerun it after a pstack bump.

### pstack version

giggle-stack is tested on one pstack. The pstack entry in `.claude-plugin/marketplace.json` pins it, by cursor/plugins commit and pstack version. CI tests against that commit, and the eval in `evals/pstack-baseline-2026-12` ran on it. A newer pstack arrives as a pull request that moves the pin, after CI and the eval pass ([CONTRIBUTING.md](CONTRIBUTING.md#bumping-pstack)).

- **Claude Code** installs pstack from this marketplace, at the pinned commit, when you install giggle-stack. Uninstall `pstack@cursor-plugins` if you have it, or both copies load.
- **Cursor** has no way to pin a plugin version, so `/add-plugin pstack` installs the newest. A weekly CI job fails when cursor/plugins ships a pstack newer than the pin, so the gap shows up.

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

OpenCode (2.x) loads the skills from local clones and the rest from one plugin, `giggle-stack/opencode/`. The plugin adds `/giggle-mode`, `/giggle-squad`, `/go-deep`, `/pr-description` and `/setup-giggle-stack`, and runs the PR body hook. OpenCode does not make skills into slash commands, so the plugin also adds one for each giggle-stack skill without its own command, each pstack skill in the `wrap` group of [`pstack-commands.json`](#pstack-commands), and each cursor-team-kit skill if you keep it, such as `/deslop`, `/ketchup` and `/why`. Each one attaches its skill to your prompt, as typing `@ketchup` does. It leaves out the pstack skills that giggle-stack replaces or that only agents load, such as `/poteto-mode` and `/setup-pstack`, and keeps any command that already has the name. The plugin has no dependencies. The hook needs `python3`.

Clone giggle-stack, and pstack at the pinned commit:

```sh
git clone https://github.com/nessamurmur/giggle-stack ~/src/giggle-stack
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
  "plugins": ["/path/to/giggle-stack/giggle-stack/opencode"],
}
```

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

### pstack commands

Every command you type comes from giggle-stack. pstack keeps what only agents load: poteto-mode, its playbooks and principles, and the skills poteto-mode runs for you. [`giggle-stack/pstack-commands.json`](giggle-stack/pstack-commands.json) sorts every pstack skill but the principles into four groups:

- `own`: giggle-stack has its replacement, such as `/giggle-mode` for `/poteto-mode`.
- `wrap`: you may type it. giggle-stack ships a command of the same name that runs pstack's copy with giggle-stack's rules ([`pstack-command.md`](giggle-stack/skills/giggle-mode/pstack-command.md)): giggle's OpenCode adapter, the `worker.md` line for every agent it starts, and pr-description PR bodies. It names giggle-stack's commands where pstack's text names pstack's, such as `/setup-giggle-stack` in place of `/setup-pstack`, and a command that edits skills, such as `/reflect`, `/correct` or `/automate-me`, changes the giggle-stack repository through a pull request, never an installed plugin. It reads pstack's copy straight from where giggle-stack installed it: in Claude Code from the plugin cache beside giggle-stack, and in OpenCode from the folder the plugin's command puts in the prompt.
- `agent-only`: poteto-mode runs it when a step needs it.
- `drop`: not offered.

In OpenCode, the plugin offers a command only for the `wrap` group. Claude Code still lists pstack's own next to giggle-stack's, such as `/pstack:why` and `/giggle-stack:why`. A contract test fails when a pstack bump brings a skill the table doesn't sort.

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

Install in Antigravity CLI from a local clone with `agy plugin install ./giggle-stack` (alongside `pstack`). Install in Claude Code with `/plugin marketplace add nessamurmur/giggle-stack`, then `/plugin install giggle-stack@giggle-stack`, which also installs the pinned pstack. Install in Codex with `codex plugin marketplace add nessamurmur/giggle-stack`, then `codex plugin add giggle-stack@giggle-stack` and `codex plugin add pstack@giggle-stack`, which installs the pinned pstack. Codex installs no dependencies, so pstack takes its own command. Install in OpenCode as [OpenCode](#opencode) says. The hook blocks a body that skips the H2 headings (## Why, ## Summary, ## Evidence, ## Risk) or the undo answer, or that links to an agent conversation, in Antigravity CLI, Claude Code, Codex, and OpenCode. The marketplace installs and the Cursor hook are untested.

To turn the hook off, set `PR_DESCRIPTION_HOOK=off` in the environment. To see why the hook allowed a call it could not read, set `PR_DESCRIPTION_HOOK_LOG` to a file path.

The hook does not check `gh api` calls. It checks that the H2 headings (## Why, ## Summary, ## Evidence, ## Risk) and the undo answer exist, not that the content is good.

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
giggle-stack/hooks/check-pr-body.py
giggle-stack/hooks/hooks.json
giggle-stack/hooks/cursor.json
giggle-stack/opencode/index.js
giggle-stack/opencode/index.test.mjs
giggle-stack/opencode/commands/giggle-mode.md
giggle-stack/opencode/commands/giggle-squad.md
giggle-stack/opencode/commands/go-deep.md
giggle-stack/opencode/commands/pr-description.md
giggle-stack/opencode/commands/setup-giggle-stack.md
giggle-stack/skills/control-cli/SKILL.md
giggle-stack/skills/control-cli/CREDITS.md
giggle-stack/skills/control-ui/SKILL.md
giggle-stack/skills/control-ui/CREDITS.md
giggle-stack/skills/deslop/SKILL.md
giggle-stack/skills/deslop/CREDITS.md
giggle-stack/skills/giggle-mode/SKILL.md
giggle-stack/skills/giggle-mode/worker.md
giggle-stack/skills/giggle-mode/pstack-command.md
giggle-stack/skills/giggle-mode/agents/openai.yaml
giggle-stack/skills/giggle-mode/harness/opencode.md
giggle-stack/skills/giggle-squad/SKILL.md
giggle-stack/skills/giggle-squad/agents/openai.yaml
giggle-stack/skills/go-deep/SKILL.md
giggle-stack/skills/go-deep/agents/openai.yaml
giggle-stack/skills/make-verification-video/SKILL.md
giggle-stack/skills/make-verification-video/reference.md
giggle-stack/skills/make-verification-video/setup.sh
giggle-stack/skills/make-verification-video/fixture/app/
giggle-stack/skills/make-verification-video/fixture/long.json
giggle-stack/skills/make-verification-video/fixture/sample.json
giggle-stack/skills/make-verification-video/scripts/build.py
giggle-stack/skills/make-verification-video/scripts/make_video.sh
giggle-stack/skills/make-verification-video/scripts/record.mjs
giggle-stack/skills/make-verification-video/scripts/record.test.mjs
giggle-stack/skills/make-verification-video/scripts/test_fixes.py
giggle-stack/skills/make-verification-video/scripts/timing.json
giggle-stack/skills/make-verification-video/scripts/tts.py
giggle-stack/skills/make-verification-video/scripts/verify.py
giggle-stack/skills/pr-description/SKILL.md
giggle-stack/skills/pr-description/examples.md
giggle-stack/skills/pr-description/CREDITS.md
giggle-stack/skills/principle-leave-your-pair-more-capable/SKILL.md
giggle-stack/skills/principle-leave-your-pair-more-capable/agents/openai.yaml
giggle-stack/skills/principle-usefulness/SKILL.md
giggle-stack/skills/principle-usefulness/agents/openai.yaml
giggle-stack/skills/setup-giggle-stack/SKILL.md
giggle-stack/skills/walk-me-through/SKILL.md
giggle-stack/skills/arena/
giggle-stack/skills/automate-me/
giggle-stack/skills/blast-radius/
giggle-stack/skills/bro/
giggle-stack/skills/correct/
giggle-stack/skills/create-verification-skill/
giggle-stack/skills/how/
giggle-stack/skills/in-your-own-words/
giggle-stack/skills/interrogate/
giggle-stack/skills/ketchup/
giggle-stack/skills/maintain-verification-skill/
giggle-stack/skills/no-prose/
giggle-stack/skills/poteto-help/
giggle-stack/skills/recall/
giggle-stack/skills/reflect/
giggle-stack/skills/reframe/
giggle-stack/skills/swarm/
giggle-stack/skills/teach/
giggle-stack/skills/why/
eval
evals/README.md
evals/quota.mjs
evals/runner/
evals/collaboration/
evals/PILOT.md
evals/MIGRATION.md
evals/domain-effects/
evals/allocation-2026-12/
evals/ablation-2026-12/
evals/giggle-squad-2026-12/
evals/giggle-squad-v2-2026-12/
evals/pstack-baseline-2026-12/
evals/routing-2026-12/
.agents/skills/verify-giggle-stack/
.agents/skills/prove-pr-hook-parser/
.claude/skills/
tests/
scripts/validate-plugins.mjs
scripts/check-docs.mjs
.github/workflows/
```

`.agents/skills/` holds skills for working on this repo, which the plugin does not ship. `verify-giggle-stack` drives the plugin in a real headless Claude Code session to prove a change works. `prove-pr-hook-parser` checks that the PR body hook judges the body bash will actually pass to `gh`, across thousands of generated commands. `.claude/skills/` links to them, so Claude Code finds them too.

Run `./eval check` to exercise the grader and quota guard or `./eval report` to see the saved results. [Run an eval](evals/README.md) covers setup and Elixir replay. [Migrating a pstack rule](evals/MIGRATION.md) explains how to try a replacement before changing the plugin. The [pstack upgrade gate](CONTRIBUTING.md#bumping-pstack) still uses `pstack-baseline-2026-12`.

Each dated evaluation folder has a pre-registration (PREREG.md) and results (RESULTS.md). `pstack-baseline-2026-12` compares giggle-stack with stock pstack and sets the bar a change to the pstack layer must clear. Its `harness.py` reruns it with a new arm. `giggle-squad-2026-12` compares `/giggle-squad` with `/giggle-mode` alone on two multi-part tasks from this repo's history, with a simulated user answering both. `routing-2026-12` checks that giggle-stack opens the right skill, playbook or wrapper at the right point in a task as reliably as stock pstack, from the transcripts, with no judge.

CI runs the checks in `.github/workflows/`, ported from the ones [cursor/plugins](https://github.com/cursor/plugins) runs on pstack. They check out cursor/plugins at `PSTACK_REF` to read Cursor's manifest schemas and the pstack that giggle-mode builds on. [CONTRIBUTING.md](CONTRIBUTING.md) runs them locally.

Same split as [cursor/plugins](https://github.com/cursor/plugins): marketplace manifest at the repo root, plugin manifest inside the plugin directory, skills at `skills/<name>/SKILL.md`.

## License

MIT. New material copyright NJ. pstack-derived material remains copyright Lauren Tan. `pr-description` adapts material copyright Matt Pocock and HumanLayer. See [LICENSE](LICENSE) and [CREDITS.md](giggle-stack/skills/pr-description/CREDITS.md).
