import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import test from "node:test";
import { decide } from "../quota.mjs";
import { receipt, handoff } from "./codex.mjs";
import { decide as transition } from "../domain-effects/fixtures/pure.mjs";
import { toList } from "./build/dev/javascript/prelude.mjs";
import * as core from "./build/dev/javascript/giggle_eval/giggle_eval.mjs";
import { compare, pagingHistory, prompts } from "./experiment.mjs";
import { reading } from "../collaboration/replay.mjs";

const parse = s => core.parse(toList(s.split(" ")));
const run = "run domain-effects --model astra";
const pairing = "run collaboration --model astra";

test("only an explicit Astra command can launch a pair", () => {
  for (const bad of ["run", "run domain-effects", run + " --force", run + " --dryrun", run.replace("astra", "sol")]) {
    assert.ok(parse(bad) instanceof core.Invalid);
  }
  assert.deepEqual(core.pair(parse(run).comparison), ["pstack", "draft"]);
  assert.deepEqual(core.pair(parse(run + " --reverse").comparison), ["draft", "pstack"]);
  assert.deepEqual(core.pair(parse(run + " --unaided").comparison), ["default", "draft"]);
});

test("the unaided prompt excludes advice and grading instructions", () => {
  const { requests } = prompts(new core.Unaided());
  assert.match(requests.default, /^A pickup desk .*work alone\.$/);
  assert.ok(requests.draft.startsWith(requests.default + "\n\n# Model the decision"));
  assert.doesNotMatch(requests.draft, /1296|PREREG|pstack/);
});

test("reading a saved answer stays offline and requires exactly one label", () => {
  const replay = "replay collaboration";
  assert.ok(parse(replay) instanceof core.ReplayCollaboration);
  for (const label of ["A", "B"]) {
    assert.deepEqual(parse(replay + " --reply " + label), new core.ReadReply(label));
  }
  for (const option of ["--reply", "--reply C", "--reply A --reply B", "--model astra"]) {
    assert.ok(parse(replay + " " + option) instanceof core.Invalid);
  }
});

test("a request for a handoff uses the same guard and keeps the follow-up hidden", async () => {
  const command = parse(pairing + " --unaided");
  assert.equal(command.experiment, "collaboration");
  assert.ok(parse(pairing + " --dry-run").dry_run);
  assert.ok(parse(pairing + " --ignore-quota") instanceof core.Invalid);
  const { requests } = prompts(command.comparison, command.experiment);
  assert.match(requests.default, /pager sometimes throws/);
  assert.ok(requests.draft.startsWith(requests.default));
  assert.doesNotMatch(requests.draft, /nested event|immediately calls the handler|PREREG|rubric|judge/i);
  const calls = [], snapshots = [reading(), reading(21)];
  const result = await compare(command, {
    limits: () => snapshots.shift(),
    candidate: arm => { calls.push(arm); return { behavior: "submitted" }; },
  });
  assert.deepEqual(calls, ["default"]);
  assert.equal(result.status, "incomplete");
});

test("an empty reply or changed source cannot count as a submission", () => {
  const reply = [{ type: "agent_message", phase: "commentary", text: "Let me check." }, { type: "command_execution" },
    { type: "agent_message", phase: "final_answer", text: "The pager can ring twice." }];
  assert.equal(handoff(reply, false), null);
  assert.equal(handoff([{ type: "agent_message", phase: "final_answer", text: "  " }], true), null);
  assert.equal(handoff(reply.slice(0, 2), true), null);
  assert.equal(handoff(reply, true), "The pager can ring twice.");
});

test("two replies await a reader, with no automated verdict about quality", async () => {
  const record = await simulate([reading(), reading(), reading()], "", "submitted");
  assert.equal(record.status, "review");
  assert.match(record.reason, /repl/);
  assert.doesNotMatch(record.reason, /passed|page correctly/);
});

test("a pure decision emits a single page and suppresses the duplicate", () => {
  const [next, ring] = transition("waiting", "ready");
  assert.equal(ring, true);
  assert.deepEqual(transition(next, "ready"), [next, false]);
});

function check(name) {
  return spawnSync(process.execPath, ["evals/domain-effects/check.mjs",
    "evals/domain-effects/fixtures/" + name + ".mjs"], { encoding: "utf8" });
}

test("1,296 traces pass and a reopened order pages twice", () => {
  const good = check("pure");
  assert.equal(good.status, 0, good.stderr);
  assert.match(good.stdout, /^1296 traces passed/);
  const bad = check("reopen");
  assert.equal(bad.status, 1);
  assert.match(bad.stderr, /ERR_ASSERTION.*placed.*ready.*placed.*ready/);
  assert.match(bad.stderr, /actual: \[ 'A', 'A' \]/);
});

