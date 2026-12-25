# Pilot results (2026-12)

Pilot run at commit `df390d8` against the four locked public-domain authors in [PREREG.md](PREREG.md), using isolated subagent sessions (`k = 1` per `(author, topic)` cell, same-vendor model and judge). Author names were stripped from all authoring and drafting folders (`elm`, `birch`, `cedar`, `maple`) so cold drafting sessions could not use memorized author names.

## Offline sensitivity gate

Ran [fetch_corpus.py](fetch_corpus.py) and [score.py](score.py) `sensitivity` on 60 cleaned essays (204,138 prose words across `wells-barnett` 20, `du-bois` 13, `keller` 16, `woolf` 11).

- Burrows' Cosine Delta leave-one-out accuracy: 96.7% (58/60)
- Character 4-gram cosine leave-one-out accuracy: 98.3% (59/60)
- Gate (`>= 90%` on both): **PASS**

## Phase 1 authoring and boundary audit (8 sessions)

All 8 generated skills (4 Arm A with `create-voice-skill` and `stylometry.py`, 4 Arm B prose-only) passed `score.py audit-skill` at 57 to 70 lines each, with zero copied `technical-writing` boilerplate, zero author-name leaks, and zero local home paths. All 4 Arm A skills completed `stylometry.py measure`, read raw samples, and ran calibration checks. `a-maple` (`woolf`) detected `register_mixed: true` and documented both registers separately.

## Phase 2 cold drafting and independent held-out attribution (20 sessions)

Each cold session saw only its assigned skill (or `technical-writing` plus `unslop` for Arm C) and one neutral modern engineering brief (T1 Redis cache invalidation, T2 Postgres zero-downtime migration), with no access to the training samples. Drafts were scored against the unseen 30% held-out corpora (`heldout/<author>/`).

| Arm | Cells | Cosine Delta top-1 | Mean Delta (margin) | Char 4-gram top-1 | Mean Char4 (margin) | Max train overlap | `unslop` tells | Brief facts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** (`create-voice-skill` + `stylometry.py`) | 8 | 4/8 (50.0%) | 0.9030 (-0.0105) | 3/8 (37.5%) | 0.7168 (-0.0018) | 5 words | 0 | 100% |
| **B** (prose-only voice skill) | 8 | 3/8 (37.5%) | 0.9252 (-0.0453) | 3/8 (37.5%) | 0.7239 (-0.0019) | 3 words | 0 | 100% |
| **C** (`technical-writing` + `unslop` floor) | 8 | 2/8 (25.0%) | 1.0059 (-0.0581) | 2/8 (25.0%) | 0.6386 (-0.0063) | 5 words | 0 | 100% |

Negative controls (`POST /v1/tokens/revoke` dry Diátaxis Reference page with Arm A `du-bois` and `keller` skills loaded) passed 2/2. Both sessions stayed in Reference mode with 0 first-person singular pronouns, 0 em dashes, and 0 semicolons while including every required status code and field.

## Blinded review and human check

Two swapped-order passes of a same-vendor blinded judge (flips counted as ties) scored all 8 Arm A vs Arm B pairs beside 2 real held-out excerpts per author.

- **Writing quality (same-vendor judge).** Arm A won 5 to 1 (2 flips/ties).
- **Voice match (same-vendor judge).** Arm A edged Arm B 4 to 3 (1 flip/tie). Arm A swept `wells-barnett` (2 to 0) and `du-bois` (2 to 0); Arm B won `keller` (0 to 2) and `woolf` T2 (0 to 1, T1 flipped).
- **Human blind check (1 pair, `du-bois` T1).** The operator read anonymous openings from Arm A and Arm B without labels and preferred **Arm B** for its scene-setting opening and lyrical imagery, disagreeing with the same-vendor judge.

## What changed from this pilot

Direct reading of the drafts plus the human blind pick surfaced two failure modes in the initial [create-voice-skill](../../giggle-stack/skills/create-voice-skill/SKILL.md) wording.

1. Chasing `18/18` in-band on `stylometry.py compare` pushed short drafts (especially `keller`) into mechanical repetition to hit exact `MATTR-100` and pronoun counts. Updated Steps 4 and 5 to treat `compare` as a drift detector rather than an 18/18 optimization target.
2. Treating `technical-writing`'s literal-prose default as overriding qualitative literary devices flattened scene-setting and imagery in essay genres (visible in the human pick on `du-bois` T1). Updated Step 3 to document recurring qualitative devices as genre-scoped overrides for essays and commentary while keeping Reference and How-to docs strictly under `technical-writing`.

## Follow-up trial (`b248708`, `A-v2` on `du-bois` and `keller`)

Re-ran Phase 1 authoring and Phase 2 cold drafting with the revised `b248708` skill on `du-bois` and `keller` across both briefs plus 2 fresh dry Reference negative controls (8 isolated sessions).

| Arm | Cells | Held-out Cosine Delta (margin) | Held-out Char 4-gram (margin) | `unslop` tells | Brief facts | Negative controls |
| --- | ---: | ---: | ---: | ---: | :---: | :---: |
| **A-v2** (`b248708`) | 4 | 0.9090 (-0.0190) | 0.7729 (-0.0019) | 0 | 100% | 2/2 PASS |
| **A-v1** (`df390d8`) | 4 | 0.8779 (+0.0254) | 0.6969 (-0.0058) | 0 | 100% | 2/2 PASS |
| **B** (prose-only) | 4 | 0.9269 (-0.0881) | 0.7515 (-0.0023) | 0 | 100% | n/a |

- Both `A-v2` authoring sessions obeyed the anti-overfitting guardrail (stopping at 17/18 calibration instead of padding a borderline `MATTR-100`).
- On swapped-order same-vendor blinded review, `A-v2` swept `A-v1` 4 to 0 on voice (while `A-v1` led 2 to 0 with 2 flips on writing quality because `A-v1` stayed drier). Against `B`, `A-v2` beat `B` on `du-bois` (2 to 0 quality, 1 to 0 with 1 flip on voice) while `B` led `keller` (0 to 2).
- Reading the `keller` T2 draft revealed that `inline_code: 0.0` from a 1908 non-code corpus caused the cold drafter to omit backticks around SQL identifiers. Added one line in Step 4 of [create-voice-skill](../../giggle-stack/skills/create-voice-skill/SKILL.md) to ignore zero code counts on non-code corpora so `technical-writing`'s code-font rule stays intact.

## Limits

This pilot ran `k = 1` per `(author, topic)` cell on one model family with a same-vendor judge and one human-judged pair. Full [PREREG.md](PREREG.md) promotion requires `k >= 3` repeats, a cross-vendor judge, and blinded human reads across all four authors after the revised `SKILL.md` wording.
