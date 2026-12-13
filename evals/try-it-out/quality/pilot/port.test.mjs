// Property test: the good widget's JavaScript port gives the real hook's verdict.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import assert from "node:assert/strict";

const here = new URL(".", import.meta.url).pathname;
const src = readFileSync(here + "good.html", "utf8").match(/<script>([\s\S]*?)const H=/)[1];
const verdict = new Function(src + "return verdict;")();

let seed = 7;
const rnd = n => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t ^= t + Math.imul(t ^ (t >>> 7), 61 | t); return ((t ^ (t >>> 14)) >>> 0) % n; };
const pick = a => a[rnd(a.length)];
const parts = [
  () => pick(["", " ", "   "]) + "#".repeat(1 + rnd(4)) + pick([" ", "\t"]) + pick(["Why", "Summary", "Evidence", "Risk", "risk", "RISK", "Notes", "Risk ##"]),
  () => pick(["```", "~~~", "````", "``", "  ```"]) + pick(["", "js", " "]),
  () => pick(["Easy to undo.", "easy  to\nundo", "Hard to undo", "Can't undo", "Can’t undo", "not easy to undo", "undo", "Can be undone"]),
  () => pick(["<!--", "-->", "<!-- Easy to undo -->", "Text.", "", "- item"]),
];
const base = "## Why\n\n## Summary\n\n## Evidence\n\n## Risk\n";
const bodies = Array.from({ length: 3000 }, () => (rnd(10) < 7 ? base : "") + Array.from({ length: 2 + rnd(14) }, () => pick(parts)()).join("\n"));

test("port agrees with check-pr-body.py on 3000 generated bodies", () => {
  const py = `import importlib.util,json,sys
s=importlib.util.spec_from_file_location("h",sys.argv[1]);h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
print(json.dumps([not h.missing_headings(b) and h.risk_answers_undo(b) for b in json.load(sys.stdin)]))`;
  const want = JSON.parse(execFileSync("python3", ["-I", "-c", py, here + "../../../../giggle-stack/hooks/check-pr-body.py"], { input: JSON.stringify(bodies) }));
  const diff = bodies.map((b, i) => [b, want[i], verdict(b).pass]).filter(x => x[1] !== x[2]);
  assert.equal(diff.length, 0, JSON.stringify(diff.slice(0, 3)));
  const passing = want.filter(Boolean).length;
  console.log(`agree on ${bodies.length} bodies, ${passing} pass`);
  assert.ok(passing > 300 && passing < 2700, `unbalanced sample: ${passing} pass`);
});
