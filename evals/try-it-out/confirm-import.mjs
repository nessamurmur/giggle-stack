// Optional source check against a local copy of the importer. Runs its example runtime, never a world.
import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.argv[2];
if (!root) throw Error("Pass the path to a trusted Daggerheart importer checkout");
const load = path => import(pathToFileURL(resolve(root, path)));
const { buildPlan, executePlan } = await load("src/importer.ts");
const { character, editableResolutions, mockRuntime } = await load("tests/helpers.ts");
const { runtime } = mockRuntime();
const note = "I owe Rook a favor.";

async function create(stress = 0, hope = 2, notes = "") {
  const input = character({ name: "Mira" });
  input.biography.background = "Ferry pilot.";
  input.biography.notes = notes;
  Object.assign(input.resources, { stress, hope });
  const plan = await buildPlan(input, editableResolutions(input), runtime);
  plan.reviewed = true;
  for (const field of plan.comparisons) field.choice = "foundry";
  return (await executePlan(plan, runtime)).actor;
}

const original = await create();
original.system.biography.background += `<p>${note}</p>`;
original.system.resources.stress.value = 3;
original.system.resources.hope.value = 1;

const actors = [original, await create(), await create(3), await create(3, 1, note)];
assert.equal(new Set(actors.map(a => a.uuid)).size, 4);
const readings = actors.map(({ system: { resources, biography } }) =>
  [resources.stress.value, resources.hope.value, biography.background.includes(note)]);
assert.deepEqual(readings, [[3, 1, true], [0, 2, false], [3, 2, false], [3, 1, true]]);
console.log("Stress, Hope, session note. Original / PDF / Stress only / all copied");
console.log(JSON.stringify(readings));
