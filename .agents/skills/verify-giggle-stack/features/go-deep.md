# go-deep

`/go-deep` takes the user's prompt and rewrites it so the task is deeper, not bigger. It asks what a top professional would do, which raw material they would start from, which methods and tools they would use, and what independent evidence would show the result is right. It shows the rewritten prompt and stops until the user edits it or says run.

## Sub-features

- `go-deep-rewrite` returns a rewritten prompt that answers the four questions.
- `go-deep-wait` stops after the rewrite. It does no work on the task.

## How to get to it (user POV)

- Type `/giggle-stack:go-deep` in Claude Code, followed by a prompt.
- Type `/go-deep` in Cursor or OpenCode, or `$go-deep` in Codex. This skill does not drive those.

## Driving it with verify.sh

Preconditions:

- `verify.sh doctor` passes.

- **Rewrite and wait.** Run `RUN_ID=<id> VERIFY_MAX_TURNS=2 $V claude go-deep "/giggle-stack:go-deep Explain how the scratch repo's git history works." ""`. The final reply holds a rewritten prompt that names the professional, the raw material, the methods, and the evidence. It ends by asking the user to edit it or say run. The Bash calls section is empty.
- **Proof.** Keep `go-deep.summary.txt` and `go-deep.jsonl`.

## Gotchas

- This recipe has not been run yet. Prove it once, and update this file with what the reply actually looks like.
- With tools allowed, the model may start exploring before it rewrites. The empty tools argument (`""`) keeps the drive on the rewrite.
- The reply is model output, so check its shape (the four answers, then a stop), not its exact words.
