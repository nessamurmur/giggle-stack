# OpenCode plugin

In OpenCode, `giggle-stack/opencode/` adds `/giggle-mode`, `/go-deep`, `/pr-description` and `/setup-giggle-stack`, plus one command for each pstack skill. It also runs the PR body hook before shell calls and before PR or MR tool calls.

## Sub-features

- `oc-commands` makes the giggle-stack and pstack commands show up in OpenCode.
- `oc-hook-block` blocks a `gh pr create` body that skips the headings.
- `oc-hook-allow` lets a good body go through.

## How to get to it (user POV)

- Set up OpenCode as the README's OpenCode section says, then type `/` in OpenCode.
- An OpenCode agent runs `gh pr create`.

## Driving it with verify.sh

Preconditions:

- None yet. `verify.sh` drives only Claude Code.

- **Closest current check.** Run `node --test giggle-stack/opencode/index.test.mjs` from the repo root. It loads the plugin with a fake OpenCode and checks the commands and the hook. That is a test, not a user proof.
- **Real OpenCode.** Not built yet. A recipe needs a throwaway config: `skills` pointing at the pinned pstack and this checkout, and `plugins` pointing at this checkout's `giggle-stack/opencode`. Then `opencode run --standalone --format json` in the scratch repo, with the gh stub on PATH.

## Gotchas

- Report this feature as unverified until the real-OpenCode recipe is written and has run once.
- The OpenCode service keeps the plugin code it loaded. Use `--standalone` for a private server, or run `opencode service restart`.
- Name the test file, not its folder. Node runs a folder's `index.js` and reports that as a pass.
