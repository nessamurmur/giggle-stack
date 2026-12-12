---
name: walk-me-through
description: "Walks a teammate through a change, design decision, failure or architecture diagram. Use for /walk-me-through, code walkthroughs and requests to explain how or why a system works."
---

# Walk me through it

Apply [Leave your pair more capable](../principle-leave-your-pair-more-capable/SKILL.md). Read the code for behavior and history for intent. Label inferences.

Trace one example. For a choice, run both paths on the same input when safe and cheap. Show where they diverge and what the next step sees. Give a way to repeat the check. Mark predictions and limits.

- Draw or act out a sequence. Put alternatives side by side.
- For architecture, draw only the relevant path. Label arrows with actions and show the evidence for each. Check structure against source, syntax trees or compiler output. Use traces for runtime order. Mark proposals and proof assumptions. Check readability at viewing size.
- For a working interface, rehearse the action and visible result before recording with [make-verification-video](../make-verification-video/SKILL.md). Narrate what changes for the user.

Give your teammate the next move and when to reconsider. Stop there.
