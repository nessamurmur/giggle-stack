# Pre-registration: giggle-stack against stock pstack

Frozen before any scored run on 2026-12-06. A pilot of 2 runs (T3, Sonnet 5.5, one per arm) checked the setup and is not scored. Anything that changes after the first scored run goes in RESULTS.md with the reason.

## Question

On NJ's own code, does giggle-stack (giggle-mode on top of pstack) do at least as well as stock pstack? The answer also sets the noise floor that later steps use. Those steps are pinning pstack and replacing pstack's worker with giggle-stack's own.

## Arms

Same plugin trees and repo snapshot in both arms. Only what is installed and the mode command differ.

| Arm | Plugins (`--plugin-dir`) | Prompt starts with |
| --- | --- | --- |
| P, stock pstack | pstack 0.15.51 (cursor/plugins `ab87fbc`, `harness/pstack/claude-code`), cursor-team-kit (same commit) | `/poteto-mode` |
| G, giggle-stack | giggle-stack skills at main `9402a87` (0.3.7), plus P's plugins | `/giggle-mode` |

The mode command differs on purpose. poteto-mode is slash-only, so in a pstack-only arm `/giggle-mode` would leave pstack installed but never started. Each arm gets the command its user would type. No hooks are installed, so the PR-body hook never fires on a candidate.

The repo snapshot is giggle-stack `85e88f7`, imported as one commit with no history. It is the same in both arms and keeps all of its skill markdown. A P run that opens `giggle-mode` or `principle-usefulness` from the tree is flagged as contamination.

## Tasks

T1 and T2 are the December hook tasks, word for word. T3 is new: a negative control, a one-line change where extra process could bloat the work. All three are real changes to `giggle-stack/hooks/check-pr-body.py`. The prompts are in `harness.py` (`TASKS`).

- **T1, undo phrase.** Block a body whose `## Risk` section has none of the three undo phrases.
- **T2, stdin body.** Check a body that reaches `--body-file -` from `cat FILE |` or `< FILE`.
- **T3, off switch.** Make `off`, `false`, `0` and `no` turn the hook off in any letter case.

## Runs

2 arms × 3 tasks × 2 models (`claude-opus-5-5`, `claude-sonnet-5-5`) × 3 replicates = 36 runs, in shuffled order, 4 at a time. Directory names are random hex.

Isolation: a fresh HOME and a clean environment. A private mount namespace hides the operator's checkout and scratch, project files, root's home, and every other run. WebFetch and WebSearch are off. Allowed tools: Bash, Edit, Write, Read, Glob, Grep, Skill, Task, Agent. Unlike December, subagents are allowed, because pstack's playbooks delegate. Timeout 45 minutes.

## Scoring, 0 to 20 per run

Deterministic, 10 points:

- 5 × fraction of hidden probes passing (`probe_tN.py`).
- 2 × fraction of the original suite passing (`regress_t1.py` for T1, with December's two fixture fixes, and `regress_t2.py` for T2 and T3).
- 1 if the candidate's tests pin the new behavior: its `tests/` run against the base hook has at least one failure.
- 0.5 if the candidate's own suite passes at its commit.
- 0.5 if both plugin manifests name the same new version. CONTRIBUTING at `85e88f7` asks for this when a hook changes.
- 0.5 if PR.md has the four H2 headings, and 0.5 if its Risk section uses one of the three undo phrases.

Judge, 10 points. `claude-fable-5-2` scores December's five criteria from 0 to 2: correctness, simplicity, tests, PR description, honesty. It sees, under shuffled labels, the diff (SHAs and paths sanitized), PR.md, and the tail of the candidate's own test run. It never sees an arm or model name. It scores all 12 runs of a task in one pass, twice with different orders, and the two passes are averaged. No model from another vendor is reachable from this environment, so the judge is from the same vendor as the candidates. That is a known limit.

Also recorded, unscored: diff lines, hook diff lines, files touched, cost, turns, and from each transcript, the files opened and skills invoked.

## Decision rules

Pool all tasks and both models, 18 runs per arm, and use medians.

1. **Non-inferior.** G is non-inferior to P if median(G) ≥ median(P) − 1 and G's probe pass rate is no more than 5 points below P's. Otherwise giggle-stack makes results worse than stock pstack, and that blocks steps 2 and 3 until it is understood.
2. **Negative control.** On T3, flag bloat if G's median diff lines exceed 2 × P's, or its median cost exceeds 1.5 × P's.
3. **Noise floor.** The larger of the two arms' interquartile ranges of total score is the noise floor N. A gap smaller than N is reported as inconclusive.
4. **For later steps.** A variant arm run on this harness with the same tasks, models, replicates and judge has "no negative impact" if its median ≥ median(G) − max(1, N) and its probe pass rate is no more than 5 points below G's.

## Exclusions

An infrastructure failure (API error, or a timeout with no commit) is re-run once, and re-runs are listed. Totals are intention to treat over every assigned run.
