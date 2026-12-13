# What does giggle-stack add to a coding agent?

Keep the December hook tasks for the [pstack upgrade gate](../CONTRIBUTING.md#bumping-pstack). Use the [subscription pilot](PILOT.md) to decide which instructions to keep, write ourselves, or drop.

In the [first Elixir pair](allocation-2026-12/RESULTS.md), Astra 6.3 caught the wrong recipient with and without the stack. Neither session generated cases or checked a proof. Follow the [migration process](MIGRATION.md) to try a rule on a decision that also has an external effect.

## Evaluate an interactive explanation

Try `./eval replay try-it-out --reply A` or `B` before reading the [results](try-it-out/RESULTS.md). Each shows the same situation and one anonymous opening. Predict what happens to the original character, the Hope value and the biography. Then compare with the [importer check](try-it-out/confirm-import.mjs). Record anything the opening left unclear.

`./eval replay try-it-out` checks the saved conversations and scores offline. It runs the real PR hook, Git and both pickup handlers. The [protocol](try-it-out/PREREG.md) separates discovering the skill, delivering working controls and helping a reader understand the result. The [follow-up](try-it-out/FOLLOWUP.md) changes individual words in the request and the guidance.

## Evaluate a handoff

If an answer includes a drawing, [check what the reader sees](collaboration/DIAGRAMS.md). A correct graph can arrive as a block of source.

Run `./eval replay collaboration --reply A` or use `B` to read one archived walkthrough and its optional follow-up offline. Hide the other reply. Save the reader's prediction and the line they would inspect. Then run `./eval replay collaboration` to check the answer against the program. That command also replays both agents' pager observations and separate usage examples. Read the [decision rules](collaboration/PREREG.md) first and the [pilot results](collaboration/RESULTS.md) after the exercise.

For a local pair, use `./eval run collaboration --model astra --dry-run` first. The [same limits](#run-one-subscription-comparison) apply. Drop `--dry-run` only for an eligible comparison. The runner randomly assigns `A/reply.md` and `B/reply.md`. Have a reader try one before revealing the other. Keep `result.json`, command traces and execution order hidden until then. If an answer names a skill that reveals the assignment, mark the review unblinded. Preserve the original wording.

## Run the checks

Use Bash, Node 22 or later and Gleam 1.19.2. With mise, run `mise install gleam@1.19.2` once. The [launcher](../eval) builds the [Gleam decision logic](runner/src/giggle_eval.gleam) for JavaScript. Node handles files, processes and the client.

```sh
./eval check
./eval replay allocation-2026-12
./eval replay collaboration
./eval replay try-it-out
./eval report
```

- **Check** runs offline. It checks the draft prompt, a replayable decision, all 1,296 four-event pickup histories, a desk that pages twice, and simulated subscription limits. It never runs a model.
- **Replay** builds [Money](allocation-2026-12/PREREG.md) from the pinned release. It applies the two saved patches, runs the suites and independent oracle, breaks remainder priority and tries a harmless rename. It exits nonzero if the observed failures or [recorded results](allocation-2026-12/result.json) change. It never regenerates the patches.
- **Report** reads the hook archive, saved Elixir outcome and local pickup runs. A paging regression means a previous completed pair passed that arm with the same model, client, Node version, prompt and checker. A single change needs investigation. It cannot establish a skill effect.

[Replay](allocation-2026-12/replay.sh) targets x86-64 Linux with Git, curl, CA certificates, tar, unzip, coreutils, cmp, grep and awk. First use downloads checksum-pinned OTP, Elixir, Hex, Rebar and Money, plus Money's locked test dependencies. Hex reports advisories for some historic versions. Use the temporary test copies only for this experiment. Later replays work offline from `${XDG_CACHE_HOME:-$HOME/.cache}/giggle-stack/allocation-2026-12`. CI runs check and replay on pull requests and pushes to main.

## Run one subscription comparison

Among the `./eval` commands, only `run` can start a model. First check access without spending a candidate turn.

```sh
./eval run domain-effects --model astra --dry-run
```

This checks the prompt sources, isolated grader, tool sandbox and included ChatGPT allowance. The [client adapter](runner/codex.mjs) currently targets Linux with Bubblewrap, system Node and Codex at `/usr/bin/node` and `/usr/bin/codex`, and file-based ChatGPT login. It reads pstack at the marketplace commit from `PSTACK_REPO`, `.pstack` or the local Cursor plugins checkout. The unaided comparison omits pstack. No other model has a verified subscription adapter yet.

When the [experiment](domain-effects/PREREG.md) calls for a pair, drop `--dry-run`. The default comparison supplies the two pstack principles first and the draft second. Use `--reverse` only to repeat a split or `--unaided` after a tie. Run one comparison per eligible window. The [guard](MIGRATION.md#recurring-check) can stop it after zero or one sessions. Check the printed status. Exit 1 covers a skip, incomplete pair or failed check. Exit 2 means invalid arguments. A completed pair exits 0 even when an implementation fails.

The runner saves private evidence under `${XDG_STATE_HOME:-$HOME/.local/state}/giggle-stack/evals`. Read each randomized folder's `source/` and `trace.json` before opening `result.json`, which reveals assignments. Record the lines and replay that show who owns the decision, then follow the [next comparison rules](domain-effects/PREREG.md#decide-the-next-comparison). A behavior pass alone earns no migration. Keep traces out of git. The result records prompt and checker hashes, upstream and project revisions, model, client, timing, token counts and usage readings. Dry runs save nothing.

## What the December hook runs tell us

All 90 saved runs at `72af122` produced commits. They passed 1,297 of 1,299 hidden checks across three Python hook tasks. The checks within each run share one patch. They give us little evidence about improvements beyond this hook.

| Comparison | Runs | Hidden checks passed | What limits the conclusion |
| --- | ---: | ---: | --- |
| [Full, PR text only, minimal](ablation-2026-12/RESULTS.md) | 18 | 315/315 | Opus 5.5 only. All prompts included `/giggle-mode`. Removing files broke a baseline assertion in the minimal arm. |
| [Stock pstack vs giggle-stack](pstack-baseline-2026-12/RESULTS.md) | 36 | 492/492 | Both had pstack. A stock run also read giggle-mode from the project. |
| [Earlier giggle-stack vs worker change](pstack-baseline-2026-12/RESULTS.md#step-3-giggle-stacks-own-worker) | 36 | 490/492 | The worker, routing and PR rules changed together. Each side missed one check. |

The [worker audit](pstack-baseline-2026-12/data-step3/audit.jsonl) recorded Sonnet opening poteto-mode in 3 of 9 runs before and 9 of 9 after. In the [scores](pstack-baseline-2026-12/data-step3/table.json), Sonnet passed 122 of 123 probes on each side. The two arms each had an overall median of 18/20. Track what loaded to diagnose routing. Judge the work separately.

The [baseline grader](pstack-baseline-2026-12/harness.py) awards a point for any failure when it moves the candidate's suite to the base. That can include a crash. Half the points come from a same-vendor judge. A better PR can offset worse code. None of these runs tested another language, a browser journey, or a proof. There is no Astra, Sol or Grok result here.

## A bug that gets full marks on the hidden checks

An undo answer in an appendix does not answer the Risk question. I changed one line in a temporary copy so only a level-two heading ended Risk. Both copies passed all 18 [T1 probes](pstack-baseline-2026-12/probe_t1.py). The [current regression test](../tests/test_check_pr_body.py) passed on the original and caught the broken copy accepting the appendix, exit 0 instead of 2.

Reproduce the failure without editing the checkout. The second `test_no_answer` should fail.

```sh
scratch=$(mktemp -d)
hook=giggle-stack/hooks/check-pr-body.py
git archive 72af122 "$hook" tests/test_check_pr_body.py evals/pstack-baseline-2026-12/probe_t1.py | tar -x -C "$scratch"
(
    cd "$scratch" || exit 1
    for version in original broken; do
        echo "$version"
        if [ "$version" = broken ]; then
            sed -i 's/if level in (1, 2):/if level == 2:/' "$hook"
        fi
        HOOK="$PWD/$hook" python3 evals/pstack-baseline-2026-12/probe_t1.py
        python3 -m unittest tests.test_check_pr_body.Undo.test_no_answer
    done
)
```

This checks the sensitivity of the probes. The saved scores alone cannot tell us which historical patches had this bug. Before spending another model turn, show that a check passes on a working example and fails on a plausible mistake for the right reason.
