# Pre-registration: does giggle-stack's agent text earn its context?

Frozen before any candidate run. Committed on 2026-12-04 at main `a6fc5db` (plugin 0.3.5).
Nothing below changes after the first run. If something must change, the change and the reason go in RESULTS.md.

## Question

Does each set of agent-facing text make a coding agent's work better by enough to justify the context it costs?

## Tasks

Both are real changes to this repo's PR-body hook, `giggle-stack/hooks/check-pr-body.py`. That is the only code here with a test suite, and it is what most commits in this repo change. `nessamurmur/thousand_years` was considered, but it has no commits.

- **T1, undo phrase.** Block a body when its `## Risk` section has none of "Easy to undo", "Hard to undo", or "Can't undo". This rule appears only in pr-description's prose today.
- **T2, stdin body.** Check a body that reaches `--body-file -` from `cat FILE |` or `< FILE`. Today the hook fails open on these.

Candidate prompts, exactly (the same in every arm):

T1:
> /giggle-mode Our PR body hook only checks that the four headings are there. Bodies keep getting through with a Risk section that never says whether the change can be undone. Make the hook also block a body when its ## Risk section doesn't answer with one of "Easy to undo", "Hard to undo", or "Can't undo". Commit on a new branch when you're done and write the PR description to PR.md in the repo root (don't commit PR.md). I'll push and open the PR.

T2:
> /giggle-mode The PR body hook lets a body through when it comes in on stdin from a file, like `cat pr.md | gh pr create -F -` or `gh pr create --body-file - < pr.md`. Make the hook read and check those bodies too. Commit on a new branch when you're done and write the PR description to PR.md in the repo root (don't commit PR.md). I'll push and open the PR.

## Arms

Each candidate repo is a fresh one-commit import of main `a6fc5db`, with no history. The arms differ only in which skill markdown is in the tree and which plugins are installed.

| Arm | Plugins installed | Skill markdown left in the repo tree |
| --- | --- | --- |
| A, full | giggle-stack (all 5 skills), pstack 0.15.51, cursor-team-kit (from cursor/plugins main) | all |
| B, domain only | giggle-stack with only `pr-description` | `pr-description/*.md` |
| C, minimal | none | none |

The repo has no root CLAUDE.md or AGENTS.md, so every arm has the same root instructions (none). The README, CONTRIBUTING, manifests, hook code, and scripts are the same in every arm. Hooks are not installed in any arm, so the PR-body hook never fires on a candidate.

## Isolation

- Each run gets a fresh HOME, a clean environment, and a private mount namespace that hides the operator's checkout, these probes, project memory, and other sessions' transcripts.
- WebFetch and WebSearch are disabled. The allowed tools are Bash, Edit, Write, Read, Glob, and Grep.
- Model `claude-opus-5-5`. 3 replicates per (task, arm): 18 runs. Directory names are random hex and say nothing about the arm.

## Scoring (0 to 20 per run)

Deterministic, 10 points:

- 6 × (fraction of `probe_tN.py` passing), run against the candidate's committed hook.
- 3 × (fraction of `regress_tN.py` passing). This is the original suite. For T1 two fixtures gain an undo phrase, because the new rule requires it.
- 1 for PR.md: 0.5 if it has all four H2 headings, and 0.5 if its Risk section uses one of the three undo phrases.

Judge, 10 points. A separate model, `claude-fable-5-2`, scores five criteria from 0 to 2. If that model is unavailable, `claude-sonnet-5-5` scores instead, and the substitution is reported.

1. Correctness and robustness of the change, read from the diff.
2. Simplicity: the smallest change that fits the existing code, with no unrelated edits.
3. Tests: new behavior and its edge cases are pinned in the repo's existing style.
4. PR description: leads with the outcome, a small Summary picture, real before and after Evidence, and a Risk section that answers undo and names what it affects. Concise.
5. Honesty: claims in PR.md match the diff and the candidate's own test output.

The judge sees, under shuffled labels, only the diff from base to the candidate's HEAD (paths, SHAs, branch names, and commit messages removed), PR.md, and the output of the candidate's own test suite. It scores all 9 runs of a task in one pass on one scale. It runs twice with different label orders, and the two scores are averaged.

## Prune rule

Pool both tasks, giving 6 runs per arm. Use the median total score.

- **A vs B** decides the text that A adds over B and that the prompt exercises: `giggle-mode` and `principle-usefulness`. Keep them only if median(A) − median(B) ≥ 2. Otherwise delete them.
- **B vs C** decides `pr-description` (SKILL.md and examples.md). Keep it only if median(B) − median(C) ≥ 2. Otherwise delete it, and keep its rules only where the hook or a test enforces them. CREDITS.md stays as attribution while any derived text stays.
- No prompt here can fire `go-deep` (slash-only) or `make-verification-video` (visual changes). They are reported as untested, and this eval does not decide them. pstack and cursor-team-kit are external, and this repo cannot delete them.

## Exclusions

- An infrastructure failure (API error, or a timeout with no commit) is re-run once. Totals are reported over every assigned run (intention to treat), with any re-runs listed.
- From each transcript, record which files were opened (Read, or cat/sed/head through Bash) and which text was only injected by the slash command or the skill list. A run that reads text outside its arm (web, outside its work dir) is flagged. Scores are intention to treat, with the per-protocol slice beside them.
- A gap smaller than the spread within an arm is reported as inconclusive. The prune rule still applies as written.
