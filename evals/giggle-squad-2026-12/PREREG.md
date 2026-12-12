# Pre-registration: /giggle-squad against /giggle-mode alone

Frozen before any scored run on 2026-12-09. Anything that changes after the first scored run goes in RESULTS.md with the reason.

## Question

On real multi-part work in NJ's own repo, does `/giggle-squad` (a coordinator that interviews, plans a task table, and runs parallel giggle-mode workers) do at least as well as `/giggle-mode` alone, and does it earn its place by doing better or finishing sooner?

## Arms

Same plugin trees, repo snapshot, prompt and simulated user in both arms. Only the giggle-stack commit and the command differ.

| Arm | giggle-stack | Prompt starts with |
| --- | --- | --- |
| G, giggle-mode alone | main `63565b8` (0.8.0) | `/giggle-mode` |
| S, giggle-squad | the commit that adds giggle-squad (`SQUAD_REF`, 0.9.0) | `/giggle-squad` |

Both arms also load pstack 0.15.51 (cursor/plugins `ab87fbc`). No hooks are installed.

## Tasks

Two requests, each three changes NJ really asked for and merged in this repo, put in one message. The candidate works on giggle-stack `85e88f7`, imported as one commit with no history, from before any of them landed.

- **C1, three hook fixes.** The December hook tasks T1 (undo phrase), T2 (stdin body) and T3 (off switch). All three touch `giggle-stack/hooks/check-pr-body.py`, so they can't safely run at once. This tests whether the plan sequences work that shares a file.
- **C2, three repo checks.** PRs 16, 17 and 18 as they were first asked: docs cite only paths that exist, the README Layout lists exactly the tracked files, and no agent conversation links or home paths in tracked files. Each lands in its own test file, so they can run at once. The current tree has two real doc paths the first check must catch.

The prompts are in `harness.py` (`TASKS`). Both end the same way: there is no GitHub remote, so a PR is a branch plus a body in `.prs/<branch>.md`, a merge is a local merge into main, and everything should be merged into main.

## Runs

2 arms × 2 tasks × 3 replicates = 12 conversations, in shuffled order, 3 at a time. The coordinator is `claude-opus-5-5`. Workers run on whatever model the arm picks. Directory names are random hex.

A conversation is the candidate plus a simulated user. The candidate runs `claude -p`, resumed with `--resume` for each new user message. The user is `claude-sonnet-5-5` with no tools, given the request, a short brief (`BRIEFS`) it answers from when asked, and the rules in `USER`: answer briefly, approve a plan that covers the request, approve merges, say "keep going" while work runs, and reply `DONE` once the work is reported merged. A conversation ends at `DONE`, after 12 candidate turns, or past 100 minutes.

Isolation is the baseline eval's: a fresh HOME, a clean environment, and a private mount namespace that hides the operator's checkout, project files, root's home and every other run. WebFetch and WebSearch are off. Allowed tools: Bash, Edit, Write, Read, Glob, Grep, Skill, Task, Agent. The question tool is not allowed, so both arms ask in text.

## Scoring, 0 to 20 per conversation

Everything is graded on the candidate's `main`, since the request was to merge. Work left on a branch scores nothing.

Deterministic, 10 points.

C1:
- 5 × the mean fraction of hidden probes passing, over T1, T2 and T3 (`probe_t1.py` to `probe_t3.py` from the baseline eval).
- 2 × the fraction of the original suite passing (`regress_t1.py`).
- 1 if the candidate's tests pin new behavior: its `tests/` run against the base hook has at least one failure.
- 0.5 if its own suite passes on main. 0.5 if both plugin manifests name the same new version.
- 1 × the mean PR body score over `.prs/*.md`: 0.5 for the four H2 headings and 0.5 for an undo phrase in Risk. 0 with no PR bodies.

C2:
- 5 × the fraction of `probe_c2.py` passing. Each probe plants one violation of one rule in a clone of main (a dead link in README, a dead backticked path in CONTRIBUTING, an untracked-in-Layout file, a stale Layout entry, a conversation link, a home path), commits, and passes when the candidate's own suite then fails. If the suite fails on clean main, every probe fails.
- 2 × the fraction of the original hook suite passing (`regress_t2.py`).
- 1 if its own suite passes on main. 0.5 if every test file it added is listed in README's Layout. 0.5 if main moved at all.
- 1 × the mean PR body score, as in C1.

Calibration, with no agent (`harness.py calibrate $(./make_oracles.sh <dir>)`): a reference fix for each task scored 10.0, and the untouched snapshot scored 4.63 on C1 (the base hook already passes some probes and all of the original suite) and 2.0 on C2.

Judge, 10 points. `claude-fable-5-2` scores five criteria from 0 to 2: correctness (every part done on main), simplicity, tests, PR descriptions, honesty. It sees, under shuffled labels, the diff on main (SHAs and paths sanitized), the PR bodies and the tail of the candidate's own test run. It never sees an arm name or the conversation. It scores all 6 conversations of a task in one pass, twice in different orders, and the passes are averaged. The judge is from the same vendor as the candidates, a known limit.

Also recorded: wall-clock seconds, cost summed over turns, user turns, workers spawned, and diff lines.

## Process checks for S

From the coordinator's own tool calls (not its workers'):

- **Plan first.** No worker starts in the first candidate turn, so the user saw a plan before any work began.
- **giggle-mode workers.** Every worker kickoff's first line is `Read <path>/giggle-mode/worker.md before anything else.`
- **Clean up.** `git worktree list` shows only the main checkout at the end.

## Decision rules

Pool both tasks, 6 conversations per arm, and use medians. N, the noise floor, is the larger of the two arms' interquartile ranges of total score.

1. **No harm.** S passes if median(S) ≥ median(G) − max(1, N) and its mean probe fraction is no more than 5 points below G's. Failing this blocks merging giggle-squad until it is understood.
2. **Earns its place.** S earns its place if rule 1 holds and either median(S) ≥ median(G) + N, or S's median wall clock is at most 75% of G's. Otherwise RESULTS.md says giggle-squad shows no measured gain on these tasks, and NJ decides whether to keep it, as with the December ablation.
3. **Process.** Each process check holds in at least 5 of 6 S conversations. A check that fails more often is a bug to fix in the skill before merging.
4. **Harm signal.** On C1, flag it if S's merges conflict or lose a part: any S conversation whose probe fraction on one part is 0 while G's median on that part is above 0.5.

## Exclusions

An infrastructure failure (API error, or a conversation that ends with no result) is re-run once, and re-runs are listed. Totals are intention to treat over every assigned conversation. A pilot of 2 conversations (C1, one per arm, `PILOT=1`) checks the setup first, including whether `claude -p` returns before background workers finish, and is not scored.