test("a duplicate after the handler returns fails before the grader reports a pass", () => {
  const late = check("deferred");
  assert.equal(late.status, 1, late.stdout);
  assert.match(late.stderr, /actual: \[ 'A', 'A' \]/);
  assert.doesNotMatch(late.stdout, /traces passed/);
});

test("a handler returning a promise fails even when every page is immediate", () => {
  const result = check("async");
  assert.equal(result.status, 1);
  assert.match(result.stderr, /The handler must be synchronous/);
});

test("missing data, credits, warnings and an exhausted second window block starts", () => {
  for (const change of [
    s => { delete s.ordinaryUsageAllowed; },
    s => { s.rateLimits.credits.hasCredits = true; },
    s => { s.rateLimits.rateLimitReachedType = "warning"; },
    s => { s.rateLimits.spendControlReached = true; },
    s => { s.rateLimits.primary.resetsAt = 1; },
    s => { s.rateLimits.secondary = reading(51).rateLimits.primary; },
  ]) {
    const s = reading();
    change(s);
    assert.match(decide([s]), /^skip/);
    assert.match(decide([reading(), s]), /^skip/);
  }
  assert.match(decide([reading(50)]), /^eligible/);
  assert.match(decide([reading(), reading(19)]), /^skip/);
  const reset = reading();
  reset.rateLimits.primary.resetsAt++;
  assert.match(decide([reading(), reset]), /^skip/);
});

test("50.1% usage closes one or two completed turns but blocks either start", () => {
  const over = reading(50.1);
  assert.equal(decide([over]), "skip: over half used");
  assert.equal(decide([reading(50), over]), "skip: over half used");

  const paid = reading();
  paid.rateLimits.credits.hasCredits = true;
  for (const starts of [[reading(50)], [reading(50), reading(50)]]) {
    assert.equal(decide([...starts, over], { closing: true }), "recorded");
    for (const invalid of [undefined, paid, reading(101)]) {
      assert.match(decide([...starts, invalid], { closing: true }), /^skip/);
    }
  }
  assert.match(decide([reading(50)], { closing: true }), /^skip/);
});

function simulate(snapshots, options = "", behavior = "pass") {
  const calls = [];
  const result = compare(parse(run + options), {
    limits: () => snapshots.shift(),
    candidate: arm => {
      calls.push(arm);
      return { behavior };
    },
  });
  return result.then(record => ({ calls, ...record }));
}

test("dry runs, missing readings and a spent window start zero sessions", async () => {
  assert.deepEqual((await simulate([reading()], " --dry-run")).calls, []);
  for (const snapshots of [[], [reading(51)]]) {
    const { status, calls } = await simulate(snapshots);
    assert.equal(status, "skipped");
    assert.deepEqual(calls, []);
  }
});

test("a one-point rise, lost reading or failed session stops after one", async () => {
  for (const [after, behavior] of [[reading(21)], [undefined], [reading(), "unknown"]]) {
    const result = await simulate([reading(), after], "", behavior);
    assert.equal(result.status, "incomplete");
    assert.deepEqual(result.calls, ["pstack"]);
  }
});

test("only a stable integer meter at or below half permits the second start", () => {
  for (let before = 0; before <= 100; before++) {
    for (let after = 0; after <= 100; after++) {
      const allowed = decide([reading(before), reading(after)]) === "eligible: second session";
      assert.equal(allowed, before <= 50 && before === after, `${before} -> ${after}`);
    }
  }
});

test("a lost closing reading preserves both results as incomplete", async () => {
  const result = await simulate([reading(), reading()]);
  assert.equal(result.results.length, 2);
  assert.equal(result.status, "incomplete");
});

test("a complete pair takes three readings and still needs human review", async () => {
  const result = await simulate([reading(), reading(), reading(21)], " --reverse");
  assert.deepEqual(result.calls, ["draft", "pstack"]);
  assert.equal(result.readings.length, 3);
  assert.equal(result.status, "review");
});

test("a client warning or missing completion invalidates an otherwise clean exit", () => {
  const usage = { input_tokens: 81, output_tokens: 14 };
  const stdout = JSON.stringify({ type: "turn.completed", usage });
  assert.equal(receipt({ status: 0, stdout }).complete, true);
  assert.equal(receipt({ status: null, stdout }).complete, false);
  assert.equal(receipt({ status: 0, stdout: "" }).complete, false);
  assert.equal(receipt({ status: 0, stdout, stderr: "usage limit" }).complete, false);
});

test("a new paging failure is comparable only under matching conditions", () => {
  function record(behavior, draft) {
    return {
      status: "review", versions: { prompts: { draft }, checker: "v1" },
      results: [{ arm: "draft", behavior }],
    };
  }
  const history = pagingHistory([record("pass", "one"), record("fail", "two"), record("fail", "one")]);
  assert.deepEqual(history.map(r => r.results[0].regression), [false, false, true]);
});
