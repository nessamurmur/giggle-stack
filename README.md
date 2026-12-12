# giggle-stack

`/giggle-mode` builds on [pstack](https://github.com/cursor/plugins/tree/main/pstack). It adds Usefulness and Leave your pair more capable. `/walk-me-through` explains a decision through working code. `/go-deep` sharpens a prompt. `/pr-description` sets the pull request format and a hook checks it. `make-verification-video` shows the change working with narration.

Official pstack and cursor-team-kit stay installed. This repo does not copy pstack's principles, playbooks, or other skills.

## Requires

The official `pstack` plugin and `cursor-team-kit`. pstack holds `poteto-mode` and `unslop`. cursor-team-kit holds `/deslop`. Before a commit, `/giggle-mode` runs `unslop` on the prose and `deslop` on the diff.

## Install

Install both from the Cursor marketplace, and leave them installed:

```text
/add-plugin pstack
/add-plugin cursor-team-kit
```

### pstack version

giggle-stack is tested on one pstack. The pstack entry in `.claude-plugin/marketplace.json` pins it, by cursor/plugins commit and pstack version. CI tests against that commit, and the eval in `evals/pstack-baseline-2026-12` ran on it. A newer pstack arrives as a pull request that moves the pin, after CI and the eval pass ([CONTRIBUTING.md](CONTRIBUTING.md#bumping-pstack)).

- **Claude Code** installs pstack from this marketplace, at the pinned commit, when you install giggle-stack. Uninstall `pstack@cursor-plugins` if you have it, or both copies load.
- **Cursor** has no way to pin a plugin version, so `/add-plugin pstack` installs the newest. A weekly CI job fails when cursor/plugins ships a pstack or cursor-team-kit newer than the pin, so the gap shows up.

Import this repo as a Team Marketplace (Teams or Enterprise). On Enterprise, a team admin does this.

1. Open Dashboard → Plugins & MCPs.
2. Under Team Marketplaces, click Add Marketplace.
3. Choose Import from Repo and paste `https://github.com/nessamurmur/giggle-stack`.
4. Review the detected plugin, `giggle-stack`.
5. Under Marketplace Settings, set Marketplace Access. Turn on Auto Refresh if you want pushes to `main` to update the listing. Save.
6. Set the plugin to Default Off, Default On, or Required.

Default Off: each person installs `giggle-stack` from the team marketplace. Default On and Required install it for the group.

The marketplace install hasn't been verified yet and will be checked after merge, by re-importing or refreshing it in the dashboard. Until then, Grok Bot uses a shared-skills copy of giggle-mode and principle-usefulness.

## Use

In chat:

```text
/giggle-mode
```

The agent loads pstack's `poteto-mode` with [local overrides](giggle-stack/skills/giggle-mode/SKILL.md). Workers read giggle-stack's own `giggle-mode/worker.md`. Every PR body uses the pr-description headings.

### Leave your pair more capable

```text
/walk-me-through
Our pager times out. Should we move the call so the next order event retries it?
```

The [walkthrough](giggle-stack/skills/walk-me-through/SKILL.md) starts with what a customer could experience. It points to the code behind that result and shows what would change the advice. A direct lookup stays short. [How we check collaboration](evals/collaboration/PREREG.md) explains the follow-up.

Giggle-mode uses the local workflow for ordinary explanations. You can still invoke pstack's teach, how and why explicitly. Investigations can still use upstream history checks. See the [worked example and pilot results](evals/collaboration/RESULTS.md).

```text
/go-deep
Explain how this feature works.
```

`/go-deep` rewrites the prompt you give it so the task is deeper, not bigger. It asks what a top professional would do, which raw material they would start from, which methods and tools they would use, and what independent evidence would show the result is right. It shows you the rewritten prompt and waits for you to edit it or say run.

### Verification videos

`make-verification-video` makes a 20 to 60 second narrated MP4 that shows a user doing the changed thing and seeing it work. An agent loads it when a change needs a video. It records a web page with Playwright, draws a cursor and a ripple at each click, narrates with Kokoro on the CPU, and holds each result for at least 2 seconds. Its `verify.py` checks the sound, the pacing, the captions, the ripples, and the screen text before anyone watches. It runs on Linux (Debian or Ubuntu) only. Run `giggle-stack/skills/make-verification-video/setup.sh` once. It needs Python 3, Node.js 20 or newer, `ffmpeg`, and `tesseract`.

## Usefulness

Build a skateboard, then a bicycle, then a car. The first slice is something a user can use on prod that day. Thicken what people touch. Cut what they never reach.

A chat app's first thread is one hardcoded room, no auth, and a posted message visible on prod. Plan tickets as threads, not layers. Each day's work, PR, or stack is one thread, and it is finished before a new layer starts.

## PR descriptions

`/pr-description` sets the body of a pull request or merge request to four sections: Why, Summary, Evidence, and Risk. It adapts Matt Pocock's `pr` skill. [CREDITS.md](giggle-stack/skills/pr-description/CREDITS.md) has the credits and licences.

A hook enforces it. The hook runs when an agent calls `gh pr create`, `gh pr edit`, `glab mr create`, `glab mr update`, or a GitHub or GitLab tool that creates or edits a pull request. It checks the body for the H2 headings (## Why, ## Summary, ## Evidence, ## Risk). It also checks that the ## Risk section answers "Can we undo it?" with Easy to undo, Hard to undo, or Can't undo. If one is missing, the hook blocks the call and tells the agent to load the skill and try again. If the hook cannot read the body, for example because the body comes from a variable, it allows the call. A crash also allows the call. The script is `giggle-stack/hooks/check-pr-body.py`. It needs `python3` and nothing else.

| Tool | Skill | Hook |
| --- | --- | --- |
| Claude Code | Loads from the plugin as `giggle-stack:pr-description`. | `giggle-stack/hooks/hooks.json` loads with the plugin. |
| Codex | Loads from the plugin. | `giggle-stack/hooks/hooks.json`, named in `.codex-plugin/plugin.json`. Codex skips a hook until you review it once. Open `/hooks` and trust it. |
| Cursor | Loads from the plugin. | `giggle-stack/hooks/cursor.json`, named in `.cursor-plugin/plugin.json`. |
| Cursor cloud agents | Unconfirmed. | Use the project hook below. Cloud agents run hooks from the repository's `.cursor/hooks.json`. |

Install in Claude Code with `/plugin marketplace add nessamurmur/giggle-stack`, then `/plugin install giggle-stack@giggle-stack`, which also installs the pinned pstack. Install in Codex with `codex plugin marketplace add nessamurmur/giggle-stack`, then `codex plugin add giggle-stack@giggle-stack`. The hook blocks a body that skips the H2 headings (## Why, ## Summary, ## Evidence, ## Risk) or the undo answer in Claude Code and Codex. The marketplace installs and the Cursor hook are untested.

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
giggle-stack/.cursor-plugin/plugin.json
giggle-stack/.codex-plugin/plugin.json
giggle-stack/hooks/check-pr-body.py
giggle-stack/hooks/hooks.json
giggle-stack/hooks/cursor.json
giggle-stack/skills/giggle-mode/SKILL.md
giggle-stack/skills/giggle-mode/worker.md
giggle-stack/skills/go-deep/SKILL.md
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
giggle-stack/skills/principle-usefulness/SKILL.md
giggle-stack/skills/walk-me-through/SKILL.md
eval
evals/README.md
evals/runner/
evals/collaboration/
evals/PILOT.md
evals/MIGRATION.md
evals/domain-effects/
evals/allocation-2026-12/
evals/ablation-2026-12/
evals/pstack-baseline-2026-12/
tests/test_check_pr_body.py
tests/test_pstack_contract.py
tests/test_repo_rules.py
scripts/validate-plugins.mjs
scripts/check-docs.mjs
.github/workflows/
```

Run `./eval check` to exercise the grader and quota guard or `./eval report` to see the saved results. [Run an eval](evals/README.md) covers setup and Elixir replay. [Migrating a pstack rule](evals/MIGRATION.md) explains how to try a replacement before changing the plugin. The [pstack upgrade gate](CONTRIBUTING.md#bumping-pstack) still uses `pstack-baseline-2026-12`.

CI runs the checks in `.github/workflows/`, ported from the ones [cursor/plugins](https://github.com/cursor/plugins) runs on pstack. They check out cursor/plugins at `PSTACK_REF` to read Cursor's manifest schemas and the pstack that giggle-mode builds on. [CONTRIBUTING.md](CONTRIBUTING.md) runs them locally.

Same split as [cursor/plugins](https://github.com/cursor/plugins): marketplace manifest at the repo root, plugin manifest inside the plugin directory, skills at `skills/<name>/SKILL.md`.

## License

MIT. New material copyright NJ. pstack-derived material remains copyright Lauren Tan. `pr-description` adapts material copyright Matt Pocock and HumanLayer. See [LICENSE](LICENSE) and [CREDITS.md](giggle-stack/skills/pr-description/CREDITS.md).
