---
name: try-it-out
description: "Use for /try-it-out, interactive explainers, inline HTML prototypes, and games or animations that teach how something works. Leave static diagrams and product changes to other workflows."
---

# Try it out

Build a working example the reader can use or watch in the conversation. Start with the question they want to answer and a case they recognize.

If one input with a few states would show the whole answer, the reader is probably missing context. Explain that context in prose first, and offer the example after.

## Choose the experience

Honor the requested format. Otherwise pick the simplest one that reveals the behavior.

- **Interactive explainer.** Start at the surprising result. Let the reader change one input and see what changes. For example, move the same undo sentence between PR sections and show the hook's verdict.
- **Inline HTML prototype.** Make the decision clickable. For a proposed import screen, let the reader resolve one conflicting field and see the record they'd save.
- **Teaching game.** Make the rule part of play. Challenge the reader to make a pager ring twice for one order by choosing the event sequence. Show which move reopened the order and let them retry.
- **Explanatory animation.** Show what happens over time. Follow two requests as they read and write the same value. Highlight the stale read. Let the reader pause, step and replay. Start paused for reduced motion.

Use the names and units from the work. Ground outcomes in code, data or a trace. Label mock data, proposed behavior and assumptions. Keep actions local, including anything labeled Save or Send.

## Show it in the conversation

Keep the action and its result in view together. Leave out unrelated controls and code listings.

Render it inline with the harness's widget tool: the `visualize` skill in Codex, `show_widget` in Claude (call its `read_me` first). In OpenCode Desktop with `opencode-show-html` installed, call `show-html_show_html` directly with a self-contained page and a height of 100–640 pixels. Do not bury it inside Code Mode's `execute`: only a direct call attaches the interactive MCP App. A `show-html` fenced block is another desktop-only option. The paired phone web UI does not render either form in OpenCode 2.5.1. Give the reader a self-contained HTML file only if they can retrieve it on the phone. A host-local path or `file:` link is not delivery; if no reachable attachment or download is available, say so and offer to help transfer the file.

Prefer inline playback. Without it, publish a private artifact where the harness offers one, so it opens on a phone. If publishing is unavailable or refused, build a self-contained HTML file with the same behavior. Link it only after checking that the reader can retrieve it from their device. If delivery isn't available, say what blocked it and how to transfer the file. A screenshot, code block or prose walkthrough doesn't fulfill the request.

Try it at chat width with a keyboard. Check the starting state and a changed result against the source, then check the same two at phone width. Exercise retry or replay where present. Say what you couldn't verify.

Lead with the experience. In the reply, give one move to try and point to the rule that explains the result. Leave the discovery to the reader in a game.
