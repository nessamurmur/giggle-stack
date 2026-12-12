---
name: walk-me-through
description: "Walks a teammate through a change, design decision, failure or architecture diagram. Use for /walk-me-through, code walkthroughs and requests to explain how or why a system works."
---

# Walk me through it

Apply [Leave your pair more capable](../principle-leave-your-pair-more-capable/SKILL.md). Start with the decision your teammate faces. Read the relevant code. Use the history for intent. If you only know what the code does, say what you infer.

Follow one concrete example. Change one fact that could reverse the advice. When cheap and safe, run both versions on the same input. Show the result, how to reproduce it and the limit of what you learned. Label a prediction as a prediction.

Choose the clearest way to share it.

- For a sequence, act it out as the participants or draw the events in order. For a choice, put the two outcomes side by side.
- For architecture, draw the smallest view that answers the question. Label arrows with actions. Check each against the source, compiler output or a trace. Distinguish a proposed connection. A dependency alone cannot establish runtime order. A proof covers only its stated assumptions.
- For a working interface, show the action and the visible result with [make-verification-video](../make-verification-video/SKILL.md). Narrate the consequence. Check the scene before recording.

Give your teammate the next useful move. Stop once they have it.
