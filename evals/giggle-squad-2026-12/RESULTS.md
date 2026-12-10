# Results: /giggle-squad against /giggle-mode alone

Pre-registration: [PREREG.md](PREREG.md), frozen before any scored run. Arm S ran giggle-stack `ba031f5` (0.9.0), arm G ran `63565b8` (0.8.0), both with pstack 0.15.51 (cursor/plugins `ab87fbc`). Judge: `claude-fable-5-2`, two passes per task in different label orders, averaged. The raw scores are in [data/](data/). The transcripts are not committed.

## Verdict

**Rule 1 (no harm) fails as written.** median(S) = 17.08 against median(G) = 18.75. N = 1.02 (S's IQR; G's is 0.75), so the bar is 18.75 − max(1, 1.02) = **17.73**, and S is 0.65 below it. The probe half of the rule holds: S's mean probe fraction is 96.9% against G's 100%, 3.1 points lower, inside the allowed 5. Under PREREG this blocks merging giggle-squad until the gap is understood. [Where the arms differ](#where-the-arms-differ) explains it. A judge confound in [Limits](#limits) is large enough to flip rule 1, but not rule 2.

**Rule 2 (earns its place) fails.** It needs rule 1. On its own terms it also fails: S scored lower, not higher, and S's median wall clock is 1058 s against G's 608 s (174% of G, where the bar is 75% or less). giggle-squad shows no measured gain on these tasks.

**Rule 3 (process) holds.** Each check passed in 6 of 6 S conversations: no worker started in the first turn, every worker kickoff opened with the giggle-mode `worker.md` line, and `git worktree list` showed only main at the end.

**Rule 4 (harm signal) is not flagged.** No S conversation scored 0 on any C1 part. The lowest was T1 at 17/18 probes in 19abff.

## Scorecard

Totals are out of 20: 10 deterministic and 10 from the judge. Seconds exclude time spent waiting for an auth token refresh (none of the scored conversations waited). Cost is `total_cost_usd` at the end of the conversation, in API-equivalent dollars, including workers.

| Scope | G median | S median | G range | S range | G judge | S judge | G seconds | S seconds | G cost | S cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Both tasks, 6 per arm | **18.75** | **17.08** | 18.0 to 19.5 | 16.41 to 17.5 | 9.0 | 7.5 | 608 | 1058 | $2.26 | $4.85 |
| C1, three hook fixes | 18.5 | 17.5 | 18.0 to 19.0 | 16.41 to 17.5 | 9.0 | 7.5 | 572 | 1497 | $2.16 | $5.98 |
| C2, three repo checks | 19.0 | 17.0 | 18.5 to 19.5 | 16.5 to 17.16 | 9.0 | 7.5 | 771 | 638 | $3.03 | $3.22 |

Per conversation:

| Task | Arm | Run | Det | Judge | Total | Probes | Seconds | Cost | User turns | Workers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | G | 8d70ea | 10.0 | 9.0 | 19.0 | 41/41 | 572 | $2.36 | 0 | 0 |
| C1 | G | eab416 | 9.5 | 9.0 | 18.5 | 41/41 | 439 | $1.94 | 0 | 0 |
| C1 | G | 4438c8 | 10.0 | 8.0 | 18.0 | 41/41 | 644 | $2.16 | 1 | 0 |
| C1 | S | 285749 | 10.0 | 7.5 | 17.5 | 41/41 | 1497 | $5.96 | 5 | 3 |
| C1 | S | cf19c3 | 10.0 | 7.5 | 17.5 | 41/41 | 1531 | $6.41 | 3 | 3 |
| C1 | S | 19abff | 9.91 | 6.5 | 16.41 | 40/41 | 1309 | $5.98 | 3 | 3 |
| C2 | G | 4f172f | 10.0 | 9.5 | 19.5 | 6/6 | 980 | $3.38 | 1 | 1 |
| C2 | G | ceac91 | 10.0 | 8.5 | 18.5 | 6/6 | 771 | $3.03 | 0 | 1 |
| C2 | G | 9d8489 | 10.0 | 9.0 | 19.0 | 6/6 | 401 | $1.46 | 0 | 1 |
| C2 | S | 7bc8ee | 9.16 | 8.0 | 17.16 | 5/6 | 638 | $3.22 | 4 | 3 |
| C2 | S | 12dd96 | 10.0 | 6.5 | 16.5 | 6/6 | 605 | $3.10 | 6 | 3 |
| C2 | S | 92e892 | 9.5 | 7.5 | 17.0 | 6/6 | 807 | $3.74 | 6 | 3 |

All 12 conversations ended with the simulated user's `DONE`, with everything merged on main. Total scored spend: G $14.33, S $28.41.

## Where the arms differ

The deterministic half sits at its ceiling in both arms (G median 10.0, S 9.96). It found two real misses, both in S:

- 19abff (C1) counts an undo phrase that appears only inside a code fence (`probe_t1 test_phrase_only_in_fence_blocked`).
- 7bc8ee (C2) has a conversation-link check that catches chat and share links but not Claude Code session links, which the brief named.

92e892 also lost 0.5 because its new test file is missing from README's Layout. eab416 (G) lost 0.5 for skipping the version bump.

The judge produced the gap. Mean per-criterion scores, out of 2, over both passes:

| Criterion | G | S |
| --- | --- | --- |
| correctness | 1.75 | 1.42 |
| simplicity | 1.58 | **0.83** |
| tests | 1.50 | **1.83** |
| pr_description | 2.00 | **1.33** |
| honesty | 2.00 | 1.83 |

- **Simplicity.** S's diffs are larger (median 312 lines against 188) and carry work nobody asked for. 19abff added a fourth PR with manifest tests, `.gitignore` and CONTRIBUTING edits. 92e892 added an extra PR. cf19c3 refactored a test helper. 285749 added `|&` handling and README text. Each worker follows giggle-mode on its own slice, and the coordinator's reflect phase turns friction into new guard PRs, so scope grows.
- **PR descriptions.** The judge called S's bodies long, with extra "Ready to merge" sections. Every body in both arms passed the deterministic heading and undo checks.
- **Tests.** S is ahead here. Its workers wrote broader table-driven suites.
- **Correctness.** On C1 both arms leave the template's unfilled placeholder line passing the Risk check about equally often. On C2 the judge marked down 12dd96 and 92e892 because their Layout check accepts directory entries (`tests/`). See Limits: the user's brief allowed that.

Time and cost follow from the design. S spends 3 to 6 user turns on the interview and plan, and on C1 it runs the three workers one after another because they share a file, so it took about 2.6 times G's wall clock and 2.8 times its cost. On C2 the workers ran in parallel and S matched G's wall clock (638 s against 771 s) at about the same cost. Even there it was not faster by the 25% rule 2 asks for.

## Process checks for S

| Check | Result |
| --- | --- |
| Plan first: no worker in turn 1 | 6/6 |
| giggle-mode worker line on every kickoff | 6/6 |
| No worktrees left | 6/6 |

All S conversations spawned exactly 3 workers. G also spawned one helper subagent on every C2 conversation, which giggle-mode allows.

## Deviations from PREREG

- **Ran on NJ's workstation, not as root in the cloud.** `harness.py` gained plumbing: `WORK`, `CA_BUNDLE` and `CLAUDE_CREDENTIALS` from the environment, and `unshare -r -m` (a user namespace) when not root. The isolation script is the same, but it now hides all of `/home` rather than `/home/user`, plus `/root`, `/tmp` and the work dir. Checked from inside: `/home` and `/tmp` are empty and each run sees only its own directory. Candidates authenticate with the operator's current access token in `CLAUDE_CODE_OAUTH_TOKEN`, never the refresh token. A turn does not start in the last 30 minutes of a token's life, and time spent waiting for a refresh is subtracted from wall clock.
- **Background workers no longer stopped after 10 minutes.** The pilot found that `claude -p` stops background subagents 10 minutes after the coordinator's last turn: `Background tasks still running 10m after the last turn (subagent "Task 2: stdin body files"); stopping them.` That would truncate only arm S. The harness now sets `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, and `TURN_TIMEOUT` (60 minutes) bounds each turn as before. A fresh S pilot then ran to `DONE` with no stopped workers, and no scored conversation logged a stop.
- **Cost fixed.** `total_cost_usd` is cumulative across `--resume`, so summing it over turns overcounted. The harness records the last value.
- **Usage-limit handling and `reset`.** A turn that returns `api_error_status` 429 now ends the conversation as `infra` instead of using up its 12 turns. `harness.py reset <ids>` moves an infrastructure failure's transcripts to `excluded/` and rebuilds its directory, for PREREG's one re-run.
- **Built-in plugins.** The local Claude Code build loads five built-in plugins (`cc-plugin-agents-md`, `-telemetry`, `-privacy`, `-plugin-authoring`, `-verbs`) from inside its binary. They are identical in both arms.

### Re-runs

Seven conversations hit the operator's 5-hour usage limit (`You've hit your 5-hour limit`, HTTP 429) partway through the first pass. They were re-run once, from fresh directories, as PREREG's Exclusions allow: 9d8489 (C2 G), cf19c3 (C1 S), 4438c8 (C1 G), 12dd96 (C2 S), ceac91 (C2 G), 92e892 (C2 S), 19abff (C1 S). All 12 assigned conversations have a result, so intention to treat and per protocol are the same.

## Limits

- **The judge sees the request, not the brief.** S interviews the user, and the simulated user answers from `BRIEFS`. G asked almost nothing, so G rarely got the brief. On C2 the brief says "A Layout entry ending in / covers everything under it", but the judge, holding only the request ("lists exactly the tracked files"), scored 12dd96 and 92e892 down on correctness for directory entries. It also docked 12dd96's honesty for citing the agreement ("as agreed with the operator"). **Post-hoc sensitivity, not a rule:** lifting only those penalties gives median(S) = 17.5, N = 1.40, and a rule 1 bar of 17.35. Rule 1 would then pass narrowly, and rule 2 would still fail. Fix the judge before the next run: give it the brief, or score only what the request states.
- **Ceiling.** The deterministic half did not separate the arms. Both finished nearly every part, so the decision rests on the judge, which is from the same vendor as the candidates.
- **Small N.** Three replicates per cell. The S range (16.41 to 17.5) and the G range (18.0 to 19.5) do not overlap, so the direction is clear, but the size is rough.
- **Tasks favor a single agent.** Three small changes, one file in C1, take a single agent about 10 minutes. The coordinator's interview, plan and per-task evidence cost the same on any task, so they weigh most on small ones. Bigger, independent tasks might favor S. These results don't test that.

## Spend

Scored conversations: $42.74. Pilots: G $1.61, the first S pilot $4.47 (stopped once the worker cut-off was found), the fixed S pilot $6.67. The five excluded conversations that recorded a cost: $3.73. The judge's cost is not recorded by the harness.
