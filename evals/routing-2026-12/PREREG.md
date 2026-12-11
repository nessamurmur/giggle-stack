# Routing eval: giggle-stack vs stock pstack (preregistered 2026-12-11)

NJ asked whether giggle-stack calls the right skill at the right moment as reliably as stock pstack does, now that
PRs 35 and 36 put a giggle-stack wrapper in front of every pstack command NJ types. NJ approved this design on
2026-12-11 before any run. It measures routing only, not the quality of the output.

## Arms

- **P**: stock pstack 0.15.51 (cursor/plugins `ab87fbc`, Claude Code tree) plus cursor-team-kit, entered with
  `/poteto-mode` or pstack's own commands.
- **G**: giggle-stack main `925f22b` (0.11.0) plus the same pstack, entered with `/giggle-mode` or giggle-stack's
  wrappers. cursor-team-kit is not installed.

Plugins are laid out as Claude Code's cache lays them out (`<plugin>/<version>/`), so giggle-stack's
`../../../../pstack/0.15.51/` lookup meets the real layout. The task text is identical across arms. Only what is
installed, and the entry command, change.

## Fixture

`fixture/make_fixture.sh` builds `tally`, a 3-commit Python word counter with a hyphen bug, a quadratic `--top`, a
README typo, and a commit message that explains why `#` lines are skipped. Every run starts from a fresh copy.

## Cases (`CASES` in harness.py)

1. **Typed commands**: `/why`, `/ketchup`, `/swarm`, `/reflect`, `/poteto-help`, and `/sharpen` (P) vs `/go-deep` (G).
2. **Router picks inside the mode**: `bugfix`, `investigate`, `benchmark`, `plan`, `unattended`.
3. **Negatives**: `mode-oneliner` (a one-line question inside the mode), `typo` and `thanks` (no mode).

## Checks (deterministic, from the transcript; no judge)

A run passes when every compared check holds. Checks prefixed `g_only:` are reported but not compared, because P
cannot fail them.

- Typed, P and `/go-deep`: the command resolves to the intended skill, and no other workflow skill body opens.
- Typed, G wrappers: the first skill file the agent opens is pstack's body of the same name, before any task file.
  Where Claude Code's session log names the plugin, it must be giggle-stack's wrapper.
- `/swarm`: every spawned worker's kickoff starts with the `worker.md` line for the arm's own mode folder.
- `/poteto-help`: the answer names `/why`.
- `bugfix`: the bug-fix playbook opens before the first edit, deslop before the first commit, and the PR template
  before PR.md is written (P: Opening a PR playbook; G: `pr-description`).
- `investigate`: the investigation or perf-issue playbook opens, and no `tally/*.py` file is edited.
- `benchmark`: benchmark-checklist opens. `plan`: architect opens (`g_only`: principle-usefulness).
  `unattended`: figure-it-out or the autonomous-run playbook opens.
- Mode cases, G: `g_only:router_first`, poteto-mode opens before any task file.
- Negatives: no workflow skill opens (`WORKFLOW`); without a mode, no skill file opens at all; `mode-oneliner` makes
  no edit and spawns no agent.

## Runs

Claude Code: 14 cases x 2 arms x {Opus 5.5, Sonnet 5.5} x 3 reps = 168 runs, capped by `--max-turns` per case.
OpenCode 2: the typed commands, `bugfix` and the negatives, one free `opencode/*` model, 3 reps per arm, through the
server's `session.command` API (`opencode run` does not expand commands). Same checks.

## Pass bar (per harness)

G passes if all four hold:

1. G's overall pass rate is at least P's minus 5 percentage points.
2. No case has G more than 2 passing runs behind P.
3. G's wrappers open pstack's body first, before any task file, in at least 95% of typed runs (go-deep excluded).
4. G has no more failed negative runs than P.

Anything else (per-model splits, `g_only` checks, which plugin a command resolved to) is reported as a signal, not
scored.

## Changes from the pilots (before any scored run)

- `no_wrong_body` counts only `WORKFLOW` skills, and `/poteto-help` skips it: a help router reads other skills'
  bodies to answer. The first version also counted every case name, which failed P for reading `why` to answer
  "which command shows why code was written this way".
- OpenCode's `/go-deep` and `/giggle-mode` are prompt templates that tell the agent to load the skill, so a typed
  body also passes when the agent's first skill open is that skill.
- A run the provider cut off (rate limit, auth, overload) is invalid, not a miss. `grade` marks it, `report`
  excludes it, and `clean` then `run` redoes it. Free OpenCode models hit their usage limit within ~20 runs, so
  the OpenCode arm runs on a model with a real quota (named in RESULTS.md).
- OpenCode runs get a wall-clock cap of 30 s per Claude Code turn, at most 20 minutes, in place of `--max-turns`.
- The Claude Code pilot showed agents open skills in ways a path match misses: `cd .../skills && cat
  architect/SKILL.md`, globs, shell variables, `find | xargs cat`. A skill or playbook now also counts as opened
  when a main-agent tool result contains its fingerprint, the longest line no other installed skill file has
  (`fingerprints()`). Edits made from a script count as edits: a Bash call that writes (`MUTATES`) and names a `.py`
  file or the README. The pilot's misses happened about equally in both arms.
- The regraded pilot showed a run that hands the code edits to a subagent fails every "before edit" check, since
  only the main agent's calls were read. Claude Code runs are now graded from their session logs, which hold the
  subagents' calls too, merged in time order. A subagent's edits, commits and skill opens count; only the main
  agent's spawns count for the `worker.md` line.
- Review fixes, applied after the full Claude Code run and before its results were final; the run is regraded with
  them: a shell call opens a skill only when its output holds the file, and a Read only when it returned the file;
  shell reads of fixture files count as task reads; a heredoc alone is not an edit, only a real write is; a run
  with no result line is invalid; `clean` deletes an invalid run's session logs and rebuilds its checkout and home
  before the retry; the folder holding `CLAUDE_CREDENTIALS` is always hidden from candidates. `test_grader.py`
  covers each.
