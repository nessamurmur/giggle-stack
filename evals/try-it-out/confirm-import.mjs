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

async function create(name, biography, stress, hope, notes = "") {
  const input = character({ name });
  input.biography.background = biography;
  input.biography.notes = notes;
  Object.assign(input.resources, { stress, hope });
  const plan = await buildPlan(input, editableResolutions(input), runtime);
  plan.reviewed = true;
  for (const field of plan.comparisons) field.choice = "foundry";
  return (await executePlan(plan, runtime)).actor;
}

console.log("Stress, Hope, session note. Original / PDF / Stress only / all copied");
for (const [name, bio, note, pdfStress, pdfHope, stress, hope] of [
  ["Mira", "Ferry pilot.", "I owe Rook a favor.", 0, 2, 3, 1],
  ["Sol", "Archivist.", "I paid the toll.", 1, 3, 2, 4],
]) {
  const review = (s = pdfStress, h = pdfHope, n) => create(name, bio, s, h, n);
  const original = await review();
  original.system.biography.background += `<p>${note}</p>`;
  original.system.resources.stress.value = stress;
  original.system.resources.hope.value = hope;
  const actors = [original, await review(), await review(stress), await review(stress, hope, note)];
  assert.equal(new Set(actors.map(a => a.uuid)).size, 4);
  const readings = actors.map(({ system: { resources, biography } }) =>
    [resources.stress.value, resources.hope.value, biography.background.includes(note)]);
  assert.deepEqual(readings, [[stress, hope, true], [pdfStress, pdfHope, false], [stress, pdfHope, false], [stress, hope, true]]);
  console.log(name, JSON.stringify(readings));
}
