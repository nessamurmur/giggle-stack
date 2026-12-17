# Making `/try-it-out` explainers teach

Goal: `/try-it-out` should build explainers that measurably teach the reader something about their own code. Mechanical rules move from the skill's text into a checker. Rules that take judgment stay in the text only if an ablation shows they help.

Status: research, audit, checker prototype and a reader pilot are done. The ablation itself has not run. The skill text is unchanged on this branch.

## What we found

1. **The widgets agents make are tidy, but they rarely teach.** The checker ran on 46 real widgets: 42 from the Codex eval, 3 from headless Claude and 1 from a Claude desktop session. After fixing checker artifacts, 45 pass every hygiene check and the 46th misses only screen-reader announcements. Only 3 of the 46 ask for a prediction, and a prediction is the lever with the strongest evidence.
2. **The skill steers toward weak explainers.** Its example interactive explainer is "move the same undo sentence between PR sections and show the hook's verdict". A widget built from that example, [weak.html](pilot/weak.html), taught reader agents nothing they couldn't guess (pilot 2).
3. **Hygiene checks are not quality evidence.** EE-Eval (arXiv 2606.31012) found that LLM-written Playwright tests correlated −0.60 with human interactivity ratings. A state-machine comparison correlated 0.73 with interactivity and 0.58 with pedagogy. The checker here is a floor. It never says an explainer is good.
4. **Reader agents can rank explainers, but only on rules they can't guess.** On the real hook, readers with no explanation already scored 9 or 10 of 10, so nothing separated (pilot 1). On a counterfactual hook with two surprising rules, the good widget scored 36/36, static text 34/36, the weak widget 28/36 and no explanation 29/36 (pilot 2).
5. **What made the good widget good was the sandbox.** Readers who reached the editable body tested their own hypotheses, as many as 16 turns, and found rules the guided cases never showed. The one rule static readers missed, the curly apostrophe, appears in no case.

## Research, ranked for this setting

The full reports are not in the repo. Sources are cited inline. Evidence labels: **meta** is a meta-analysis, **RCT** is a controlled study, **prac** is practitioner judgment.

| Rule | Evidence | Source |
|---|---|---|
| The reader commits to a prediction before seeing the result | RCT, meta for pretesting | Crouch et al. 2004; Kim, Reinecke & Hullman 2017; Pan & Carpenter 2023 |
| The reader produces something: a guess, a why, their own test case. Dragging a slider alone is only "active" | meta, d = 0.71 | Chi & Wylie 2014 (ICAP); Mayer 2021 |
| Cut everything that isn't the mechanism | meta, d = 0.86 | Mayer 2021 coherence |
| The control, its result and their labels sit together | meta, d = 0.82 | Mayer 2021 spatial contiguity; PhET |
| The reader sets the pace in discrete steps. Motion helps only when the lesson is about motion | meta, d = 0.67 for segmenting; animation itself g = 0.23 | Mayer 2021; Tversky et al. 2002; Berney & Bétrancourt 2016 |
| A wrong default teaches the wrong rule. Check the starting state against the code | RCT | PhET (correct predictions fell from 91% to 17%) |
| Ask a question; don't give step-by-step directions | obs | Chamberlain et al. 2014 |
| After the attempt, state the mechanism in one sentence and point to the code | meta, g = 0.36 | Sinha & Kapur 2021 |

**These backfire for expert readers, which our readers are** (Kalyuga 2007):
- Explanatory text that restates the visual: d = +1.67 for novices, −0.44 for experts.
- Narrated animation: +1.18 for novices, −0.62 for experts.
- Worked examples instead of exploration.

So the reply should not walk through the widget step by step, and the widget should not restate what it shows. Experts also tend to skip exploring ("performance mode", PhET). A prediction prompt counters that.

**Prior art.** None of these publish an evaluation of learning:
- OpenAI's Visualize skill, installed locally with Codex.
- Google's Generative UI prompt (arXiv 2604.09577).
- dmccreary's microsim-generator.
- Six community explainer skills.

Two related papers do measure something:
- Generative Interfaces (arXiv 2508.19227) ablated two process rules: a per-request rubric added about 17 points and one revision round about 14. Those scores are preference ratings, not learning.
- Google's Learn Your Way RCT (n = 60) is the only learning-outcome trial we found. Retention was 78% against 67%, but it can't isolate which feature mattered.

## Sentence by sentence: mechanical or judgment

**Mechanical.** These move to [check.mjs](check.mjs) and come out of the skill text:

