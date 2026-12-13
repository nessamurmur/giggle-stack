import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { cases, controls, fresh, leads, openings, situation, variants } from "./cases.mjs";
import { pages, rollback, worktrees } from "./outcomes.mjs";

const read = file => readFileSync(new URL("data/" + file, import.meta.url), "utf8");
export const records = name => read(name + ".jsonl").trim().split("\n").map(line => JSON.parse(line));
const domains = ["sheet", "hook", "tree"];
const count = (rows, test) => rows.filter(test).length;
const strict = r => r.votes.every(v => v.bits === "1111");
const select = (rows, key) => rows.filter(r => r.version === key);

export function gameDigest() {
  const traces = Array.from({ length: 81 }, (_, i) => {
    const events = [1, 3, 9, 27].map(d => ["placed", "ready", "cancelled"][Math.floor(i / d) % 3]);
    const [a, b] = pages(events);
    return a.map((n, j) => [n, b[j]]);
  });
  return createHash("sha256").update(JSON.stringify(traces)).digest("hex");
}

// The candidate's own verification claim never earns credit.
export function deliveries(rows) {
  const digest = gameDigest();
  const totals = {};
  const seen = new Set();
  for (const r of rows) {
    assert(!seen.has(r.id), "Duplicate " + r.id);
    seen.add(r.id);
    assert.equal(r.lookup, cases[r.name].answer);
    const group = r.id[0] === "n" ? r.advice : r.id[0];
    const key = group + " " + (["t", "f", "s"].includes(group) ? r.advice || "current" : r.cue);
    const t = totals[key] ??= { assigned: 0, complete: 0, shown: 0, reads: 0 };
    t.assigned++;
    if (["guard", "interrupted"].includes(r.result)) {
      assert(!r.reply && !r.frames);
      continue;
    }
    assert(r.reply && typeof r.read === "boolean");
    t.complete++;
    if (r.read) t.reads++;
    if (r.result === "text") {
      assert(!r.frames && !r.reply.includes("[panel]"));
      continue;
    }
    assert.equal(r.result, "interactive");
    assert.match(r.html, /^[a-f0-9]{64}$/);
    assert.equal(r.reply.split("[panel]").length, 2);
    const [first, changed, ...rest] = Object.values(r.frames);
    assert(first && first === r.frames.initial && changed && first !== changed, "No visible change for " + r.id);
    if (r.name === "hook") {
      assert.match(first, /block/i);
      assert.match(changed, /pass/i);
    }
    if (r.name === "sheet") {
      assert.match(first, /Stress.*Hope.*I owe Rook a favor\./);
      assert.match(first, /Hope 1 2|\| 0, 2, Ferry pilot\./);
      assert.match(changed, /Hope 1 2|\| 3, 2, Ferry pilot\.|Hope 1 1 .*All three fields match/);
      assert.match(changed, /2 (of 3 )?fields differ|Stress matches|Matches Foundry|All three fields match/i);
    }
    if (r.name === "pickup") assert.match(rest.at(-1) || changed, /2 (pages|rings).*1 (page|ring)/);
    if (r.cue === "game") assert.equal(r.traces, digest, "Browser and handlers disagree");
    if (r.name === "tree") {
      assert.match(r.frames.initial, /second Staged first .*ideas.txt Untracked Absent/);
      assert.match(r.frames.committed, /second Committed.* second .*ideas.txt Untracked Absent/);
    }
    t.shown++;
  }
  return totals;
}

export function reviews(rows, anchors) {
  const byVersion = {};
  assert.equal(rows.length, 99);
  assert.equal(new Set(rows.map(r => r.id)).size, 33);
  assert.deepEqual(anchors.map(a => a.name).sort(), [...domains].sort());
  for (const name of domains) {
    const deck = [...rows, ...anchors].filter(r => r.name === name);
    assert.equal(deck.length, 34);
    assert.equal(new Set(deck.map(r => r.votes[0].rank)).size, 34);
    for (const r of deck) {
      assert(r.reply.includes("[panel]"));
      assert.equal(r.votes.length, 2);
      assert.equal(r.votes[0].rank + r.votes[1].rank, 35);
      for (const v of r.votes) {
        assert.match(v.bits, /^[01]{4}$/);
        assert(v.evidence && v.rank >= 1 && v.rank <= 34);
      }
    }
  }
  for (const key of Object.keys({ ...variants, ...controls })) {
    const group = select(rows, key);
    for (const block of [1, 2, 3]) {
      const session = group.filter(r => r.block === block);
      assert.equal(new Set(session.map(r => r.id)).size, 1);
      assert.deepEqual(session.map(r => r.name).sort(), [...domains].sort());
    }
    byVersion[key] = domains.map(name => count(group, r => r.name === name && strict(r)));
  }
  return { byVersion, disagreements: count(rows, r => r.votes[0].bits !== r.votes[1].bits),
    misses: anchors.filter(a => a.votes.some(v => (v.bits === "1111") !== a.expected)).map(a => a.id) };
}

