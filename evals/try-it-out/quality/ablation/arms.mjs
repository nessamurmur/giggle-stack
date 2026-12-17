// Skill text for each ablation arm. Usage: node arms.mjs <outdir>  → <outdir>/<arm>/SKILL.md
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const here = new URL(".", import.meta.url).pathname;
const proposed = readFileSync(here + "proposed.md", "utf8");
const BLOCKS = ["J1", "J2", "J3", "J4", "J5", "N1", "N2", "N3", "N4"];

const tidy = s => s.replace(/\n{3,}/g, "\n\n").replace(/\n+$/, "\n");
const drop = (text, gone) => tidy(BLOCKS.reduce((t, b) =>
  t.replace(new RegExp(`\\[${b}\\]([\\s\\S]*?)\\[/${b}\\]`, "g"), gone.includes(b) ? "" : "$1"), text)).replace(/^(Build a working example that lets the reader find the rule\.)\n\n/m, "$1\n\n");

export function arms() {
  const current = readFileSync(here + "../../../../giggle-stack/skills/try-it-out/SKILL.md", "utf8");
  const out = { current, proposed: drop(proposed, []) };
  for (const b of BLOCKS) out["minus-" + b] = drop(proposed, [b]);
  const front = proposed.match(/^---[\s\S]*?---\n/)[0];
  out.minimal = front + "\n# Try it out\n\nBuild a working example the reader can use in the conversation.\n\n" +
    proposed.match(/^Render it inline[^\n]*\n/m)[0];
  return out;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  for (const [name, text] of Object.entries(arms())) {
    mkdirSync(`${process.argv[2]}/${name}`, { recursive: true });
    writeFileSync(`${process.argv[2]}/${name}/SKILL.md`, text);
    console.log(name.padEnd(10), text.split(/\s+/).length, "words", /\[\/?[JN]\d\]/.test(text) ? "MARKER LEFT" : "");
  }
}
