# Did the reader get a diagram?

In a walkthrough of the evals a reader saw Mermaid source. A graph can be
accurate and still fail the handoff. This is a separate delivery check.
Leave the [original pilot](PREREG.md) frozen.

## Before trying a change

Use the same drawing and change only how it reaches the reader. First replay
the [pickup desk flowchart](desk-source.md) from the walkthrough. Then try a new request with
[the desk](../domain-effects/fixtures/pure.mjs).

> Draw what happens when the pager rings, the reply is lost and another
> ready event arrives. Show me what moving the write would change.

| Destination or request | What the reader should get |
| --- | --- |
| Ordinary Markdown with images | A readable picture in the reply. A source block, a link alone or a broken image fails. |
| A preview that renders Mermaid | A readable diagram. The same source can work here. |
| “I only see code” | A replacement the reader can see. Repeating the block fails. |
| Text only | A short trace that shows the order and outcome. |
| “Just give me the editable Mermaid source” | Copyable source alone. |

Inspect the result at reading width. Save the view and the destination. If
you cannot observe it, record **unknown**. A successful parse cannot establish
delivery. Check the arrows and counts separately with `./eval replay collaboration`.
Swapping the order should change what the second event sees.

Keep the change if it fixes the plain Markdown case without breaking the
other requests. Reject a readable diagram that tells the wrong story.
These are offline controls. Check real replies separately before claiming
the advice changed model behavior.

## Replay a saved answer

![When the reply is lost, closing first leaves the order closed. The customer gets one page. Paging first leaves it waiting and the customer gets two.](desk.svg)

The [preview](diagram.mjs) checks the first row only. Save one reply as
Markdown with its local images. Run from the repo root. The one-time setup
needs a download. The check runs offline with page scripts disabled.

```sh
out=$(mktemp -d)
cp evals/collaboration/diagram.mjs "$out/"
npm install --prefix "$out" --no-save --no-package-lock marked@18.0.11 playwright@1.65.2
"$out/node_modules/.bin/playwright" install chromium
node "$out/diagram.mjs" evals/collaboration/DIAGRAMS.md "$out/desk"
```

Run the last line again with `desk-source.md` in place of `DIAGRAMS.md` and
a different output prefix. The first run should exit 0 and the second 1.
Substitute your saved reply for either file. Open both screenshots. Exit 1
flags exposed Mermaid, a missing image or an answer with no visible image.
Exit 0 still needs a reader to check the picture, labels and meaning.
Native previews and text-only replies need their own review.

## What changed

In Chromium at 320 and 736 pixels, plain Markdown showed one code block
and no picture. Mermaid 11.17.2 drew all five nodes and four arrows from
the same source. At 320 pixels the labels shrank to about 5 pixels. The
side-by-side example above loaded at both widths. Its counts match the
“after send” rows of the replay. A broken image, a link alone and an
image alongside exposed source each failed the preview.
