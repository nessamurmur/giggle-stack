# Changelog

Notable changes to giggle-stack, starting at 0.3.7.

## 0.16.0

- Added `/create-voice-skill` and its zero-dependency `stylometry.py` script to measure writing samples and generate a voice skill that keeps style in the generated skill while delegating writing quality to pstack's `technical-writing` and `unslop` skills.

## 0.15.0

- `/giggle-help` replaces `/poteto-help` and covers giggle-stack's own skills alongside the pstack commands, playbooks and principles we keep.
- `/setup-giggle-stack` now owns giggle-stack's role-model defaults directly (including Fable's family rule, Opus `-fast` slugs in Cursor, and `auto`), and `setup-pstack` moves to `drop`.
- Dropped `/automate-me`.
- `/giggle-mode` and `worker.md` replace the full Opening a PR Body rule so agents keep all four PR sections instead of dropping empty ones.
- `/reflect` stops after local edits in the giggle-stack repo and leaves opening a PR and pushing to a separate step.
- Fixed OpenCode conflicts: `/giggle-help` receives `pstackDir`, `pstack-models.md` handles `inherit-parent`, and `readonly: true` preserves role agents when both apply.

## 0.14.1

- `/try-it-out` can show interactive HTML inline in OpenCode Desktop through the separate `opencode-show-html` plugin. The paired web UI needs a separate HTML file.

## 0.14.0

- `/try-it-out` adds interactive explainers, inline HTML prototypes, teaching games and explanatory animations. `/walk-me-through` can use it during an explanation.

## 0.13.0

- `/poteto-help` recommends commands from giggle-stack. OpenCode attaches the local skill for each command.
- `/setup-giggle-stack` takes role defaults from the installed pstack. The local skill still handles model mapping and confirmation.
- Worktree cleanup checks for untracked and ignored files. A squad limits cleanup to the worktrees it started.
- `/correct` reports enforced rules in its reply. `/reflect` proposes plugin changes in source.

## 0.12.2

- Shorter skill descriptions and guides keep the same command names and pstack routes.
- The PR template includes a before-and-after diff. The [writing trial](evals/no-prose-2026-12/RESULTS.md) led us to remove the separate examples catalogue.
- The video recorder rejects an explicit empty `expect` list and names the scene to fix. Scenes can still omit the field.
- Reply-only verification runs now start Claude Code without tools.

## 0.12.1

- When Mermaid support is uncertain or a reader sees code, Giggle Mode now asks for an embedded picture. Text-only replies get a short trace. The [diagram check](evals/collaboration/DIAGRAMS.md) previews a saved answer at two widths.

## 0.12.0

- Giggle Mode adds Leave your pair more capable. Lead with the consequence, point to the deciding code and explain when to reconsider. Keep lookups short.
- `/walk-me-through` explains code, tradeoffs and architecture with checkable examples. Explicit `/teach`, `/how` and `/why` commands keep their pstack behavior.
- `./eval` replays saved Elixir changes and collaboration examples. Only an explicit local run can start a guarded pair of subscription sessions. CI uses saved and simulated inputs.

## 0.11.0

- Every pstack command in the `wrap` group now has its giggle-stack entry point: `/arena`, `/automate-me`, `/blast-radius`, `/bro`, `/correct`, `/create-verification-skill`, `/how`, `/in-your-own-words`, `/interrogate`, `/ketchup`, `/maintain-verification-skill`, `/no-prose`, `/recall`, `/reflect`, `/reframe`, `/swarm` and `/teach`, joining `/why` and `/poteto-help`. Each runs pstack's skill with giggle-stack's rules, so `/swarm`, `/arena` and `/interrogate` give their agents giggle's `worker.md` line.
- Wrappers read pstack's copy straight away. In Claude Code they read it from the plugin cache, beside giggle-stack, at the pinned version (a contract test keeps that path on the pin), so a moved cache works too. In OpenCode, the plugin's command for a wrapped skill puts pstack's skills folder in the prompt. Before, models searched the disk for `setup-pstack`, and in OpenCode could land on pstack's Cursor tree.
- A wrapper that edits skills, such as `/reflect`, `/correct` or `/automate-me`, never edits an installed plugin, which an update replaces. It changes the giggle-stack repository through a pull request, with `giggle-mode` as the user's `-mode` skill.
- The plugin manifests name the wrappers as one phrase, the pstack commands you type, in place of each name.

## 0.10.0

