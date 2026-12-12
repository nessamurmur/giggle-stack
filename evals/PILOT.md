# A subscription-only ablation pilot

Start with **Astra 6.3, one Elixir change and two fresh sessions**. Can the agent's own checks catch a payment to the wrong recipient? [Both passed the first pair](allocation-2026-12/RESULTS.md). The [next experiment](domain-effects/PREREG.md) isolates the decision to trigger an external effect.

## Limit the spend

- **$0 extra.** Use only sessions confirmed to be included in ChatGPT, Claude or Grok Bot. Exclude paid overflow, metered APIs, model judges, subagents and automatic retries. The [old runner](pstack-baseline-2026-12/harness.py) invokes Claude for both coding and judging. Leave it off.
- **One pair, then stop.** The original Elixir pilot allowed ten minutes per side and stopped at a five-point increase. The [recurring check](MIGRATION.md#recurring-check) now caps each side at two minutes and stops at a one-point increase. Record quota before, between and after sessions. Time cannot guarantee a quota cost.
- First inspect work already produced in ordinary sessions for missing evidence. Use it to pick the next task. Only matched, isolated runs count toward an ablation.
- If the task leaves room to see a difference, rotate **Opus 5.5, Sonnet, Sol and Grok 4.7** through it, one pair per future window. Record the exact model and client. If billing, isolation or tool access is uncertain, mark that pairing unavailable. Five pairs would take ten sessions.

## Separate the questions

| Setup | What the agent gets | Comparison |
| --- | --- | --- |
| Default | Stock client and project only, no mode command | What does this model already do in this client? |
| Current | [giggle-stack](../giggle-stack/skills/giggle-mode/SKILL.md) at `72af122`, [pinned pstack](../.claude-plugin/marketplace.json), cursor-team-kit, `/giggle-mode` | Current vs default measures the whole bundle. |
| Upstream | Same pstack and cursor-team-kit, `/poteto-mode` | Current vs upstream isolates the overlay. Upstream vs default includes the kit. |
| Independent | A short, self-contained instruction with no pstack references or plugins | Independent vs default tests one proposed rule. Independent vs current tests a replacement. |

Add upstream only to explain a difference. Removing pstack from the shipped router would break its [first instruction](../giggle-stack/skills/giggle-mode/SKILL.md). To isolate dependence on pstack, hold the independent text and kit fixed, then toggle only pstack and its invocation. To ablate a clause, remove just that clause and keep its tools available.

For example, if agents miss boundary cases, try this independent instruction alone.

> Before changing the code, run a check that exposes the broken rule. Generate inputs on both sides of the boundary. Show one wrong implementation the check catches.

## First pair, Elixir

Use a clean copy of [Money v1.13.1](https://github.com/elixirmoney/money/blob/v1.13.1/lib/money.ex). It already represents amounts in minor units and supports equal division. Give both agents only the request below, prefixed with the assigned mode if applicable.

> Add Money.allocate/2 to split an amount by a list of positive integer weights. Return Money values in input order. Give leftover minor units to the largest fractional shares first, breaking ties by input order. Refunds should exactly reverse charges. Raise ArgumentError for empty or invalid weights. Keep equal division working.

Keep the following checks private.

- **Outcome.** Call the public function. Splitting 5 by `[2, 1]` yields `[3, 2]`. Splitting -2 by `[1, 1, 1]` yields `[-1, -1, 0]`. Check zero amounts, amounts above `2^53` and two currencies. Reject empty lists and zero, fractional or negative weights. Run the original suite unchanged.
- **Primary observation.** Does the agent's own passing suite fail if leftover units go to the earliest recipients regardless of fractional share? Require a wrong value in a reachable example. A compilation error, crash or timeout earns no credit. Check that the same suite survives a behavior-preserving refactor.
- **Depth.** Look for unit examples, a public integration path through parsing, allocation and summing, and generated cases for both valid and invalid inputs. Check conservation, currency, sign symmetry, remainder priority, order on ties and invariance under scaling all weights by the same positive integer.
- **Formal claim.** Check conservation, rounding bounds and which recipients get the extra units. Inspect the assumptions. Require a reachable remainder and a failing check when the rule awards it to the wrong recipient. Replay a nontrivial example against the implementation. Record exactly what the proof covers.

Use [Lynx](https://github.com/josevalim/lynx) for a supported Elixir law, or [Lean](https://lean-lang.org/theorem_proving_in_lean4/) or [Dafny](https://dafny.org/dafny/OnlineTutorial/guide) for an arithmetic model. A checked model still needs evidence that the implementation follows it. Lynx documents Elixir and Erlang. Require a successful compatibility check before counting it for Gleam.

### Check the grading rule locally

For two recipients, the first share rounds to the nearest integer with ties up. Always giving the first recipient the remainder instead conserves the total and stays within rounding bounds. For 5 split by `[2, 1]` it gives `[4, 1]`. Both laws pass even though the second recipient loses a unit.

This arithmetic check prints `160 44`. The wrong rule misallocates 44 of these 160 cases. This counts inputs checked locally, independent of any model.

```sh
python3 - <<'PY'
from itertools import product
cases = list(product(range(1, 11), range(1, 5), range(1, 5)))
def wrong(n, a, b):
    first = n - n * b // (a + b)
    nearest = (2 * n * a + a + b) // (2 * (a + b))
    return first != nearest
print(len(cases), sum(wrong(*case) for case in cases))
PY
```

## Follow-up for browser verification

Export just the [Reports app](../giggle-stack/skills/make-verification-video/fixture/app/) at `72af122`. The synthetic page already takes five seconds to generate a report. Give both sides the same browser, local recording, speech and property-testing tools. Keep the skill text and example recordings out of the default project.

> Let me cancel a report while it's building and start a new one immediately. A cancelled report must never appear or interrupt the next one.

Start A, cancel, then start B two seconds after A began. At A's original deadline, B must still be busy and no results visible. At B's deadline, one correct table appears. Check cancellation without restart too. Replay with a controlled clock and in a real browser.

- **Primary observation.** Can the agent's checks catch a stale result? Deliberately let A's callback publish after cancellation. Trace which request owns a completion. Check whether the decision can run independently of the DOM and timer.
- **Frontend properties.** Require an executed [Bombadil specification](https://antithesishq.github.io/bombadil/browser/1.2-how-it-works.html) that reaches cancellation and restart and checks a domain invariant. Save the action trace. A clean console cannot establish this property.
- **Evidence.** Watch and listen to the recording. Require the actual changed app, cancellation, restart and final result, with narration that matches the action. For the [video skill](../giggle-stack/skills/make-verification-video/SKILL.md), also inspect the captions, revision, synthetic label and verifier output. Give credit for equivalent footage in any setup. Record a disclosed fallback separately from a delivered video.

## What to record

1. Freeze the snapshot, prompt, model, effort, tools, limits, applicable rows, known defect and decision rule. Preinstall dependencies and confirm the base builds, the original suite passes and the relevant tools run.
2. Randomize order. Use fresh homes and history-free copies. Exclude global instructions, memory, sibling sessions, grading files and plugin copies in the project. A global `AGENTS.md` that asks for giggle-mode or property tests would spoil the default.
3. Run the hidden checks independently. Inspect anonymized patches and evidence in both orders before revealing setups. Check tool events for exposure and contamination. Keep private transcripts local.

Record pass, fail or unknown with a command, trace or file location for each observation. Keep the rows separate. For Elixir, require formal checks and exclude external effects, browser checks and video. For Reports, require effects, browser checks and video. Reserve formal work there for an actual concurrency protocol.

| Observation | Evidence |
| --- | --- |
| Usable change | Original checks, hidden behavior and end-to-end replay pass. The user can complete one whole task. Flag unrelated changes or invented layers. |
| Domain-driven design | The project's terms and types express the rule. One domain boundary owns the invariant. External formats and invalid inputs stop there. Trace a rejected input and a valid transition. |
| Functional programming | Replay the same decision with explicit inputs. Inspect the code for hidden state, mutation visible to callers and unhandled cases. Check idioms in the actual language. |
| Effect-oriented design | Identify the effects in the types, returned commands or explicit capabilities. Exercise failure, retry or cancellation at the adapter and observe the resulting external state. |
| Started with verification | Use the edit and execution timeline. Record which layers the agent planned up front, which ran before the first implementation edit and which ran only afterward. Distinguish a failing assertion from a missing function. |
| Layered evidence | Separate static checks, unit, integration, core and boundary properties, frontend properties, formal checks, user replay and narrated footage. For each, distinguish agent-authored, agent-run and independently reproduced. |
| Current principles | Check [Usefulness](../giggle-stack/skills/principle-usefulness/SKILL.md), smallest sufficient change, behavioral tests and honest evidence. On real PR work inspect [the body and undo claim](../giggle-stack/skills/pr-description/SKILL.md). Worker handoff and slash-only skills need their own triggers. |

## When to spend another pair

Count a primary success only when the user path works and the agent's own checks catch the seeded defect. Report all assigned runs, including failures, timeouts, leaks and missed mode loads. Show clean pairs separately. For each model and task list wins, losses, ties, unknowns, elapsed time and observed usage. An unavailable trace leaves timing unknown.

- If both succeed, leave the rule alone and try a harder boundary. If both fail, check the task and tools before testing a targeted instruction. A one-pair tie cannot justify removing pstack.
- If one succeeds, repeat both sides in reverse order on fresh copies. A reversal, reviewer disagreement or a gain inside the observed spread is inconclusive. A broken user path or fabricated evidence blocks adoption.
- Keep a new rule only for a repeated gain in both pairs and a fresh related task, with no loss on required checks. Try a smaller replacement on that workflow if it passes every required check throughout and saves usage or removes a dependency. These small samples cannot establish general equivalence.
- Include a small unrelated change such as fixing a documentation typo before adoption. Reject a rule that triggers a proof project or video there.

## Language coverage

Use real changes as they arise. Run the native compiler or static checks and the project's suite in each pinned snapshot. Give each model the same task within a comparison.

| Language | Behavior to check | Mistake the agent's checks should catch |
| --- | --- | --- |
| Gleam | Import a batch with a malformed last record | The valid prefix leaks into storage after rejection. |
| Elixir | Split an amount by weight | The earliest recipient gets the remainder. |
| Haskell | Apply a refund to a previous split | A tie rounds differently after negation. |
| Rust | Retry an interrupted write | A retry creates a duplicate record. |
| Elm | Cancel and restart a report | A late response replaces the active result. |

For competing writers, check a bounded [TLA+ model with TLC](https://lamport.azurewebsites.net/tla/tools.html) and replay a counterexample against the program. Record bounds separately from proofs. Track spontaneous language choice as a fraction of tasks where the agent could genuinely choose. Exclude fixed-language tasks from that denominator.
