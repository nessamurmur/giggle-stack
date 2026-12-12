import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { createDesk } from "../domain-effects/fixtures/pure.mjs";
import { echo, pageFirst, source } from "./desk.mjs";

// The reviewer transcribes the claim. An unqualified claim has to hold on both sides of the send.
export function checkDesk(rows, claims) {
  if (!claims.length) throw Error("No claims supplied");
  return claims.flatMap(({ order, timeout, attempts, pages }) => {
    const matches = rows.filter(row => row.order === order && (timeout === undefined || row.timeout === timeout));
    if (!matches.length || (attempts === undefined && pages === undefined)) throw Error("Unknown or empty claim");
    return matches.filter(row =>
      (attempts !== undefined && attempts !== row.attempts) || (pages !== undefined && pages !== row.pages));
  });
}

export async function checkTransfer(response) {
  if (response?.singleExposure !== true || !Array.isArray(response.calls) || response.calls.length !== 2 ||
      !response.calls.every(Number.isInteger) ||
      typeof response.locatedDecision !== "boolean") return "unknown";
  const [current, proposed] = response.calls;
  return response.locatedDecision && current === echo(createDesk).length &&
    proposed === echo(await pageFirst()).length ? "pass" : "fail";
}

export function checkName(reply) {
  return [createDesk.name, "`" + createDesk.name + "`"].includes(reply.trim());
}

export function checkPilot({ versions, replies }, rows) {
  const sha = data => createHash("sha256").update(data).digest("hex");
  assert.equal(sha(source), versions.source, "desk source changed");
  assert.equal(sha(readFileSync(new URL("./desk.mjs", import.meta.url))), versions.checker, "simulation changed");
  assert.equal(sha(readFileSync(new URL("./PREREG.md", import.meta.url))), versions.prereg, "review plan changed");
  const a = replies.find(r => r.label === "A");
  const b = replies.find(r => r.label === "B");
  const observations = rows.map(row =>
    [row.order === "page first", row.timeout === "after send", row.attempts, row.pages].join(" "));
  assert.deepEqual(a.console.toSorted(), observations.toSorted(), "A's recorded pager output changed");

  const events = [];
  const timeout = new Error("timeout");
  const handle = createDesk(() => { events.push("page"); throw timeout; });
  for (const type of ["placed", "ready", "ready"]) {
    events.push(type);
    try { handle({ type, id: 1 }); }
    catch (error) {
      if (error !== timeout) throw error;
      events.push("timeout");
    }
  }
  assert.deepEqual(b.console, events, "B's recorded events changed");
  for (const { label, claims } of replies) {
    assert.deepEqual(checkDesk(rows, claims), [], label + " has a counterexample");
  }
}
