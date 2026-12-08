---
name: setup-giggle-stack
description: Set up giggle-stack on this machine. Runs pstack's model setup, checks that pstack, deslop and the PR hook's python3 are in place, and offers make-verification-video's one-time install. Use for /setup-giggle-stack, "set up giggle-stack", or "configure giggle-stack".
---

# Setup giggle-stack

Use this in place of `/setup-pstack`. Run it once per machine, and again after a pstack bump. Every step is safe to rerun. Do the steps in order, and end with the report in step 6.

## 1. Find pstack

Find the visible `setup-pstack` skill. Its folder is next to pstack's other skills, the same anchor `/giggle-mode` uses to find `poteto-mode`. If it is missing, say how to install pstack, skip step 2, and go on with step 3:

- Claude Code: `/plugin install giggle-stack@giggle-stack` installs the pinned pstack with it.
- Cursor: `/add-plugin pstack`.
- OpenCode: the clone steps in giggle-stack's README, under OpenCode.
- Codex and Antigravity CLI: pstack ships no plugin for them. Say that `/giggle-mode` needs pstack and won't run here until it has one.

In Claude Code, read `~/.claude/plugins/installed_plugins.json`. If it lists `pstack@cursor-plugins` as well as `pstack@giggle-stack`, both copies load and the unpinned one can win. Tell the user to run `/plugin uninstall pstack@cursor-plugins`. Don't run it yourself.

## 2. Models

Only in Cursor and Claude Code. pstack's model rule has a place to live and a reader only there, so in any other tool skip this step with one line saying the agents there run on the session's model. Read `setup-pstack`'s `SKILL.md` and follow its steps up to and including the one headed **Confirm**, with its harness adapter. It writes the per-role model rule that `poteto-mode` reads. Skip its optional offers of a verification skill and a formal verification skill. Step 5 here covers proof for giggle-stack.

## 3. deslop

`/giggle-mode` runs `deslop` on the diff before each commit, and stops if it is missing. It is installed when `deslop` is in the skill list. If it is missing:

- Cursor: `/add-plugin cursor-team-kit`.
- OpenCode: add cursor-team-kit's `skills` folder to `opencode.jsonc`, as the README says.
- Claude Code: cursor-team-kit is not in any Claude Code marketplace yet. Say that `/giggle-mode` will stop at its deslop check until it is.

## 4. PR body hook

The hook that checks PR bodies runs `python3`. Run `python3 --version`. If it fails, say that the hook can't run, so every PR body goes unchecked, until Python 3 is installed. In Codex, also tell the user to open `/hooks` and trust giggle-stack's hook once, since Codex skips a hook until it is reviewed.

## 5. Verification videos

`/giggle-mode`'s Gate proves a UI or CLI change with a video from `make-verification-video`, which needs a one-time install. It runs on Linux (Debian or Ubuntu) only. Skip this step on other systems, and say that the Gate will name other proof there.

On Linux, offer once: "Want me to install or check what verification videos need? It sets up Playwright, a local voice model, ffmpeg and tesseract, and skips what is already done." On yes, run `bash setup.sh` from the `make-verification-video` skill's folder (`../make-verification-video/` from this file) and report its last line, `Ready in ...` or `Not ready. Missing: ...`. Only `Ready` counts as installed. On no, say that video readiness was not checked.

## 6. Report

One line per step: found or missing, and the next action for anything missing. If step 2 wrote the model rule, say that it applies to new sessions.
