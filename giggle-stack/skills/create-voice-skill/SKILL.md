---
name: create-voice-skill
description: "Use for /create-voice-skill or requests to build a skill that writes in someone's voice. Uses stylometry on their writing samples to capture style while delegating writing quality to pstack's technical-writing skill."
---

# Create a voice skill

Build a skill that reproduces one person's writing style from measured samples while keeping writing-quality rules in pstack's `technical-writing` skill. Set `$SKILL` to this directory.

## 1. Gather the corpus

Follow the user's directions for where samples live (local files or folders, git commits or pull requests, URLs, docs, or pasted text). Ask one question if no source is given.

- Collect only text authored by that person. Exclude heavy edits by others, generated text, and quoted passages.
- Save one sample per `.md` or `.txt` file in a temporary corpus folder. Name files by source or genre so spread checks spot register shifts.
- Target at least 1,500 prose words across at least 3 samples. Below 300 prose words, stop and ask for more samples. Between 300 and 1,499 words, continue and note the thin-corpus limit in the generated skill.
- Pick the output skill folder from the user's prompt. Otherwise default to `voice-<slug>` inside the repo's existing skills directory (`.cursor/skills/`, `.claude/skills/`, or `.agents/skills/`).

## 2. Measure with stylometry

Run the stylometry script against the corpus folder and save `profile.json` in the generated skill folder.

```sh
python3 "$SKILL/scripts/stylometry.py" measure <corpus-dir> --out <skill-dir>/profile.json --format markdown
```

Read both the measurement report and at least 3 raw samples across the length and tone spread to capture habits counts miss.

- Opening and closing moves
- Argument order (claim first vs story first, concrete examples vs abstractions, how tradeoffs appear)
- Tone, humor, directness, and stance toward the reader
- Signature absences (devices the author avoids)

If `corpus.register_mixed` is true or per-sample medians diverge sharply across genres, document each register separately instead of averaging them into one voice.

## 3. Separate quality from style

Read pstack's `technical-writing` and `unslop` skills before drafting the voice skill. Locate them the way [pstack-command.md](../giggle-mode/pstack-command.md) locates pstack skills (`technical-writing` and `unslop` under pstack's skills folder).

Enforce this boundary.

- **Quality stays in `technical-writing` and `unslop`.** Delegate Diátaxis modes, clarity, specificity, active voice, cutting filler, removing ambiguity, and removing AI tells. Never copy or paraphrase those rules into the generated voice skill.
- **Style lives in the generated voice skill.** Include only traits that distinguish this author's cadence, punctuation, perspective, register, lexical choices, and rhetorical moves.
- **Overrides require corpus proof.** Check `technical_writing_tensions.overrides` in the stylometry output. Override a `technical-writing` surface rule (such as em dashes, semicolons, sentence-length limits, first-person singular, or conversational markers) only when the corpus shows a consistent pattern across samples, and record the measured rate and sample share. When raw samples consistently rely on qualitative devices such as scene-setting, sensory imagery, or concrete analogies, document those as genre-scoped overrides for essays or commentary so literal-prose defaults do not flatten the voice, while keeping dry Reference and How-to docs under `technical-writing`. Leave every aligned rule to `technical-writing`.

## 4. Write the voice skill

Write `<skill-dir>/SKILL.md` beside `<skill-dir>/profile.json`. Keep it under 120 lines so every line changes a writing choice.

Include YAML frontmatter with `name` matching the folder and a `description` naming the author, genres covered, and when to apply it. Include these sections.

1. **Foundation.** Instruct the agent to read and follow pstack's `technical-writing` and `unslop` skills for writing quality and structure. List only the measured and qualitative overrides where this voice intentionally departs from `technical-writing`, with rates and genre scope.
2. **Measured cadence and mechanics.** State the target bands from `profile.json` (sentence-length median and IQR, burstiness, paragraph shape, contraction rate, pronoun mix, punctuation per 1,000 words, sentence-initial habits, and formatting density). Ignore zero counts for `code_blocks` or `inline_code` when the source corpus contains no code so `technical-writing`'s code-font rule stays intact on technical topics.
3. **Voice moves and lexicon.** Document opening and closing habits, argument structure, tone, recurring multi-word phrases, and what breaks the voice. Add a **Registers** subsection only when the corpus mixes genres.
4. **Anchor excerpts.** Quote 2 to 4 short verbatim passages (1 to 3 sentences each) that show the cadence. Instruct future agents to match the rhythm, not copy the topic words.
5. **Self-check.** Give the exact `compare` command against `profile.json`, and state explicitly that `compare` is a drift detector for clear outliers and `unslop` tells, not an 18/18 score to chase. Never pad a draft with wooden phrasing or mechanical repetition just to pull a borderline metric into band.

Keep fetched raw corpora out of git. Check that `<skill-dir>/SKILL.md` and `<skill-dir>/profile.json` contain no private home paths, credentials, or confidential excerpts.

## 5. Prove the generated skill

Never hand over an untested voice skill.

1. Follow `technical-writing` and the new `<skill-dir>/SKILL.md` to draft one 250-to-400-word calibration piece on a realistic topic in the author's domain.
2. Check the draft against the saved profile.

```sh
python3 "$SKILL/scripts/stylometry.py" compare --profile <skill-dir>/profile.json <draft-file> --format markdown
```

3. Treat `compare` as a drift check, not a perfection target. Fix clear voice misses or `unslop` AI tells by tightening the skill rules (not by overfitting one draft or forcing every borderline metric into band with repetitive phrasing), then run the calibration check once more if you changed the skill.
4. Delete temporary corpus and scratch draft files unless the user asked to keep them.
5. Report the generated skill path, corpus size and any sufficiency or register warnings, the measured overrides against `technical-writing`, and the calibration `compare` summary.
