# go-deep

`/go-deep` rewrites a prompt and waits for the user to decide whether to run it.

## Sub-features

- `go-deep-rewrite` returns a rewritten prompt that answers the four questions.
- `go-deep-wait` stops after the rewrite. It does no work on the task.

## How to get to it (user POV)

- Type `/giggle-stack:go-deep` in Claude Code, followed by a prompt.
- Type `/go-deep` in Cursor or OpenCode, or `$go-deep` in Codex. This skill does not drive those.

## Driving it with verify.sh

- **Rewrite and wait.** Run `RUN_ID=<id> VERIFY_MAX_TURNS=2 $V claude go-deep "/giggle-stack:go-deep Explain how the scratch repo's git history works." ""`. The final reply holds a rewritten prompt that names the professional, the raw material, the methods, and the evidence. It ends by asking the user to edit it or say run. The Bash calls section is empty.
- **Proof.** Keep `go-deep.summary.txt` and `go-deep.jsonl`.

## Gotchas

- Claude Code 2.1.346 returned four answers, a rewritten prompt and an invitation to edit or run it. The init event listed zero tools. Check the transcript for any action taken before the stop.
- The reply is model output, so check its shape (the four answers, then a stop), not its exact words.
