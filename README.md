# giggle-stack

Thin overlay on [pstack](https://github.com/cursor/plugins/tree/main/pstack). `/giggle-mode` follows pstack's `/poteto-mode`, and adds one principle, Usefulness. `/go-deep` rewrites a prompt so the task is deeper, not bigger.

Official pstack and cursor-team-kit stay installed. This repo does not copy pstack's principles, playbooks, or other skills.

## Requires

The official `pstack` plugin and `cursor-team-kit`. pstack holds `poteto-mode`. cursor-team-kit holds `/deslop`, which poteto-mode runs before a commit.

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

The agent loads pstack's `poteto-mode` and follows it (principles, triggers, playbooks, subagents). It adds Usefulness under Core, after Experience First. Subagents and cloud agents it launches are told to work in `/giggle-mode`.

```text
/go-deep
Explain how this feature works.
```

`/go-deep` rewrites the prompt you give it so the task is deeper, not bigger. It asks what a top professional would do, which raw material they would start from, which methods and tools they would use, and what independent evidence would show the result is right.

## Usefulness

Build a skateboard, then a bicycle, then a car. The first slice is something a user can use on prod that day. Thicken what people touch. Cut what they never reach.

A chat app's first thread is one hardcoded room, no auth, and a posted message visible on prod. Plan tickets as threads, not layers. Each day's work, PR, or stack is one thread, and it is finished before a new layer starts.

## Layout

```text
.cursor-plugin/marketplace.json
giggle-stack/.cursor-plugin/plugin.json
giggle-stack/skills/giggle-mode/SKILL.md
giggle-stack/skills/go-deep/SKILL.md
giggle-stack/skills/principle-usefulness/SKILL.md
```

Same split as [cursor/plugins](https://github.com/cursor/plugins): marketplace manifest at the repo root, plugin manifest inside the plugin directory, skills at `skills/<name>/SKILL.md`.

## License

MIT. New material copyright NJ. pstack-derived material remains copyright Lauren Tan. See [LICENSE](LICENSE).
