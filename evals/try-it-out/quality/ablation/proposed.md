---
name: try-it-out
description: "Use for /try-it-out, interactive explainers, inline HTML prototypes, and games or animations that teach how something works. Leave static diagrams and product changes to other workflows."
---

# Try it out

Build a working example that lets the reader find the rule.
[J1]Start with the question they want to answer and a case they recognize.[/J1]

Before building, check that the request rewards exploring. If one input with a few states would show the whole answer, the reader is probably missing context. Explain that context in prose first, and offer the example after.

[N4]Before building, write two to four criteria this example must meet for this request. Judge your draft against them and revise once.[/N4]

## Choose the experience

[J2]Honor the requested format. Otherwise pick the simplest one that reveals the behavior.

- **Interactive explainer.** Let the reader change an input and see what the code does with it.
- **Inline HTML prototype.** Make the decision clickable. For a proposed import screen, let the reader resolve one conflicting field and see the record they'd save.
- **Teaching game.** Make the rule part of play. Show which move broke it and let the reader retry.
- **Explanatory animation.** Show what happens over time. Let the reader pause, step and replay.[/J2]

[N1]Hide each outcome until the reader commits a guess. Then show the guess beside the result and the line of code that decided it.[/N1]

[N3]Pick cases at the rule's edges, where a reasonable guess is wrong.[/N3]

[N2]After two or three guided cases, let the reader try their own input against the same rule.[/N2]

[J3]Use the names and units from the work. Ground outcomes in code, data or a trace, and run the real code where you can. Label mock data, proposed behavior and assumptions.[/J3]

## Show it in the conversation

[J4]Leave out unrelated controls and code listings. Don't restate in text what the widget shows.[/J4]

Render it inline with the harness's widget tool: the `visualize` skill in Codex, `show_widget` in Claude (call its `read_me` first). Without one, publish it as a private artifact so it opens on a phone. If publishing is unavailable or refused, build a self-contained HTML file with the same behavior and send it to the reader. If no form is possible, say what blocked it. A screenshot, code block or prose walkthrough doesn't fulfill the request.

Check the starting state and a changed result against the source. Say what you couldn't verify.

[J5]Lead with the experience. In the reply, give one move to try and point to the rule that explains the result. Leave the discovery to the reader in a game.[/J5]
