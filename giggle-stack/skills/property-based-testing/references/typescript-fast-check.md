# TypeScript and fast-check

The pinned seed is in [nessamurmur/daggerheart-demiplane-importer](https://github.com/nessamurmur/daggerheart-demiplane-importer), file `verify/check.ts`. The inner-layer case to refuse is in `verify/match.test.ts` in that same repository.

## Pinned seed

`verify/check.ts` fixes the seed and turns on `endOnFailure`. With `endOnFailure: true`, fast-check stops on the first failure and does not shrink. A failure still prints `seed` and `path`. The helper takes no path, so it cannot select one shrunk case. For a new law, run once with the seed and the run count, and leave `endOnFailure` unset, so the counterexample shrinks. Then replay the printed path with the `fc.assert` call below.

```ts
import fc from "fast-check";

export const VERIFY_SEED = 20261125;

export function check(property: Parameters<typeof fc.assert>[0], numRuns: number): Promise<void> | void {
  return fc.assert(property, { seed: VERIFY_SEED, numRuns, endOnFailure: true });
}
```

`verify/match.test.ts` calls `check` with `50` runs for the `candidatesFor` property and `40` runs for the `resolveEntries` property.

Replay one failed case with the path from the report:

```ts
fc.assert(property, { seed: 20261125, path: "<path from the report>", endOnFailure: true });
```

## Generator shape to copy

The match properties build a wanted name from a short list, a kind from the public item kinds, and candidate rows with `fc.record` and `fc.array`. Each row is a name, a type, and a pack the matcher can compare. The generator does not draw free text and then skip invalid rows.

Copy that shape for a boundary law. Prefer `fc.record` of the public fields. Keep the bounds tight enough that a shrunk value is still a value a caller can send.

## Inner layer to refuse

The test named `candidatesFor returns only exact name and kind matches, in pack then uuid order` calls `candidatesFor` directly. That function returns the match list. The caller-visible result in the next test is what `resolveEntries` selects: an id, an unresolved match, or an editable item.

Inside the property, the expected matches are computed again from the same rows:

- The normalized name equals the entry's normalized name.
- The type is the entry's kind, or a weapon, armor, loot, or consumable when the entry came from inventory text.
- When the entry names a domain, and one same-name candidate has that domain or no domain, every returned match does the same. When no same-name candidate has that domain, the list is every same-name candidate.
- The list is ordered by pack, then by uuid.

That filter is a second copy of the matcher. The test also names the private types `Entry`, `Candidate`, and `ItemKind`.

The copy fails `principle-test-behavior-not-implementation`. Share a bug between `candidatesFor` and the copied filter, and the test stays green while `resolveEntries` selects the wrong id.

The next test in that file states caller-visible results for `resolveEntries`. Those sentences are the law. It still routes the expected candidate list through a local `narrowed` helper that calls `candidatesFor` and filters again. Keep the assertions on `selected`. Delete the helper's second matcher when you next change that test.

State the law in caller words instead. One exact match is selected. Several exact matches stay unresolved. An unmatched class, subclass, ancestry, or community stays unresolved. Any other unmatched entry stays editable.
