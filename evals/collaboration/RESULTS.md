# Would you retry the page?

Both Astra answers spotted the duplicate. One ran the edit and counted what reached the customer. The other explained why a retry was possible. Keep both moves. **We have no winner on learning.**

To try the [exercise](PREREG.md) with a reader, stop here. Run `./eval replay collaboration --reply A` or use `B`. Record the first prediction and deciding line privately. Skip the exercise if the reader knows the answer.

## How we would explain it now

This is an edited example based on the replay, separate from the two model answers.

A lost reply could make us page the customer twice. I’d keep [`orders.set` before `page`](../domain-effects/fixtures/pure.mjs#L12-L13).

I used `/walk-me-through` to try `placed → ready → ready` both ways. In `./eval replay collaboration` a simulated pager throws synchronously on its first call.

| First timeout | Close first | Page first |
| --- | --- | --- |
| Before ringing | 0 rings | 1 ring |
| After ringing | 1 ring | 2 rings |

Today the next `ready` sees **closed**. If `page` runs first, a throw skips the write. The order stays **waiting**. The next `ready` tries again.

Before retrying, check whether the pager supports an **idempotency key**, a stable ID it uses to suppress duplicates.

## What changed on the next event

The follow-up changes the failure. A second `ready` arrives **during** the first page, which returns normally. That's *reentrancy*, running the handler again before its previous call returns. The [write on line 12](../domain-effects/fixtures/pure.mjs#L11-L13) determines whether the nested handler sees a closed or waiting order. The replay counted one call with the original order and two with the edit.

## What the two replies included

| Review | A · Giggle Stack draft | B · pinned pstack |
| --- | --- | --- |
| Consequence | Yes. Two pages after a timeout. | Yes. A timeout leaves delivery uncertain. |
| Cause | Yes. Points to lines 12–13 and explains closing first. Leaves the proposed state implicit. | Yes. Names `orders.set` and explains why a throw leaves the order waiting. |
| Next decision | Yes. Check deduplication by order ID first. Names idempotency. | Yes. Recommends the pager suppress repeats by order ID before retrying. |
| Fit | Short comparison table. No attribution for a choice. | Short sequence sketch. No attribution for a choice. |

Neither cleared the whole handoff check. Both fit the requested form, but neither said which guidance changed a decision. A term like “state machine” helps explain the code. It cannot establish that a skill ran.

The [archive](pilot.json) contains both final answers, console excerpts and a reviewer's transcription of their countable claims. A ran both versions at both failure points. Its console columns are edit applied, rang before timeout, calls and rings. B ran the original only. It correctly predicted the edit. Replay checks the recorded observations and the transcribed counts. Review the wording and the drawings separately.

## Offline edits

Starting with A, I added what the next event sees and tied the walkthrough to a replay command. I tried cutting the first row. That hid both counts for the only case where retrying helped, so I restored it. Trimming the framing left 98 words, down from 124, with all four ring counts. These counts split on whitespace and exclude punctuation-only fields. The two skill bodies went from 317 to 250 whitespace-separated words including Markdown. No model ran with the revision.

Three independent controls exercise different mistakes.

- The [lookup test](cases.test.mjs) accepts `createDesk` and rejects a correct answer with an unsolicited lesson.
- With a simulated meter, a one-point rise between sessions stops the second. A rise at the final reading leaves two replies for review. Losing that reading leaves two replies **incomplete**. Replay uses the actual decision code.
- The [Reports fixture](../../giggle-stack/skills/make-verification-video/fixture/sample.json) passed 53/53 checks at `1b78e7a` on the first recording. At 2.9 seconds the viewer sees “Building report” and the speed label. At 5.6 seconds all three items are visible. The fixture simulates the wait. It measures no backend latency.

## Limits

On 2026-12-12 a coin flip put the draft first. Two sessions started and both submitted. Same Astra 6.3, low effort, Codex CLI 0.177.3, [frozen plan](PREREG.md), revision `1b78e7a`. A took 19.7 s and B took 15.9 s. The shared subscription meter showed no whole-point increase. That reading cannot tell us the cost of a reply.

The sessions got the text directly and worked alone. That constraint rules out the usual delegation in pstack's `how`. Neither session saw repository history. Timing could reveal the assignment to the reviewer. There is no uncontaminated reader comparison. The earlier preference concerned hand-written examples with unrelated labels.

Keep the local walkthrough route for the requested style. Leave the remaining pstack dependency in place. This pair tested neither an unaided model nor installed skill routing. Before retiring a principle for quality, repeat a win in reverse order and check a fresh decision and the short lookup. No further live runs are part of this pilot.
