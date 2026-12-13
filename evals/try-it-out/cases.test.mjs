import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { toList } from "../runner/build/dev/javascript/prelude.mjs";
import * as cli from "../runner/build/dev/javascript/giggle_eval/giggle_eval.mjs";
import { cases, conversation, leads, openings, variants } from "./cases.mjs";
import { packet } from "./drive.mjs";
import { splitPanels } from "./review.mjs";
import { deliveries, leadCounts, predictions, readOpening, records, reviews } from "./replay.mjs";
import { rollback, worktrees } from "./outcomes.mjs";

test("only offline replay and the two blind labels are accepted", () => {
  const parse = (...tail) => cli.parse(toList(["replay", "try-it-out", ...tail]));
  assert(parse() instanceof cli.ReplayTryItOut);
  assert(parse("--reply", "A") instanceof cli.ReadOpening);
  assert(parse("--reply", "current") instanceof cli.Invalid);
  assert(parse("--run") instanceof cli.Invalid);
});

test("removing one adjective preserves the context and every other word", () => {
  for (const name of ["sheet", "hook"]) {
    const [first, second] = conversation(name, "adjective");
    assert.deepEqual([first, second.replace("interactive ", "")], conversation(name, "example"));
    const stock = packet([name, "adjective", "stock"]);
    const extra = packet([name, "adjective", "discover"]);
    assert.deepEqual(stock.prompts, extra.prompts);
    assert.equal(extra.guide, stock.guide);
    assert.doesNotMatch(extra.guide, /skill|walk-me-through/);
    assert.equal(stock.advice, undefined);
    assert.match(extra.advice, /name: try-it-out/);
    assert.equal(conversation(name, "plain")[1], cases[name].question);
  }
});

test("changing the guide changes no panel or task within a block", () => {
  for (const [name, choices] of [["panel", variants], ["opening", openings]]) {
    for (const block of ["1", "2", "3"]) {
      const base = packet([name, block, "current"]);
      for (const [version, advice] of Object.entries(choices)) {
        const other = packet([name, block, version]);
        assert.deepEqual(other.prompts, base.prompts);
        assert.equal(other.guide.trim(), [base.guide.trim(), advice].filter(Boolean).join("\n\n"));
      }
    }
  }
  assert.equal(openings.first.replace(/^First e/, "E"), openings.explain);
  assert.equal(openings.before.replace("each", "the"), openings.the);
  assert.equal(openings.before.replace("each ", "each visible "), openings.noScope);
  assert.doesNotMatch(packet(["panel", "1", "bare"]).guide, /Try it out/);
  assert.throws(() => packet(["sheet", "action", "bare"]));
  assert.throws(() => packet(["hook", "game"]));
  assert.throws(() => packet(["panel", "1", "stock"]));
});

test("both substitutions change just one word, even with the real skill and conversation", () => {
  for (const [name, turn] of Object.entries(leads)) {
    const input = packet(["sheet", "action", name]);
    assert.deepEqual(input.prompts, conversation("sheet", "action"));
    assert(input.advice.endsWith(turn + "\n"));
    const source = name.startsWith("source") ? "source" : "result";
    const each = name.endsWith("Each") ? "each" : "the";
    assert.equal(input.advice, packet(["sheet", "action", "sourceEach"]).advice
      .replace("Lead with the source. Explain each difference.", `Lead with the ${source}. Explain ${each} difference.`));
  }
});

test("the reading exercise hides the answer key, other reply, assignment and scores", () => {
  const a = readOpening("A");
  const b = readOpening("B");
  assert.notEqual(a.split("Reply A")[1], b.split("Reply B")[1]);
  for (const text of [a, b]) {
    assert.match(text, /Sol in Foundry/);
    assert.doesNotMatch(text, /Sol in the PDF|Importer behavior|\[panel\]|predicted|version|Before the visual/);
  }
});

test("a missing, repeated or displaced marker cannot be scored", () => {
  const one = "## sheet\nA\n[panel]\n## hook\n[panel]\nB\n## tree\nC\n[panel]";
  assert.equal(splitPanels(one).hook, "[panel]\nB");
  for (const bad of ["", "[panel]\n[panel]", "text [panel]"]) {
    assert.throws(() => splitPanels(one.replace("[panel]", bad)));
  }
  assert.throws(() => splitPanels(one.replace("sheet", "tree")));
});

test("a missing turn, a static frame and an incorrect game cannot count as deliveries", () => {
  const rows = records("conversations");
  const game = rows.find(r => r.cue === "game");
  const stopped = rows.find(r => r.result === "guard");
  assert.equal(Object.values(deliveries([stopped]))[0].complete, 0);
  assert.throws(() => deliveries([game, game]), /Duplicate/);
  assert.throws(() => deliveries([{ ...game, frames: { initial: "start", won: "start" } }]), /visible/);
  assert.throws(() => deliveries([{ ...game, traces: "bad" }]), /disagree/);
});

test("the hook and Git reproduce the two decisions", () => {
  assert.deepEqual(rollback(), ["blocked", "allowed", "allowed", "allowed"]);
  assert.deepEqual(worktrees(), [
    [["second", true], ["first", false]],
    [["second", true], ["second", false]],
  ]);
});

test("the lost turns stay visible and the two catalogs stay separate", () => {
  const chats = records("conversations");
  const totals = deliveries(chats);
  assert.equal(chats.length, 64);
  const stopped = status => chats.filter(r => r.result === status).map(r => r.id);
  assert.deepEqual(stopped("guard"), ["q07", "q08", "k03", "k04", "s07", "s08"]);
  assert.deepEqual(stopped("interrupted"), ["q19", "q20"]);
  assert.equal(totals["k adjective"].complete, 3);
  for (const group of ["stock", "discover"]) {
    assert.equal(totals[group + " adjective"].shown, 4);
    assert.equal(totals[group + " example"].shown, 0);
    for (const name of ["hook", "sheet"]) {
      const rows = chats.filter(r => r.advice === group && r.name === name);
      assert.equal(rows.filter(r => r.cue === "example" && r.result === "text").length, 2);
      assert.equal(rows.filter(r => r.cue === "adjective" && r.result === "interactive").length, 2);
    }
  }
});

test("the final substitutions preserve the missing follow-ups and the recovery check", () => {
  const chats = records("conversations");
  const counts = Object.values(leadCounts(chats));
  assert.deepEqual(counts.map(c => c.finished), [1, 2, 2, 2, 1]);
  assert(counts.every(c => c.reassurance === c.finished && c.complete === 0));
  const sample = chats.find(r => r.id === "s01");
  sample.predicted = "111";
  sample.recovery = false;
  assert.equal(leadCounts(chats).sourceThe.complete, 0);
  sample.recovery = true;
  assert.equal(leadCounts(chats).sourceThe.complete, 1);
  sample.read = false;
  assert.throws(() => leadCounts(chats));
});

test("inconsistent and miscalibrated judgments are reported, missing scores fail replay", () => {
  const anchors = JSON.parse(readFileSync(new URL("data/anchors.json", import.meta.url)));
  const rows = records("handoffs");
  const { disagreements, misses, byVersion } = reviews(rows, anchors);
  assert.equal(disagreements, 17);
  assert.deepEqual(misses, ["W", "Z"]);
  assert.deepEqual(byVersion.current, [1, 0, 0]);
  rows[0].votes.pop();
  assert.throws(() => reviews(rows, anchors));
  const fresh = records("openings");
  assert.equal(predictions(fresh).short.full, 2);
  assert.throws(() => predictions(fresh.slice(1)));
  assert.throws(() => leadCounts([]));
});
