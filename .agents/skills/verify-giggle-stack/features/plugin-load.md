# Plugin load

When Claude Code starts with giggle-stack installed, every skill under `giggle-stack/skills/` shows up as a `giggle-stack:<name>` slash command, and the plugin's hooks register. A skill whose frontmatter is broken or missing doesn't show up.

## Sub-features

- `load-plugin` lists the checkout as `giggle-stack@inline` with its path.
- `load-commands` lists one `giggle-stack:<name>` slash command per folder in `giggle-stack/skills/`.
- `load-validate` makes `claude plugin validate` pass on the repo.

## How to get to it (user POV)

- Start a Claude Code session with giggle-stack installed, then type `/giggle-stack:` to see the commands.
- Run `claude plugin validate .` in the repo.

## Driving it with verify.sh

Run `$V claude load "Reply with OK." ""`. Keep `load.summary.txt` and `load.jsonl`. Inspect the init event if the drive fails.

## Gotchas

- Every drive's summary shows the same plugin and command sections, so a hook or skill drive covers this too.
- A slash command that is listed has not necessarily been run. To prove a skill does what it says, use that skill's own feature file.
