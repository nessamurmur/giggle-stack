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

Preconditions:

- `verify.sh doctor` passes. Doctor covers `load-validate`.

- **Load.** Run `RUN_ID=<id> $V claude load "Reply with OK." ""`. The summary's plugin section has a line starting with `giggle-stack@inline` and ending with this repo's `giggle-stack` path. No `giggle-stack@giggle-stack` line appears.
- **Commands.** Compare the summary's slash command section with `ls giggle-stack/skills`. Each folder appears once, as `giggle-stack:<folder>`.
- **Proof.** Keep `load.summary.txt` and `load.jsonl`. The init event in the `.jsonl` file is the source.

## Gotchas

- Every drive's summary shows the same plugin and command sections, so a hook or skill drive covers this too.
- An empty third argument (`""`) means no tools are allowed. That suits a reply-only prompt.
- A slash command that is listed has not necessarily been run. To prove a skill does what it says, use that skill's own feature file.
