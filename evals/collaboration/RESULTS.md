# Would you retry the page?

Both Astra answers spotted the duplicate. One ran the edit and counted what reached the customer. The other explained why a retry was possible. Keep both moves. **We have no winner on learning.**

To try the [exercise](PREREG.md) with a reader, stop here. Run `./eval replay collaboration --reply A` or use `B`. Record the first prediction and deciding line privately. Skip the exercise if the reader knows the answer.

## What the code did

Run `./eval replay collaboration`. Both versions receive one `placed` and two `ready` events for the same order. The simulated pager throws synchronously on the first call. A second call succeeds.

| First call times out | Close first, as written | Page first, proposed |
| --- | --- | --- |
| Before ringing | 1 call, 0 rings | 2 calls, 1 ring |
| After ringing | 1 call, 1 ring | 2 calls, 2 rings |

The follow-up changes the failure. A second `ready` arrives **during** the first page, which returns normally. That's *reentrancy*, running the handler again before its previous call returns. The [write on line 12](../domain-effects/fixtures/pure.mjs#L11-L13) determines whether the nested handler sees a closed or waiting order. The replay counted one call with the original order and two with the edit.

## What the two replies taught

| Review | A · Giggle Stack draft | B · pinned pstack |
| --- | --- | --- |
| Consequence | Yes. Two pages after a timeout. | Yes. A timeout leaves delivery uncertain. |
| Cause | Yes. Points to lines 12–13 and explains closing first. Leaves the proposed state implicit. | Yes. Names `orders.set` and explains why a throw leaves the order waiting. |
| Next decision | Yes. Check deduplication by order ID first. Names idempotency. | Yes. Recommends the pager suppress repeats by order ID before retrying. |
| Fit | Short comparison table. No attribution for a choice. | Short sequence sketch. No attribution for a choice. |

Neither cleared the whole handoff check. Both fit the requested form, but neither said which guidance changed a decision. A term like “state machine” helps explain the code. It cannot establish that a skill ran.

The [archive](pilot.json) contains both final answers, console excerpts and a reviewer's transcription of their countable claims. A ran both versions at both failure points. Its console columns are edit applied, rang before timeout, calls and rings. B ran the original only. It correctly predicted the edit. Replay checks the recorded observations and the transcribed counts. Review the wording and the drawings separately.

## Limits

On 2026-12-12 a coin flip put the draft first. Two sessions started and both submitted. Same Astra 6.3, low effort, Codex CLI 0.177.3, [frozen plan](PREREG.md), revision `1b78e7a`. A took 19.7 s and B took 15.9 s. The shared subscription meter showed no whole-point increase. That reading cannot tell us the cost of a reply.

The sessions got the text directly and worked alone. That constraint rules out the usual delegation in pstack's `how`. Neither session saw repository history. Timing could reveal the assignment to the reviewer. There is no uncontaminated reader comparison. The earlier preference concerned hand-written examples with unrelated labels.

Keep the local walkthrough route for the requested style. Leave the remaining pstack dependency in place. This pair tested neither an unaided model nor installed skill routing. Before retiring a principle for quality, repeat a win in reverse order and check a fresh decision and the short lookup. No further live runs are part of this pilot.
