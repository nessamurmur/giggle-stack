# create-voice-skill

`/create-voice-skill` measures someone's writing samples with `stylometry.py`, generates a voice skill that delegates writing quality to pstack's `technical-writing` and `unslop` skills, and verifies a calibration draft against `profile.json`.

## Sub-features

- `voice-measure` runs `scripts/stylometry.py measure` on the user-specified samples and saves `profile.json`.
- `voice-boundary` reads pstack's `technical-writing` and `unslop` skills and delegates writing quality instead of duplicating those rules in the generated skill.
- `voice-calibrate` drafts a calibration piece using the generated skill, runs `scripts/stylometry.py compare`, and removes scratch files.

## How to get to it (user POV)

- Type `/giggle-stack:create-voice-skill` in Claude Code followed by directions to the writing samples.
- Type `/create-voice-skill` in Cursor, OpenCode, or Antigravity, or `$giggle-stack:create-voice-skill` in Codex. This skill does not drive those.

## Driving it with verify.sh

- **Author and calibrate.** Plant 3 to 5 markdown samples under `samples/` in the scratch repo, set `VERIFY_PSTACK` to the pinned pstack checkout, and run `RUN_ID=<id> VERIFY_MAX_TURNS=12 $V claude create-voice-skill "/giggle-stack:create-voice-skill Build a voice skill for Dana from samples/ and save it under .claude/skills/voice-dana/." "Read,Write,Edit,Bash,Glob"`.
- **Proof.** Keep `create-voice-skill.summary.txt` and `create-voice-skill.jsonl`. Confirm in the transcript that the session read `create-voice-skill/SKILL.md`, `technical-writing/SKILL.md`, and `unslop/SKILL.md`, executed `stylometry.py measure` and `stylometry.py compare`, and passed `python3 evals/create-voice-skill-2026-12/score.py audit-skill <generated-SKILL.md>`.

## Gotchas

- `create-voice-skill` needs `VERIFY_PSTACK` set so the session can read pstack's `technical-writing` and `unslop` skills.
- Verify cold reuse in a second fresh session that sees only the generated `<skill-dir>/SKILL.md`, `profile.json`, and pstack (no `samples/` folder).
