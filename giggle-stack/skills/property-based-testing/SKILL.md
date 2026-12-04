---
name: property-based-testing
description: "Use for /property-based-testing. Name a few laws at a pure core's public boundary, generate valid inputs, pin the seed, and show a shrunk counterexample from a deliberate bug."
---

# Property-based testing

Use this after you have read `principle-properties-at-the-boundary`. The pure module's public signature is already fixed. You are writing the check for that boundary.

A law that passes on the broken code proves nothing.

TypeScript uses fast-check. Gleam uses qcheck. This skill covers those two languages only.

## 1. Name two to four laws

Write each law as one sentence a caller would say. Use the module's domain words. Do not name a private type.

Pick from the kinds in `principle-properties-at-the-boundary`. Two laws are enough. Stop at four.

Write the laws before you open the function body. If you need the body to decide the expected value, you are about to copy the implementation. Stop and rewrite the law as something a caller can observe.

`principle-test-behavior-not-implementation` is the check on the law. A wrong caller-visible result makes it fail. A private rewrite that keeps those results does not.

An inner helper gets a law only in three cases. The checker is a slow oracle that is obviously correct. The helper and another function are an inverse pair. The law is an algebraic identity, such as idempotence. Any other inner law is the `candidatesFor` mistake in the TypeScript reference.

## 2. Build valid inputs

Write a generator that returns a value the public function accepts. Build it from parts you already know are valid. Do not draw an arbitrary string and discard the draws that fail to parse.

Bound each part to a range a real caller can produce. A quantity generator picks a count and a unit, then returns the public record. A readings generator always includes one known column, so "no known column" is a separate law.

Build one generator. Run one property on it. Do not nest `fc.assert` calls, and do not nest `qcheck.given` or `qcheck.run`. Nested runs multiply the case count.

fast-check builds records with `fc.record`, `fc.integer`, and `fc.constantFrom`. qcheck builds them with `tuple2` through `tuple6`, `bounded_int`, `option_from`, and `then`. Copy the shape from the reference for the language you are in. Do not invent a third language's API here.

## 3. Pin the seed and the run count

Pass a fixed seed and a fixed run count on every run. Print both when the property fails. Print the command that replays that one case.

In fast-check, pass `seed` and `numRuns` to `fc.assert`. Leave `endOnFailure` unset on this run so the failure can shrink. The report prints `seed`, `path`, and the counterexample. Replay with the printed `seed` and `path`, and set `endOnFailure: true` on that replay.

```ts
fc.assert(property, { seed: VERIFY_SEED, numRuns });
```

`verify/check.ts` in [nessamurmur/daggerheart-demiplane-importer](https://github.com/nessamurmur/daggerheart-demiplane-importer) always sets `endOnFailure: true`. That stops on the first failure and does not shrink. The helper takes no path. Replay with the `fc.assert` call above. The seed there is `20261125`.

In qcheck, `qcheck.given` uses the default config. That config does not pin a seed. Call `qcheck.run` instead.

```gleam
let config =
  qcheck.default_config()
  |> qcheck.with_seed(qcheck.seed(20261125))
  |> qcheck.with_test_count(100)
use value <- qcheck.run(config, generator)
```

qcheck panics on failure. It does not print a replay line. Put the seed and the test count in the panic message. The replay command is that same `qcheck.run` call.

Choose a count you can wait for. Match properties in that repository use 40 and 50. Use 100 runs for a parser round-trip. Record the count you ran.

## 4. Inject one bug

Copy the function, or flip one branch, so that one law is false. Leave the generator and the law untouched.

Run the property on the broken function. It fails. The runner shrinks the input. Save the shrunk value, the seed, the run count, and the replay command.

If the property still passes, the law cannot see the bug. Tighten the law, or generate the case the bug needs. A property that passes on the correct code and on the broken code proves nothing.

Restore the function. Run the same seed and the same count. The property passes.

Do this once for each new law. A law you have not seen fail is not evidence yet.

## 5. Record it on the pull request

Put these items in the Evidence section:

- The law, in the words from step 1.
- The generator, named by file and function.
- The run count and the seed.
- The replay command.
- The shrunk counterexample from the broken function.
- The command and the pass line from the restored function.

Paste the counterexample and the two commands. Link a long log instead of pasting it.

## Examples

- TypeScript, the pinned seed, and the inner-layer case to refuse: [typescript-fast-check.md](references/typescript-fast-check.md)
- Gleam, the parse and render round-trip: [gleam-qcheck.md](references/gleam-qcheck.md)

For any other language, stop. Say that this skill covers TypeScript and Gleam only.