| Skill text | Check |
|---|---|
| Build a working example the reader can use or watch | `renders`, `interactive`, `controls-respond`, `no-errors-on-use` |
| Keep actions local, including Save or Send | `stays-local` (requests outside the CDN allowlist) |
| Keep the action and its result in view together | `result-in-view` (the change lands on the control's screen at 352×640) |
| Try it at chat width with a keyboard | `fits-phone` (320 px of content), `keyboard-reachable`, `named-controls`, and every control activated by keyboard |
| Exercise retry or replay where present | `reset-restores`, plus the Retry case inside `controls-respond` |
| Start paused for reduced motion | `still-when-reduced` |
| (new) Round displayed numbers | `clean-numbers`, `clean-numbers-on-use` |
| (new) Announce changing results | `announced` (changed text sits in a live region) |

Two more checks belong on the transcript, not the widget. One: a screenshot, code block or prose walkthrough doesn't fulfill the request. Two: the render path. The render-path sentence stays, because the agent needs the tool names.

**Judgment.** These are candidates for the ablation:

| Block | Text today or proposed |
|---|---|
| J1 framing | Start with the question they want to answer and a case they recognize |
| J2 format menu | Honor the requested format, else the simplest that reveals the behavior, plus the four format bullets |
| J3 grounding | Use the names and units from the work. Ground outcomes in code, data or a trace. Label mock data and assumptions |
| J4 coherence | Leave out unrelated controls and code listings |
| J5 reply | Lead with the experience, give one move to try and point to the rule. Don't narrate what the widget shows |
| J6 honesty | Check the starting state and a changed result against the source. Say what you couldn't verify |
| N1 predict first | Hide each outcome until the reader commits a guess, then show the guess beside the result |
| N2 sandbox | After the guided cases, let the reader try their own input against the same rule |
| N3 edge cases | Choose cases at the rule's edges, where a reasonable guess is wrong |
| N4 rubric | Before building, write 2 to 4 criteria for this request. Judge the draft against them and revise once |

## The checker

```sh
node evals/try-it-out/quality/check.mjs widget.html            # a show_widget fragment or a whole page
WIDGET_HOST_CSS=<visualize.css> node evals/try-it-out/quality/check.mjs widget.html   # with Codex's host styles
node --test evals/try-it-out/quality/check.test.mjs           # each check fails its broken fixture; the good widget passes all
```

Each control runs from a fresh load. If a control does nothing on a fresh page, like a Retry before anything has run, the checker presses it again after using another control.

The audit surfaced five checker bugs, each fixed:
- the control markers were lost on each fresh load;
- re-pressing the already-selected option counted as a failure;
- a disabled Back button counted as unreachable;
- missing host CSS caused all 12 phone-width failures;
- no-op-at-start controls counted as dead.

The fixture test also caught a real syntax error in this pilot's own good widget.

**Limits:**
- The checker only sees controls present on first load, so content revealed later, like the good widget's sandbox, is never exercised.
- Layout needs the harness's real CSS.
- Canvas changes count as pixel changes, with no semantics.
- It needs Playwright and Chromium, which a Codex sandbox may lack.

## Pilot: can transfer questions rank explainers?

[run.mjs](pilot/run.mjs) gives a reader agent (Sonnet) the explainer:
- a widget, seen through [view.mjs](pilot/view.mjs);
- the [static](pilot/static.md) text;
- or nothing.

It then asks transfer questions about new PR bodies, with the explainer taken away. The answer key comes from the real hook ([make-questions.py](pilot/make-questions.py)). The good widget's verdicts come from a JavaScript port, and [port.test.mjs](pilot/port.test.mjs) checks the port against the Python hook on 3,000 generated bodies.

| | No explanation | Static | Weak widget | Good widget |
|---|---|---|---|---|
| Pilot 1, real hook, 10 questions | 9, 9, 10 | 10, 10, 10 | 10, 10, 9 | 9, 10, 10 |
| Pilot 2, counterfactual hook, 12 questions | 10, 9, 10 | 12, 11, 11 | 9, 9, 10 | 12, 12, 12 |

Each pilot cost about $1.10.

In pilot 2, every reader without the good widget or the static text missed both questions about H3 headings. The static readers missed only the curly apostrophe, which none of its cases shows.

**What this measure can and can't do:**
- Reader agents measure whether an explainer conveys rules the reader couldn't guess, and whether it misleads.
- They don't measure what prediction does for people. A model gains nothing from committing to a guess.
- N1 needs human readers.
- Questions must be chosen where readers with no explanation get them wrong. Without that, every arm hits the ceiling.

## Proposed ablation

- **Scenarios.** Four, each with a code oracle and rules readers can't guess:
  - the PR hook, counterfactual version;
  - the Demiplane importer re-import (the existing `confirm-import.mjs` oracle);
  - the pager double ring (the order-event handlers);
  - worktree cleanup (which files survive).
- **Question selection.** Questions are generated from the oracle. Keep only those that readers with no explanation miss at least half the time. This step is mechanical.
- **Arms**, 12 in total:
  - today's skill;
  - the proposed skill, which is today's plus N1 to N4 with the mechanical sentences removed and the checker run as a step;
  - the proposed skill minus one block, for each of J1 to J5 and N1 to N4 (9 arms);
  - a minimal skill: render path plus checker only.
- **Authors.** Headless Claude on Opus, which writes the widget to a file. Three widgets per arm per scenario: 12 × 4 × 3 = 144 widgets.
- **Readers.** Three Sonnet readers per widget, 432 in total. Score transfer accuracy, the checker results and the author's token cost.
- **Analysis.** Compare each block's leave-one-out arm with the full proposed skill, pooled over scenarios. Cut a block when removing it doesn't lower transfer.
- **Cost estimate:** about $100 for authors and $65 for readers, about $170 in all. At 6 parallel runs it takes 3 to 4 hours. That's based on pilot costs of about $0.20 per widget reader and about $0.50 to $1 per Opus author. The per-author cost is a guess, since no author ran in this pilot.
- **Human readers**, for what agents can't show:
  - Run 4 to 6 think-aloud sessions comparing the proposed skill with and without N1, using the PhET protocol: a prediction before, near transfer and troubleshooting right after, far transfer 2 to 7 days later.
  - Each reader gets one mechanism as a widget and another as matched static text, counterbalanced.
  - With n = 20, a paired test detects only about d = 0.65, so humans find the large effects and the why.

## Proposed skill diff (not applied)

```diff
- Build a working example the reader can use or watch in the conversation. Start with the question they want to answer and a case they recognize.
+ Build a working example that lets the reader find the rule. Start with the question they want to answer and the case where a reasonable guess is wrong.
- - **Interactive explainer.** Start at the surprising result. Let the reader change one input and see what changes. For example, move the same undo sentence between PR sections and show the hook's verdict.
+ - **Interactive explainer.** Show a case and hide its outcome until the reader guesses. Show the guess beside the result and the line of code that decided it. After two or three cases at the rule's edges, let the reader try their own input.
  ...
- Keep actions local, including anything labeled Save or Send.
- Keep the action and its result in view together. Leave out unrelated controls and code listings.
+ Leave out unrelated controls and code listings. Don't restate in text what the widget shows.
- Try it at chat width with a keyboard. Check the starting state and a changed result against the source. Exercise retry or replay where present. Say what you couldn't verify.
+ Run `scripts/check.mjs` on the widget and fix what fails. Check the starting state and a changed result against the source. Say what you couldn't verify.
```

## Ablation results (2026-12-17)

`ablation/ablate.mjs` ran 40 cells. Each cell had one Opus author and two Sonnet readers. Readers answered only the transfer questions that no-explanation readers miss. The run cost $45.

| arm | cells | transfer accuracy | cells with a checker failure |
|---|---|---|---|
| current (PR #43 text) | 8 | 99.7% | 4 of 8 (`announced` 2) |
| proposed | 8 | 98.9% | 8 of 8 (`announced` 7) |
| minimal (122 words) | 8 | 97.9% | 7 of 8 (`announced` 7) |
| each leave-one-out arm | 1–2, hook and config only | 88–100% | not compared |

Readers given no explainer scored 0–27% on the same questions.

- **Teaching.** Any working widget took LLM readers from near 0 to near 100%. That held even under the minimal skill, and on all four scenarios. The skill's teaching sentences have no effect this eval can see. It can't keep, prune or justify them. A reader who explores freely and answers from memory isn't the reader predict-first is for, so those sentences need the human session in `human/PROTOCOL.md`.
- **Hygiene.** The mechanical sentences seem to matter. Today's skill asks the author to try the widget with a keyboard at chat and phone width. Its widgets failed the checker in 4 of 8 cells; the other two arms failed in 7 and 8. The difference is mostly `announced`, the live region a screen reader reads after an action. With 8 cells per arm this is a signal, not a measurement. Remove those sentences only if the checker runs in the skill's place.
- **Cost.** Authors under the minimal skill spent less: $0.89 per cell against $1.05–1.08.

## Decisions for the owner

1. Run the agent ablation, at about $170, before changing the skill text? Or ship the proposed diff now and let the ablation trim it?
2. Should the checker run inside the skill (needs Playwright where the agent runs), as a hook, or only in evals?
3. Who are the human readers for N1, and is about 30 minutes each acceptable?
4. Should `/try-it-out` sometimes decline and answer in a sentence, when one input with a few states doesn't reward exploring?
