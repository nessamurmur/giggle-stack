#!/usr/bin/env node

// Port of cursor/plugins scripts/check-pstack-docs.mjs. Checks what the README, CONTRIBUTING, the evals, and the
// skills say against the tree: slash commands, relative links and anchors, and counts of skills.

import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, posix, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const SKILLS = join(ROOT, "giggle-stack", "skills");
const UPSTREAM = resolve(ROOT, process.env.PSTACK_REPO ?? ".pstack");

// Commands that ship with Cursor, Claude Code, Codex, or JetBrains Junie, not in a plugin. Add a name only after a
// public doc shows it.
const EXTERNAL = new Set(["add-plugin", "demo", "hooks", "plugin"]);

const SMALL = "zero one two three four five six seven eight nine ten eleven twelve".split(" ");
const CLAIM = /\b(?:(all|has|of|ships|the|with) )?(\d+|[a-z]+) (skills|principles)\b/gi;
const SLASH = /(?<=^|[\s`(|"'>])(?:\/(?:giggle-stack:|pstack:)?|\$(?:giggle-stack:|pstack:))([a-z][a-z0-9-]*)(?![\w/<-]|:<|\.\w)/gm;
const LINK = /\]\(<?([^)\s>]+)>?(?:\s+"[^"]*")?\)/g;

function names(dir, keep) {
  return existsSync(dir) ? readdirSync(dir).filter((name) => keep(join(dir, name))).sort() : [];
}
function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (name === "node_modules" || name === "fixture") return [];
    return statSync(path).isDirectory() ? walk(path) : [path];
  });
}
const isSkill = (path) => existsSync(join(path, "SKILL.md"));

const skills = names(SKILLS, isSkill);
const { own } = JSON.parse(readFileSync(join(ROOT, "giggle-stack/pstack-commands.json"), "utf8"));
const principles = skills.filter((name) => name.startsWith("principle-"));
const commands = new Set(skills.filter(name => !principles.includes(name)));
const upstream = names(join(UPSTREAM, "pstack", "skills"), isSkill);
if (upstream.length === 0) {
  console.log(`FAIL no pstack skills under ${UPSTREAM}. Check out cursor/plugins there.`);
  process.exit(1);
}

const docs = [
  "README.md",
  "CONTRIBUTING.md",
  ...walk(SKILLS).filter((path) => path.endsWith(".md")).map((path) => relative(ROOT, path)),
  ...walk(join(ROOT, "evals")).filter((path) => path.endsWith(".md")).map((path) => relative(ROOT, path)),
];
const text = new Map(docs.map((doc) => [doc, readFileSync(join(ROOT, doc), "utf8")]));

const problems = [];
const lineOf = (doc, index) => text.get(doc).slice(0, index).split("\n").length;
const fail = (doc, index, message) => problems.push(`${doc}:${lineOf(doc, index)} ${message}`);

function anchors(path) {
  const seen = new Map();
  const found = new Set();
  let fenced = false;
  for (const line of readFileSync(join(ROOT, path), "utf8").split("\n")) {
    if (/^\s*(```|~~~)/.test(line)) fenced = !fenced;
    const heading = !fenced && line.match(/^#{1,6}\s+(.*?)\s*$/);
    if (!heading) continue;
    const plain = heading[1].replace(/\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/[`*]/g, "");
    const slug = plain.trim().toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, "").replace(/\s/g, "-");
    const repeat = seen.get(slug) ?? 0;
    seen.set(slug, repeat + 1);
    found.add(repeat ? `${slug}-${repeat}` : slug);
  }
  return found;
}

const expected = { skills: [skills.length, skills.length - principles.length], principles: [principles.length] };
let slashes = 0;
let links = 0;

for (const [doc, body] of text) {
  if (!doc.startsWith("evals/")) {
    for (const { 0: match, 1: whole, 2: word, 3: noun, index } of body.matchAll(CLAIM)) {
      const claimed = /^\d+$/.test(word) ? Number(word) : SMALL.indexOf(word.toLowerCase());
      if (whole && claimed >= 0 && !expected[noun.toLowerCase()].includes(claimed)) {
        fail(doc, index, `says "${match}", but the tree has ${expected[noun.toLowerCase()].join(" or ")}`);
      }
    }
    for (const { 0: command, 1: name, index } of body.matchAll(SLASH)) {
      slashes++;
      if (doc.startsWith("giggle-stack/skills/") && !EXTERNAL.has(name) &&
          (command.slice(1).startsWith("pstack:") || !commands.has(name))) {
        const local = own[name] ?? name;
        const fix = commands.has(local) ? `use /${local}` : "choose a command from poteto-help";
        fail(doc, index, `${command} is not a giggle-stack command, ${fix}`);
      } else if (!skills.includes(name) && !upstream.includes(name) && !EXTERNAL.has(name)) {
        fail(doc, index, `names /${name}, which no giggle-stack or pstack skill or listed built-in provides`);
      }
    }
  }
  for (const { 1: href, index } of body.matchAll(LINK)) {
    if (/^[a-z][a-z0-9+.-]*:/i.test(href)) continue;
    links++;
    const [target, anchor] = href.split("#");
    const path = target ? posix.normalize(posix.join(posix.dirname(doc), target)).replace(/\/$/, "") : doc;
    if (!existsSync(join(ROOT, path))) fail(doc, index, `links to ${href}, which does not exist`);
    else if (anchor && path.endsWith(".md") && !anchors(path).has(anchor)) {
      fail(doc, index, `links to ${href}, but ${path} has no heading with that anchor`);
    }
  }
}

console.log(`tree: ${skills.length} skills (${principles.length} principles), ${upstream.length} upstream skills`);
console.log(`docs: ${docs.length} files, ${slashes} command mentions, ${links} relative links`);
for (const problem of problems) console.log(`FAIL ${problem}`);
console.log(`${problems.length} problems`);
if (problems.length > 0) process.exit(1);