- Commands you type come from giggle-stack. `giggle-stack/pstack-commands.json` sorts every pstack skill but the principles: `own` (giggle-stack has its replacement), `wrap` (you may type it), `agent-only` (poteto-mode runs it for you) and `drop`. A contract test fails when a pstack bump brings a skill the table doesn't sort.
- `/why` is the first wrapper. It runs pstack's `why` with giggle-stack's rules from `giggle-stack/skills/giggle-mode/pstack-command.md`: giggle's OpenCode adapter, the `worker.md` line for every agent it starts, and pr-description PR bodies. It reads pstack's copy by path, since both have the same ID. A contract test checks every giggle-stack skill named like a pstack skill is a wrapper of this shape.
- `/poteto-help` is wrapped the same way, so its setup and skill-picker answers name giggle-stack's commands, such as `/setup-giggle-stack` and `/go-deep`, not the pstack commands OpenCode no longer offers. `pstack-command.md` tells every wrapper to do this.
- In OpenCode, the plugin offers a command only for pstack skills in the `wrap` group, so `/poteto-mode`, `/setup-pstack`, `/sharpen`, the agent-only skills and the dropped ones leave the `/` menu. giggle-stack's own skills and cursor-team-kit's keep their commands.

## 0.9.2

- The PR body hook reads a backslash-escaped quote as part of its word, the way bash does. Before, the `'\''` idiom agents use for an apostrophe in single quotes (`--body 'can'\''t'`), and `\'` inside `$'...'`, threw off its parser. Some bad bodies went through with no note, such as `--body=$'Can\'t undo.'`, and some good bodies with an apostrophe were blocked. One quote-aware scanner and one word decoder now replace the separate quote handling in each splitter.
- The hook unescapes a double-quoted `bash -c "..."` script before it reads it, so `\$`, `` \` `` and `\"` in the script mean what they mean to bash. Before, a good `$'...'` body inside one was blocked, and a body with escaped backticks was misread. Inside `"..."`, a backslash-newline pair is a line continuation, and the hook drops both characters, as bash does.
- New project-local skills under `.agents/skills/` (linked from `.claude/skills/`): `verify-giggle-stack` drives the plugin in a real headless Claude Code session, and `prove-pr-hook-parser` checks the hook's verdict against the body bash actually passes to `gh`, over thousands of generated commands. The second one found both bugs above.

## 0.9.1

- Workers say how they proved their work. `worker.md`, the Gate and `/giggle-squad`'s kickoff ask for what was run, where, at which head SHA, and what it showed, with each command and its output in one fenced block. The second squad eval, in `evals/giggle-squad-v2-2026-12/`, found workers naming the command inline and fencing only the output.

## 0.9.0

- `/giggle-squad` runs parallel `/giggle-mode` workers from one conversation. The coordinator interviews you to a done line, proposes a task table with each worker's model and effort, starts one worker per task in its own worktree, relays their questions, shows their evidence, merges per pstack's Shipping playbook with the Gate in place of its verdict, turns the run's friction into tests, hooks or scripts, and removes the run's worktrees. A contract test fails when pstack drops a playbook or role it names. Its ablation eval against `/giggle-mode` alone is in `evals/giggle-squad-2026-12/`.
- The OpenCode adapter makes each worker's worktree on a new branch (`git worktree add -b`), since git refuses to check out a branch, such as main, that another worktree already has.

## 0.8.0

- OpenCode gets its own pstack adapter, `giggle-stack/skills/giggle-mode/harness/opencode.md`. It maps pstack's Cursor names straight to OpenCode, so the agent no longer reads pstack's Claude Code adapter and then re-maps its Claude Code names. It sits in a skill folder, which OpenCode lets an agent read. `/giggle-mode`, giggle-mode and `worker.md` point at it, and a contract test fails when pstack's adapter maps a Cursor name that ours does not.
- `worker.md` lists, in one place, each poteto-mode rule giggle replaces for a delegate that also reads poteto-mode: the kickoff path, the PR headings, the cursor-team-kit skills, Usefulness and the OpenCode adapter. A contract test checks the list.
- The Gate asks for evidence, not a video: a real run of the outcome, such as command output, a test that fails before and passes after, or a transcript. Only an app's UI needs a video. The author's evidence replaces the non-author verdict in poteto-mode's Shipping and Autopilot-full playbooks, and giggle-mode and `worker.md` say so.
- `/setup-giggle-stack` and the README say how to install the pinned pstack in Codex, `codex plugin add pstack@giggle-stack`, in place of saying Codex can't run pstack. giggle-mode points at `/setup-giggle-stack`, not Cursor's `/add-plugin`, when pstack is missing.

## 0.7.0

- giggle-stack no longer needs cursor-team-kit. It ships `deslop`, `control-ui` and `control-cli`, copies of the three cursor-team-kit skills that poteto-mode names, with Cursor's MIT notice in each skill's `CREDITS.md`. `/giggle-mode` and its agents use these where poteto-mode says they come from cursor-team-kit, so `/giggle-mode` no longer stops at its deslop check in Claude Code and Codex, where cursor-team-kit had no marketplace entry.
- `/setup-giggle-stack` no longer checks for `deslop`. It says when cursor-team-kit is still installed, since two copies of each skill then load.
- In OpenCode, the plugin adds a slash command for each giggle-stack skill without its own, such as `/deslop`, and still for cursor-team-kit's skills if you keep it, and the README drops cursor-team-kit from the clone and `opencode.jsonc` steps.
- A contract test fails when pstack names a cursor-team-kit skill that giggle-stack does not ship. The weekly drift check watches only pstack.

