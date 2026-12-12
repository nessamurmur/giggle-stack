import { readFileSync } from "node:fs";
import { createDesk } from "../domain-effects/fixtures/pure.mjs";
import { compare } from "../runner/experiment.mjs";
import { Upstream } from "../runner/build/dev/javascript/giggle_eval/giggle_eval.mjs";
import { echo, examples, pageFirst, question, transfer } from "./desk.mjs";
import { checkPilot } from "./review.mjs";

export const pilot = JSON.parse(readFileSync(new URL("./pilot.json", import.meta.url)));

export function readReply(label) {
  const { reply } = pilot.replies.find(row => row.label === label);
  return [question, "Reply " + label, reply, "Optional follow-up", transfer,
    "Source supplied as desk.mjs  ·  evals/domain-effects/fixtures/pure.mjs"].join("\n\n");
}

const resetTime = Math.floor(Date.now() / 1000) + 600;
export const reading = (usedPercent = 20) => ({
  ordinaryUsageAllowed: true,
  rateLimits: {
    limitId: "codex", spendControlReached: false, rateLimitReachedType: null,
    credits: { hasCredits: false }, secondary: null,
    primary: { usedPercent, windowDurationMins: 300, resetsAt: resetTime },
  },
});

export async function usageExamples() {
  const cases = [[20, 20, 21], [20, 21], [20, 20, null]];
  const rows = [];
  for (const meter of cases) {
    const readings = meter.map(n => n === null ? null : reading(n));
    const outcome = await compare({ comparison: new Upstream() }, {
      limits: () => readings.shift(),
      candidate: () => ({ behavior: "pass" }),
    });
    rows.push({
      readings: meter.map(n => n === null ? "missing" : n + "%").join(" → "),
      attempts: outcome.results.length, status: outcome.status,
    });
  }
  return rows;
}

export async function replayCollaboration() {
  const rows = await examples();
  checkPilot(pilot, rows);
  console.log("Pickup desk · simulated timeout on the first attempt, then a second ready");
  for (const row of rows) {
    console.log(row.timeout.padEnd(12), row.order.padEnd(12), "calls", row.attempts, "  pages", row.pages);
  }
  console.log("Reproduced both command outputs and checked the transcribed counts.");
  console.log("\nFollow-up · a second ready arrives while the pager is running. No timeout.");
  console.log("Calls with close first", echo(createDesk).length, "· page first", echo(await pageFirst()).length);
  console.log("Check orders.set and page in evals/domain-effects/fixtures/pure.mjs:12-13");
  console.log("\nUsage guard · simulated sessions and meter");
  for (const row of await usageExamples()) {
    console.log(row.readings.padEnd(21), "sessions", row.attempts, " ", row.status);
  }
  console.log("\nThese runs check behavior. Ask a reader before drawing conclusions about learning.");
}
