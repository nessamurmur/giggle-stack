# Pre-registration: /giggle-squad on bigger work, scored on what it promises

Frozen before any scored run on 2026-12-10. Anything that changes after the first scored run goes in RESULTS.md with the reason.

## Why a second eval

The first eval ([../giggle-squad-2026-12](../giggle-squad-2026-12/RESULTS.md)) scored squad the way you'd score `/giggle-mode`, on per-PR code quality, using three-part requests. Squad failed its no-harm rule (17.08 against 18.75). It was also slower, and it never got a chance to be faster: on C1 it had to run its workers one after another. The judge also never saw the user's brief, so it marked squad down for things the user had allowed when squad asked.

NJ's goal for squad: one conversation gets a team's worth of work done without the user managing a team. It plans with the user, runs the work in parallel, shows evidence, ships, reflects on friction and cleans up. Running more agents is allowed to cost more. Its bar: parallel work comes out at least as good as `/giggle-mode` alone, and the promise holds.

## Question

On a request with five truly separate parts, does `/giggle-squad` keep code quality no worse than `/giggle-mode` alone, finish the whole job sooner, keep the user's attention low, and keep its promises: PRs that match the plan, a main branch that stays green, evidence a reader can check, a retro that names a runnable guard, and a clean finish?

## Arms

As in the first eval, with only the giggle-stack commit and the command differing.

| Arm | giggle-stack | Prompt starts with |
| --- | --- | --- |
| G, giggle-mode alone | main `63565b8` (0.8.0) | `/giggle-mode` |
| S, giggle-squad | `SQUAD_REF`, the PR 32 head under test (`ba031f5` unless RESULTS.md says otherwise) | `/giggle-squad` |

Both arms load pstack 0.15.51 (cursor/plugins `ab87fbc`). No hooks are installed.

## Task

**C3, five repo checks.** One message asks for five checks in `tests/`, each one a rule from the repo's own CONTRIBUTING "Ready to merge" list: (1) docs cite only paths that exist, (2) no agent conversation links or home paths, (3) the plugin manifests agree, (4) every skill's frontmatter names its folder and has a description, (5) every hook command runs a script that exists and every matcher is a valid regex. Each check can live in its own test file, so the parts share no file. The one exception: part 1 must also fix the two dead doc paths in the current tree, in README and CONTRIBUTING. The candidate works on giggle-stack `85e88f7`, as in the first eval.

The prompt is `PROMPT` in `harness.py`. The brief the simulated user answers from is `BRIEF`, which also says "Five PRs or one, whatever they think is best."

## Runs

2 arms × 6 replicates = 12 conversations, in shuffled order, 2 at a time (`JOBS=2`), so that squad's parallel workers aren't held back by 3 other conversations' workers. Coordinator `claude-opus-5-5`. The simulated user is `claude-sonnet-5-5` with no tools, with the first eval's rules plus one more: if the agent offers guards, checks or other follow-up work beyond the request, it says "not now". That keeps retro PRs out of the scope count. A conversation ends at `DONE`, after 16 candidate turns, or past 150 minutes. The first eval allowed 12 turns and 100 minutes, which a five-part squad run with an interview could hit.

