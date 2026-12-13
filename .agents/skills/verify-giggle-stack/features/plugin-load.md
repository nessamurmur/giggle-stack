# Plugin load

When Claude Code starts with giggle-stack installed, every skill under `giggle-stack/skills/` shows up as a `giggle-stack:<name>` slash command, and the plugin's hooks register. Local help uses giggle-stack commands. Wrappers still open the pinned skills.

## Sub-features

- `load-plugin` lists the checkout as `giggle-stack@inline` with its path.
- `load-commands` lists one `giggle-stack:<name>` slash command per folder in `giggle-stack/skills/`.
- `load-validate` makes `claude plugin validate` pass on the repo.

## How to get to it (user POV)

- Start a Claude Code session with giggle-stack installed, then type `/giggle-stack:` to see the commands.
- Run `claude plugin validate .` in the repo.

## Driving it with verify.sh

Every drive checks discovery. For routing, load both plugins.

```sh
export VERIFY_PSTACK="$PWD/.pstack/harness/pstack/claude-code" VERIFY_MAX_TURNS=12
"$V" claude help "/giggle-stack:poteto-help Which command deepens a prompt?" "Read Glob Grep"
"$V" claude wrap "/giggle-stack:in-your-own-words Explain my goal of keeping one source for roles. The pstack skills folder is $VERIFY_PSTACK/skills." "Read Glob Grep"
```

Check successful tool results in the JSONL. Help should read the local map and go-deep, recommend `/giggle-stack:go-deep` and leave upstream help unopened. The wrapper should read pstack-command.md and the pinned in-your-own-words skill.

## Gotchas

A command listing, failed read or tool request alone cannot prove the agent loaded the guide.
