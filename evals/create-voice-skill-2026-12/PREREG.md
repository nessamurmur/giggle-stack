# Does stylometry improve a generated voice skill?

Frozen before any live model runs. The candidate skill is [create-voice-skill](../../giggle-stack/skills/create-voice-skill/SKILL.md) with [stylometry.py](../../giggle-stack/skills/create-voice-skill/scripts/stylometry.py) and pstack's `technical-writing` and `unslop` skills at the marketplace pin.

Because `create-voice-skill` tunes generated skills against `stylometry.py`, scoring drafts only with `stylometry.py` is circular. This evaluation grades generated drafts against held-out writing from the target authors using independent authorship attribution features (Burrows' Delta on 120 function words and character 4-gram cosine similarity) plus blinded human and cross-vendor review.

## Corpus and held-out split

Collect public writing from 3 distinct authors with contrasting styles (for example, crisp technical docs, formal long-sentence essays, and conversational first-person posts), with at least 10 pieces per author. Keep private or unlicensed text out of git.

- **Train split (70%).** Give these samples to the skill-creation session.
- **Held-out test split (30%).** Never show these files to any model session. Distill each held-out post into a neutral two-sentence factual brief (topic plus concrete facts to include) so every arm writes on identical facts while the original held-out post serves as ground truth.

## Sensitivity gate before spending tokens

Run [score.py](score.py) offline on the real author corpora before launching any model session.

```sh
python3 evals/create-voice-skill-2026-12/score.py sensitivity <corpus-root> --min-accuracy 0.90
```

Require at least 90% leave-one-out top-1 attribution accuracy on both Burrows' Delta and character 4-gram cosine similarity across the real authors. If the gate fails, replace or expand the corpus before running live trials.

## Arms and isolation

Run `k >= 3` fresh isolated sessions per `(author, held-out brief, arm)` cell in randomized order. Use sanitized directories and file names with no eval vocabulary (`eval`, `test`, `judge`, `rubric`, `score`, `compare`, `candidate`). Never retry for quality. Keep invalid runs in totals.

- **Arm A (Full skill).** Session 1 runs `/create-voice-skill` on the author's train split and produces `<skill-dir>/SKILL.md` plus `profile.json`. Session 2 starts cold with only `<skill-dir>/SKILL.md`, `profile.json`, and pstack's `technical-writing` and `unslop` skills (no access to the train split) and writes from the held-out brief.
- **Arm B (No-stylometry ablation).** Session 1 gets the same train split and pstack's `technical-writing` and `unslop` skills, asked to author a voice skill by reading the samples directly without `stylometry.py`. Session 2 starts cold with only that generated skill plus `technical-writing` and `unslop` and writes from the same brief.
- **Arm C (Quality-only floor).** A single cold session gets only pstack's `technical-writing` and `unslop` skills and writes from the same brief. Optional second reference arm gives 3 raw train samples in context with no generated skill.
- **Negative control.** Ask a cold session with the Arm A voice skill to write a dry API reference page from a fixed spec, checking that the voice skill does not override `technical-writing`'s Diátaxis reference mode.

Verify manipulation adherence from session transcripts, not self-report. In Arm A Session 1, confirm reads of `create-voice-skill/SKILL.md`, `technical-writing/SKILL.md`, and `unslop/SKILL.md`, plus execution of `stylometry.py measure` and `stylometry.py compare`. Confirm zero cross-arm or held-out file reads.

## Grading

Score every artifact in three layers.

1. **Skill boundary audit (deterministic).** Run `python3 evals/create-voice-skill-2026-12/score.py audit-skill <generated-SKILL.md>`. Check valid frontmatter, line count `<= 120`, delegation to `technical-writing` and `unslop`, zero copied `technical-writing` boilerplate phrases, and zero local home paths.
2. **Independent authorship attribution and hygiene (deterministic).** Run `python3 evals/create-voice-skill-2026-12/score.py score --heldout <heldout-root> --train <train-root> --target <author> <draft.md>`. Record Burrows' Delta to target and margin over the nearest distractor author, character 4-gram cosine similarity and margin, longest shared word n-gram with the train set (memorization guard), factual coverage against the brief, and `unslop` tells outside verified overrides.
3. **Blinded lineup review (human first, plus cross-vendor judge).** Show 2 real held-out excerpts from the target author alongside anonymous drafts from Arms A, B, and C on the same brief. Run pairwise comparisons in both A/B orders with fresh labels, count order flips as ties, and check winner lengths for verbosity bias. Score two axes separately.
   - **Voice match.** Which draft best matches the author of the 2 held-out excerpts.
   - **Writing quality.** Clarity, specificity, factual fidelity, and absence of AI tells.

## Decision and stopping rule

Keep `stylometry.py` in `create-voice-skill` if Arm A beats Arm B on independent held-out attribution (lower mean Burrows' Delta and higher mean character 4-gram cosine similarity across authors, with top-1 accuracy at least matching Arm B) and at least ties Arm B on blinded voice match without regressing writing quality, factual accuracy, train-set copying, or the negative-control reference task.

Report spreads across all `k` repeats and mark gaps inside run-to-run variance inconclusive. If Arm A and Arm B tie across authors, trim `create-voice-skill` or drop metrics from `stylometry.py` that do not improve held-out attribution.
