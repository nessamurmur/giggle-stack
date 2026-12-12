# Migrating a pstack rule

Start with a decision you would change in review. A pstack file can contain several decisions. Several files can describe the same one.

## Current experiments

The [collaboration pilot](collaboration/RESULTS.md) compared two walkthroughs. Giggle-mode now owns explanations through [walk-me-through](../giggle-stack/skills/walk-me-through/SKILL.md). The upstream commands remain available. Recheck the archived evidence with `./eval replay collaboration` whenever you change the advice. To check actual routing without buying another pair, inspect the next ordinary walkthrough with permission. Record the skill files the agent read, the choice they affected and what the reader could do next. Keep the live comparison closed.

The recurring comparison still targets [Model the decision and its effects](domain-effects/rule.md) on the [pickup desk](domain-effects/PREREG.md). That draft is outside the plugin. The shipped mode still loads the pinned pstack.

The [Elixir pair](allocation-2026-12/RESULTS.md) showed two working pure functions. It gave us no way to tell who owned an effect. The next question is whether the agent can prevent a duplicate page **and** let us replay why it chose to page someone, without contacting a pager.

## Capture the next rule during ordinary work

When accepting a patch or asking for a revision, save one short observation with the relevant diff or trace. Keep private examples local. Use these questions when the choice matters.

1. Which decision would I keep or change? Point to the actual input and result.
2. What would I prefer if both implementations worked? What would make the extra structure worthwhile?
3. Where would following my preference be a mistake?
4. What would change my mind? Name a check, a second example or a simpler alternative.

For the pickup desk, a closure can correctly suppress duplicate pages. The draft asks for a decision that can also run without the pager. A reviewer can replay an order history and inspect the requested effect. If that takes a framework to express, the draft has a cost. A label change should need neither a state machine nor a new interface.

## Choose the smallest change

| Observation | Action |
| --- | --- |
| A tool can reject the mistake reliably | Put the check in the project that owns the behavior. Keep the shared instruction short. |
| The default agent already succeeds | Keep the example for regression checks. Spend no more context on it unless real work exposes a gap. |
| pstack helps and the decision fits | Keep that upstream behavior. Record the dependency before considering removal. |
| The right choice depends on the problem | Draft one original principle with a trigger, a decision and a case where it should stay silent. |
| The decision is sound but the agent skips a step | Change the workflow skill or its routing. Measure whether the agent reaches the right artifact. |

## Compare and migrate

1. **Isolate the advice.** Freeze the prompt, setup, failure and acceptance rule. Hold the tools fixed. Supply the upstream text to one run and the draft to the other. Keep the judge's checks hidden. A text comparison says nothing about whether the router loads the text.
2. **Remove the advice.** If the two tie, try an unaided session on the same task. If both pass again, stop spending on that case. If both fail, inspect the failure before adding more rules.
3. **Check transfer.** Repeat a win in reverse order. Try a different real change and a small unrelated edit. A template that adds ceremony to the unrelated edit needs revision. Apply the [pilot decision rules](PILOT.md#when-to-spend-another-pair).
4. **Review the tradeoff.** Show both anonymous patches, tests and usage. Record which one you would merge and the line that decided it. A machine can reject a duplicate page. Only a reviewer can say whether the design is worth maintaining.
5. **Switch one decision.** After review, add the local skill, replace the matching upstream trigger in giggle-mode, update the worker if it makes that decision, and follow the [repo checks](../CONTRIBUTING.md#ready-to-merge). Keep unrelated upstream rules intact. Check an actual invocation for both routing and behavior. Revert the change if either regresses.
6. **Remove the dependency last.** Inventory the remaining playbooks, skills, worker instructions, manifests and [contract tests](../tests/test_pstack_contract.py). Retire each dependency when its replacement works or the behavior proves unnecessary. Remove the hard requirement only after a clean install without pstack completes a real task.

Keep each verdict in the experiment's results with the date, model, client, upstream pin, draft revision, counterexample and next decision. Revisit it when a model, upstream rule or real failure changes the evidence. Preserve the [license and attribution](../LICENSE). Keep upstream bodies in their pinned checkout.

## Recurring check

The local Codex automation checks every four weeks on Wednesday at 10 a.m. Toronto time. One wake may run **at most one pair**. Checking out this repo starts no scheduled jobs.

- Read Codex usage before starting, between sessions and after finishing. Require ordinary included ChatGPT access, no limit warning, no paid fallback and at least 50% remaining in every active window. If usage, login, isolation or billing is uncertain, skip. Never buy or reset quota.
- Read `./eval report` and the latest human review first. Run [one comparison](README.md#run-one-subscription-comparison) with `./eval run domain-effects --model astra` and the applicable order flag. The client reads account limits and sends just the eligibility fields and windows to the [guard](quota.mjs). Every candidate gets a fresh home and workspace. Only the client sees the read-only login. The grader runs offline without credentials.
- Use the same Astra 6.3 version at low effort for both sessions, two minutes each. No extra agents, model judges or retries. Stop before the second if a window changes identity, resets or rises by at least one percentage point. The meter is shared and rounded. These checks limit starts, not the exact cost of a running session or the wake itself.
- Run only the current experiment and its next eligible comparison. Stop on a retired case, a pending review or missing prerequisites. Report a counterexample or the observed output, usage readings and the next decision. Never modify or publish the plugin from a scheduled run.