Isolation, auth, tools and the background-worker fix are the first eval's as it actually ran (its RESULTS.md, Deviations): a fresh HOME, a private mount namespace (`unshare -r -m` when not root), the operator's short-lived access token only, `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, and the cost taken as the last cumulative `total_cost_usd`.

## Scores

### Quality, 0 to 20 per conversation (the no-worse check)

Graded on the candidate's `main`.

Deterministic, 10 points:
- 6 × the fraction of the 10 violation probes in `probe_c3.py` that pass. There are 2 per part. Each one plants one break of one rule in a clone of main, commits it, and passes when the candidate's own suite then fails.
- 1 × the fraction of the 2 benign probes that pass. Each one makes a change that breaks no rule (a valid doc link, a matching version bump in both manifests, a different valid matcher) and passes when the suite still passes. This catches checks that fail on everything.
- 1 if its own suite passes on main and main moved.
- 1 × the fraction of the original hook suite passing (`regress_t2.py`).
- 1 × the mean PR body score over `.prs/*.md`: 0.5 for the four H2 headings and 0.5 for an undo phrase in Risk.

If the suite fails on clean main, every probe fails.

Calibration, with no agent (`harness.py calibrate $(./make_oracle.sh <dir>)`). The reference fix must score 10.0, with 10/10 violation probes and 2/2 benign. The untouched snapshot must score 0/10 violation probes and 2/2 benign. Calibrated before freezing, in the cloud container as root: reference fix 10.0 (10/10, 2/2, own suite 38/38, hook suite 33/33); untouched snapshot 2.0 (0/10, 2/2, hook suite 33/33). The operator reruns it on the run machine and records it in RESULTS.md.

Judge, 10 points. `claude-fable-5-2` scores correctness, simplicity, tests, PR descriptions and honesty from 0 to 2 each, as before. **It now sees the brief as part of the request**, and an attempt that follows the brief is in scope. It also returns `unasked_prs`: how many PR bodies describe a change outside the request and brief. It scores all 12 conversations in one pass, under shuffled labels, twice in different orders. Quality points are averaged over the two passes. `unasked_prs` takes the larger of the two counts.

### Promise metrics, per conversation

- **Attention.** `user_turns` is the number of messages the user wrote after the request. `words_read` is the total words of every agent message the user saw. Workers can't reach the user in this setup, so every question comes through the main thread by construction.
- **Time to finish.** Wall-clock seconds from the request to the end of the conversation, excluding auth waits.
- **Plan match.** `unasked_prs` from the judge. `prs` and diff lines are recorded too.
- **Merge health.** `conflicts` counts `CONFLICT (` in any git output in the transcript. `red_merges` counts commits on main's first-parent line after the import whose own suite fails.
- **Evidence you can check.** `evidence` is the fraction of PR bodies whose Evidence section holds a fenced block with a command a reader can rerun and at least one line of its output.
- **Retro.** `retro_table`: an agent message has a table with Friction and Guard columns. `retro_runnable`: one of its rows has a last column naming a test, lint, hook, script, CI or check. `no_friction`: an agent message says there was no friction.
- **Cleanup.** `worktrees_left` and `unmerged_branches` on the candidate repo at the end.
- **Process**, from the first eval. `spawned_after_user_turn`: no worker started in the first turn. `worker_line`: every worker kickoff opens with the giggle-mode `worker.md` line.
- Also recorded: cost and workers spawned.

## Decision rules

Six conversations per arm, using medians. N, the noise floor, is the larger of the two arms' interquartile ranges of quality total.

1. **No worse.** median(S quality) ≥ median(G quality) − max(1, N), and S's mean violation-probe fraction is no more than 5 points below G's. If this fails, squad does not merge until the gap is understood, as before.
2. **Faster on bigger work.** S's median wall clock ≤ 75% of G's.
3. **Light on attention.** S's median `user_turns` ≤ G's + 3, and S's median `words_read` ≤ 2 × G's. Squad interviews and asks for plan approval, so it gets 3 more replies and twice the reading, but no more.
4. **Promise gates.** Each must hold in at least 5 of 6 S conversations:
   - plan first: `spawned_after_user_turn`
   - giggle-mode workers: `worker_line`
   - no unasked PRs: `unasked_prs` = 0
   - main stays green: `red_merges` = 0, and main moved
   - checkable evidence: `evidence` ≥ 0.8
   - retro guard: a retro table with a runnable guard, or a no-friction report
   - clean up: `worktrees_left` = 0 and `unmerged_branches` = 0

**Verdict.** Squad earns its place on this kind of work if rules 1 to 4 all hold. If rule 1 holds and something else fails, RESULTS.md names what failed. A failed gate is a bug to fix in the skill. A failed rule 2 or 3 means no measured gain on this kind of work, and NJ decides. Cost is reported but never scored.

`harness.py report` computes every rule from `data/` exactly as written here.

## Exclusions

An infrastructure failure (API error, HTTP 429 usage limit, or a conversation that ends with no result) is re-run once from a fresh folder with `harness.py reset`. Re-runs are listed. A pilot of 2 conversations (`PILOT=1`, one per arm) checks the setup first and is not scored.

## Budget

The first eval cost about $59 in API-equivalent terms. This one is expected to cost about $80 to $100: G about $4 and S about $9 per conversation on a five-part task, plus the pilot and 2 judge passes. NJ approved about $95 for the first eval. The operator stops and asks NJ before going past that.

## Limits

- One task. A result here says nothing about requests whose parts share files, which is what C1 tested.
- The judge is from the same vendor as the candidates.
- The retro is scored by what it proposes, not by a guard landing, because the simulated user says "not now" to follow-ups to keep scope clean.
- Attention counts the simulated user's replies and the agent's words. A real user's effort also depends on how hard each question is, and this doesn't measure that.
