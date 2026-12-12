---
name: principle-usefulness
description: "Apply when planning a product, feature, or repo, or when slicing tickets or PRs. Fire a tracer bullet: prod is the bar, slice by what a user does, and grow from real use."
disable-model-invocation: true
---

# Usefulness

Fire a tracer bullet: one thin thread through every part of the system, kept and grown into the product. Unlike a prototype, it is not thrown away.

- **Prod is the bar.** A thread counts when a user can run it end to end on prod: the real entry point, the real storage, the real deploy. Any part can be thin or hardcoded. No part can be missing. Working locally or in a demo does not count.
- **Slice by what a user does.** Name each ticket, PR, or stack as an outcome a user gets, not as a layer or a component. After the first thread, add one outcome at a time.
- **Grow from real use.** What users do on prod aims the next change. Thicken what people touch, and cut what they never reach.

A chat app's first tracer is one hardcoded room with no auth, where a message one user posts on prod shows up for another.

Red flags:

- No user can do anything until the last step of the plan
- A ticket or PR named after a layer
- Features nobody can reach
