# giggle-stack

Thin overlay on [pstack](https://github.com/cursor/plugins/tree/main/pstack). `/giggle-mode` follows pstack's `/poteto-mode`, and adds two principles, Usefulness and Properties at the Boundary. `/go-deep` rewrites a prompt so the task is deeper, not bigger. `/property-based-testing` writes the laws for a pure core's public boundary. `/pr-description` sets the body of every pull request, and a hook checks it.

Official pstack and cursor-team-kit stay installed. This repo does not copy pstack's principles, playbooks, or other skills.

## Requires

The official `pstack` plugin and `cursor-team-kit`. pstack holds `poteto-mode` and `unslop`. cursor-team-kit holds `/deslop`. Before a commit, `/giggle-mode` runs `unslop` on the prose and `deslop` on the diff.

## Install

Install both from the Cursor marketplace, and leave them installed:

```text
/add-plugin pstack
/add-plugin cursor-team-kit
```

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

The agent loads pstack's `poteto-mode` and follows it (principles, triggers, playbooks, subagents). It adds Usefulness under Core, after Experience First. It adds Properties at the Boundary under Verification, after "Test Behavior, Not Implementation". Subagents and cloud agents it launches are told to work in `/giggle-mode`.

```text
/go-deep
Explain how this feature works.
```

`/go-deep` rewrites the prompt you give it so the task is deeper, not bigger. It asks what a top professional would do, which raw material they would start from, which methods and tools they would use, and what independent evidence would show the result is right.

```text
/property-based-testing
```

`/property-based-testing` checks a pure core with a few laws. It generates valid inputs and pins the seed. The evidence is a shrunk counterexample from a bug injected on purpose. It covers TypeScript with fast-check and Gleam with qcheck.

### Verification videos

`make-verification-video` makes a 20 to 60 second narrated MP4 that shows a user doing the changed thing and seeing it work. An agent loads it when a change needs a video. It records a web page with Playwright, draws a cursor and a ripple at each click, narrates with Kokoro on the CPU, and holds each result for at least 2 seconds. Its `verify.py` checks the sound, the pacing, the captions, the ripples, and the screen text before anyone watches. It runs on Linux (Debian or Ubuntu) only. Run `giggle-stack/skills/make-verification-video/setup.sh` once. It needs Python 3, Node.js 20 or newer, `ffmpeg`, and `tesseract`.

## Usefulness

Build a skateboard, then a bicycle, then a car. The first slice is something a user can use on prod that day. Thicken what people touch. Cut what they never reach.

A chat app's first thread is one hardcoded room, no auth, and a posted message visible on prod. Plan tickets as threads, not layers. Each day's work, PR, or stack is one thread, and it is finished before a new layer starts.

## Properties at the boundary

State each law at a pure core's public boundary, in that module's own words. Do not name a private type. The kinds are round-trip, idempotence, invariant, model or oracle, and metamorphic. Skip UI, glue, config, prototypes, and private helpers. The procedure is [property-based-testing](giggle-stack/skills/property-based-testing/SKILL.md). The leaf is [principle-properties-at-the-boundary](giggle-stack/skills/principle-properties-at-the-boundary/SKILL.md).

## PR descriptions

`/pr-description` sets the body of a pull request or merge request to four sections: Why, Summary, Evidence, and Risk. It adapts Matt Pocock's `pr` skill. [CREDITS.md](giggle-stack/skills/pr-description/CREDITS.md) has the credits and licences.

A hook enforces it. The hook runs when an agent calls `gh pr create`, `gh pr edit`, `glab mr create`, `glab mr update`, or a GitHub or GitLab tool that creates or edits a pull request. It checks the body for the H2 headings (## Why, ## Summary, ## Evidence, ## Risk). If one is missing, the hook blocks the call and tells the agent to load the skill and try again. If the hook cannot read the body, for example because the body comes from a variable, it allows the call. A crash also allows the call. The script is `giggle-stack/hooks/check-pr-body.py`. It needs `python3` and nothing else.

| Tool | Skill | Hook |
| --- | --- | --- |
| Claude Code | Loads from the plugin as `giggle-stack:pr-description`. | `giggle-stack/hooks/hooks.json` loads with the plugin. |
| Codex | Loads from the plugin. | `giggle-stack/hooks/hooks.json`, named in `.codex-plugin/plugin.json`. Codex skips a hook until you review it once. Open `/hooks` and trust it. |
| Cursor | Loads from the plugin. | `giggle-stack/hooks/cursor.json`, named in `.cursor-plugin/plugin.json`. |
| Cursor cloud agents | Unconfirmed. | Use the project hook below. Cloud agents run hooks from the repository's `.cursor/hooks.json`. |

Install in Claude Code with `/plugin marketplace add nessamurmur/giggle-stack`, then `/plugin install giggle-stack@giggle-stack`. Install in Codex with `codex plugin marketplace add nessamurmur/giggle-stack`, then `codex plugin add giggle-stack@giggle-stack`. The hook blocks a body that skips the H2 headings (## Why, ## Summary, ## Evidence, ## Risk) in Claude Code and Codex. The marketplace installs and the Cursor hook are untested.

To turn the hook off, set `PR_DESCRIPTION_HOOK=off` in the environment. To see why the hook allowed a call it could not read, set `PR_DESCRIPTION_HOOK_LOG` to a file path.

The hook does not check `gh api` calls. It checks that the H2 headings (## Why, ## Summary, ## Evidence, ## Risk) exist, not that the content is good.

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
.cursor-plugin/marketplace.json
.claude-plugin/marketplace.json
giggle-stack/.cursor-plugin/plugin.json
giggle-stack/.codex-plugin/plugin.json
giggle-stack/hooks/check-pr-body.py
giggle-stack/hooks/hooks.json
giggle-stack/hooks/cursor.json
giggle-stack/skills/giggle-mode/SKILL.md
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
giggle-stack/skills/principle-properties-at-the-boundary/SKILL.md
giggle-stack/skills/principle-usefulness/SKILL.md
giggle-stack/skills/property-based-testing/SKILL.md
giggle-stack/skills/property-based-testing/references/gleam-qcheck.md
giggle-stack/skills/property-based-testing/references/typescript-fast-check.md
tests/test_check_pr_body.py
```

Same split as [cursor/plugins](https://github.com/cursor/plugins): marketplace manifest at the repo root, plugin manifest inside the plugin directory, skills at `skills/<name>/SKILL.md`.

## License

MIT. New material copyright NJ. pstack-derived material remains copyright Lauren Tan. `pr-description` adapts material copyright Matt Pocock and HumanLayer. See [LICENSE](LICENSE) and [CREDITS.md](giggle-stack/skills/pr-description/CREDITS.md).
