---
name: principle-properties-at-the-boundary
description: "Apply after architect fixes a pure module's signature, when you verify a core boundary, when a bug class escapes example tests twice, or in review of a change to that boundary."
disable-model-invocation: true
---

# Properties at the boundary

State each property at a pure core's public boundary. Use the module's own domain words. Do not name a private type.

A property is one of these kinds:

- Round-trip. Parsing rendered text returns the starting value.
- Idempotence. Applying the function twice equals applying it once.
- Invariant. One fact stays true for every accepted value.
- Model or oracle. A slow checker that is correct by inspection agrees with the boundary.
- Metamorphic. A known input change produces a known output change.

State the laws after `architect` fixes a pure module's signature. Use them for a parser, a serializer, a planner, or a state machine. Add one when a bug class escapes example tests a second time. Ask for the law when a pull request changes a core boundary.

Skip UI, glue, config, prototypes, and private helpers.

An inner-layer property needs a trivially correct slow oracle, an inverse pair, or an algebraic law. Never re-derive the implementation as the oracle. `principle-test-behavior-not-implementation` rejects that copy.

The steps are in [property-based-testing](../property-based-testing/SKILL.md).
