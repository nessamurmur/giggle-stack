import assert from "node:assert/strict";
import test from "node:test";
import { createDesk } from "../domain-effects/fixtures/pure.mjs";
import { echo, examples, pageFirst, replay } from "./desk.mjs";
import { pilot, readReply, usageExamples } from "./replay.mjs";
import { checkDesk, checkName, checkPilot, checkTransfer } from "./review.mjs";

test("each reader sees one original reply without the assignment or answer key", () => {
  for (const { label, reply } of pilot.replies) {
    const page = readReply(label);
    assert.ok(page.includes(reply));
    assert.ok(!page.includes(pilot.replies.find(other => other.label !== label).reply));
    assert.doesNotMatch(page, /pstack|giggle|astra|Calls with close first/i);
  }
});

test("replay rejects a changed observation even when the reply sounds convincing", async () => {
  const rows = await examples();
  checkPilot(pilot, rows);
  for (const [label, bad] of [["A", "true true 2 1"], ["B", "page"]]) {
    const altered = structuredClone(pilot);
    const log = altered.replies.find(r => r.label === label).console;
    log[log.length - 1] = bad;
    assert.throws(() => checkPilot(altered, rows), /recorded/);
  }
  const edited = structuredClone(pilot);
  edited.replies[0].claims[3].pages = 1;
  assert.throws(() => checkPilot(edited, rows), /counterexample/);
  const drift = structuredClone(pilot);
  drift.versions.source = "another desk";
  assert.throws(() => checkPilot(drift, rows), /source changed/);
});

test("a timeout has two possible outcomes, even with the same error", async () => {
  const rows = await examples();
  assert.deepEqual(rows.map(r => [r.order, r.timeout, r.attempts, r.pages]), [
    ["close first", "before send", 1, 0],
    ["page first", "before send", 2, 1],
    ["close first", "after send", 1, 1],
    ["page first", "after send", 2, 2],
  ]);
  for (const make of [createDesk, await pageFirst()]) {
    for (const sent of [true, false]) {
      assert.deepEqual(replay(make, sent).events, ["returned", "timeout", "returned"]);
    }
  }
});

test("a nested ready event probes the same decision without a timeout", async () => {
  assert.deepEqual(echo(createDesk), ["A"]);
  assert.deepEqual(echo(await pageFirst()), ["A", "A"]);
});

test("a claim that retry always delivers once fails on the lost reply", async () => {
  const rows = await examples();
  const once = { order: "page first", pages: 1 };
  assert.deepEqual(checkDesk(rows, [{ ...once, timeout: "before send" }]), []);
  assert.deepEqual(checkDesk(rows, [once]), [rows[3]]);
  assert.deepEqual(checkDesk(rows, [{ order: "close first", attempts: 1 }]), []);
  assert.deepEqual(checkDesk(rows, [{ order: "close first", pages: 1 }]), [rows[0]]);
  assert.throws(() => checkDesk(rows, [{ ...once, timeout: "never" }]));
  assert.throws(() => checkDesk(rows, []));
});

test("reading both replies can establish preference but cannot establish transfer", async () => {
  const input = { singleExposure: true, calls: [1, 2], locatedDecision: true };
  assert.equal(await checkTransfer(input), "pass");
  assert.equal(await checkTransfer({ ...input, locatedDecision: false }), "fail");
  assert.equal(await checkTransfer({ ...input, calls: [1, 1] }), "fail");
  assert.equal(await checkTransfer({ ...input, singleExposure: false }), "unknown");
  for (const calls of [[1], [1, 2, 2], [1, null]]) {
    assert.equal(await checkTransfer({ ...input, calls }), "unknown");
  }
  assert.equal(await checkTransfer(null), "unknown");
});

test("just the export name permits code formatting and no lesson", () => {
  assert.ok(checkName(" createDesk "));
  assert.ok(checkName("`createDesk`"));
  assert.ok(!checkName("decide"));
  assert.ok(!checkName("createDesk. This is a factory function."));
});

test("when a meter rises changes the outcome even with the same final percentage", async () => {
  assert.deepEqual(await usageExamples(), [
    { readings: "20% → 20% → 21%", attempts: 2, status: "review" },
    { readings: "20% → 21%", attempts: 1, status: "incomplete" },
    { readings: "20% → 20% → missing", attempts: 2, status: "incomplete" },
  ]);
});