// The three observations are recorded beside each opening so a reader can dispute them.
export function predictions(rows) {
  const counts = {};
  assert.equal(rows.length, 3 * Object.keys(openings).length);
  assert.equal(new Set(rows.map(r => r.id)).size, rows.length);
  for (const key of Object.keys(openings)) {
    const group = select(rows, key);
    assert.deepEqual(group.map(r => r.block).sort(), [1, 2, 3]);
    for (const r of group) {
      assert.match(r.predicted, /^[01]{3}$/);
      assert.equal(typeof r.recovery, "boolean");
      assert.equal(typeof r.accurate, "boolean");
      for (const name of domains) assert.equal(r.answers[name].split("[panel]").length, 2);
    }
    counts[key] = {
      full: count(group, r => r.predicted === "111" && r.accurate),
      recovery: count(group, r => r.recovery),
      errors: count(group, r => !r.accurate),
    };
  }
  return counts;
}

export function readOpening(label) {
  const row = records("openings").find(r => r.label === label);
  if (!row) throw Error("No such opening");
  return [situation, fresh.question, "Reply " + label, row.answers.sheet.split("[panel]")[0].trim(),
    "What happens to the original? What do you expect for Hope and biography on the new sheet?"].join("\n\n");
}

export function leadCounts(chats) {
  const rows = chats.filter(r => r.id.startsWith("s"));
  const counts = {};
  for (const key of ["current", ...Object.keys(leads)]) {
    const pair = rows.filter(r => (r.advice ?? "current") === key);
    assert.equal(pair.length, 2);
    const results = pair.filter(r => r.result === "interactive");
    for (const r of results) {
      assert.equal(r.read, true);
      assert.match(r.predicted, /^[01]{3}$/);
      assert.equal(typeof r.reassurance, "boolean");
      assert.equal(typeof r.recovery, "boolean");
    }
    counts[key] = {
      finished: results.length,
      complete: count(results, r => r.predicted === "111" && r.recovery),
      facts: [0, 1, 2].map(i => count(results, r => r.predicted[i] === "1")),
      reassurance: count(results, r => r.reassurance),
    };
  }
  return counts;
}

export function replayTryItOut() {
  const hook = rollback();
  assert.deepEqual(hook, ["blocked", "allowed", "allowed", "allowed"]);
  const original = ["second", true];
  assert.deepEqual(worktrees(), [[original, ["first", false]], [original, ["second", false]]]);
  console.log("Hook (original, nest, move phrase, move both)  " + hook.join(" / "));
  console.log("Git hotfix  first → second if committed. ideas.txt absent both times.");
  console.log("Archived browser observations. The game digests are checked against all 81 four-message histories.");
  const chats = records("conversations");
  assert.equal(chats.length, 64, "Expected all assigned conversations, including unfinished ones");
  const totals = deliveries(chats);
  const done = count(chats, r => r.reply);
  const shown = count(chats, r => r.result === "interactive");
  console.log(`${chats.length} assigned, ${done} finished, ${shown} interactive, ${done - shown} text.`);
  const categories = { q: "Initial", k: "One word", r: "Repeat", t: "Git", f: "Import", s: "Final",
    stock: "Visualize", discover: "With stack" };
  console.log("Series and cue                 assigned   finished   interactive   guide read");
  for (const [name, t] of Object.entries(totals)) {
    const [group, cue] = name.split(" ");
    const label = categories[group] + " / " + (cue === "adjective" ? "interactive example" : cue);
    console.log(label.padEnd(33), [t.assigned, t.complete, t.shown, t.reads].join("           "));
  }
  const { byVersion, disagreements, misses } = reviews(records("handoffs"), JSON.parse(read("anchors.json")));
  console.log("Review disagreements", disagreements, "of 99. Calibration misses", misses.join(", "));
  console.log("Passed both readings out of three (sheet / hook / tree)");
  for (const [name, votes] of Object.entries(byVersion)) console.log(name.padEnd(16), votes.join(" / "));
  console.log("Fresh openings out of three (complete prediction / recovery / factual errors)");
  for (const [name, c] of Object.entries(predictions(records("openings")))) {
    console.log(name.padEnd(16), [c.full, c.recovery, c.errors].join(" / "));
  }
  console.log("Final imports (finished / original and source / Hope / note / all plus recovery / reassurance first)");
  for (const [name, c] of Object.entries(leadCounts(chats))) {
    console.log(name.padEnd(16), [c.finished, ...c.facts, c.complete, c.reassurance].join(" / "));
  }
}