## 0.6.0

- `/setup-giggle-stack` picks pstack's per-role models itself, in Claude Code, Cursor and OpenCode, in place of following `/setup-pstack`, which detects only Cursor's models and failed in OpenCode. It lists the tool's models (`opencode models --verbose` in OpenCode), maps pstack's defaults onto them, applies the budget, and writes the rule where that tool's agents read it.
- In OpenCode it writes one subagent per role, or per panel seat, to `~/.config/opencode/agents/giggle-*.md` with its model and variant, and a role-to-agent rule at `~/.config/opencode/pstack-models.md`. `/giggle-mode` in OpenCode now starts those agents in place of `general`.
- The contract test now checks that setup's role table matches `setup-pstack`'s role names, defaults and `# defaults:` line.

## 0.5.0

- `/setup-giggle-stack` replaces `/setup-pstack` as the command to run on a new machine. In Cursor and Claude Code it follows `setup-pstack` for the per-role model rule, without copying it, and skips that skill's offers of verification skills. Other tools have no reader for that rule, so it skips the step there. It then checks for pstack, `deslop` and `python3`, warns when Claude Code loads both `pstack@cursor-plugins` and the pinned pstack, and offers to run `make-verification-video`'s `setup.sh`.
- OpenCode gets a `/setup-giggle-stack` command.
- A contract test fails when `setup-pstack` renames its Confirm step or adds or drops an optional step, so the skip stays right.

## 0.4.5

- OpenCode gets a plugin, `giggle-stack/opencode/`. It adds `/giggle-mode`, `/go-deep` and `/pr-description`, and runs the PR body hook before shell calls and PR or MR tool calls. It also adds a slash command for each pstack and cursor-team-kit skill except pstack's principles, since OpenCode does not make skills into commands. The README says how to install it with pstack and cursor-team-kit at the pinned commit.
- CI runs the plugin's test, `giggle-stack/opencode/index.test.mjs`.
- The PR body hook checks GitLab's `save_merge_request` MCP tool, in every tool that runs the hook. It creates a merge request without `merge_request_iid` and updates one with it, and the hook used to allow it unchecked.

## 0.4.4

- `/go-deep` runs only when you type it, and replaces pstack's `/sharpen`, which asks the same four questions. Its rewritten prompt now asks the agent to settle by experiment any choice an experiment can settle.
- Usefulness is now the tracer bullet, around the three things pstack lacks: prod is the bar, slice by what a user does, grow from real use. Lines that restated or contradicted pstack's principles are gone (keeping every slice usable, skipping layers, the old-path red flag, the comparison with Sequence Work into Verifiable Units).
- Delegates follow giggle's `worker.md` where poteto-mode differs. They run as `poteto-agent`, which reads poteto-mode, so before this they could pick up poteto-mode's worker and PR headings.
- In Codex, `go-deep`, `giggle-mode` and `principle-usefulness` stay out of implicit invocation through an `openai.yaml` in each skill (`giggle-stack/skills/go-deep/agents/openai.yaml` and the same file in the other two), since Codex ignores `disable-model-invocation`.
- Contract tests fail when pstack changes any of these.

## 0.4.3

- The PR body hook checks a body piped in from a file (`cat pr.md | gh pr create -F -`, `gh pr create -F - < pr.md`). It used to allow these unchecked.

## 0.4.2

- Antigravity CLI installs `giggle-stack` directly with `agy plugin install ./giggle-stack` via `giggle-stack/plugin.json` and root `giggle-stack/hooks.json`.
- `check-pr-body.py` reads Antigravity's `PreToolUse` `toolCall` payloads and returns JSON `allow` or `deny` decisions.

## 0.4.1

- The PR body hook blocks a body that links to an agent conversation: a claude.ai session or project link, a `Claude-Session:` line, or a projects attribution comment. CI runs the same pattern over commit messages, tracked files, and PR titles and bodies.

## 0.4.0

- giggle-mode has its own worker. Agents it starts read `giggle-stack/skills/giggle-mode/worker.md`, not poteto-mode's. The worker keeps pstack's rules, adds Usefulness and the Gate, and asks for the `pr-description` body.
- PR bodies use Why, Summary, Evidence, Risk everywhere. giggle-mode overrides the headings in poteto-mode's Opening a PR playbook, so the hook no longer blocks a body pstack asked for.
- giggle-mode's first tool call reads poteto-mode. Sonnet skipped it in 7 of 9 baseline runs.

## 0.3.8

- Verification videos convert full-range recordings to limited range, so the MP4 is `yuv420p` and passes `verify.py` on the Playwright Chromium that a fresh `setup.sh` installs. CI found this.
- CI runs on every pull request: manifest schemas, docs links and slash commands, the repo tests, a contract test against pstack, and the video tests when that skill changes.

## 0.3.7

- Verification videos shift click marks from a blue and magenta frame recorded on a blank page before the app loads. If that frame is missing from the file, the recorder tries again, up to 3 times, before it opens the app.
- The sample build test fails when the video toolchain is missing.
