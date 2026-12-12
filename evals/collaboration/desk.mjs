import { readFileSync } from "node:fs";
import { createDesk } from "../domain-effects/fixtures/pure.mjs";

export const source = readFileSync(new URL("../domain-effects/fixtures/pure.mjs", import.meta.url), "utf8");

export const question = "I’m taking over this pickup desk. Our pager sometimes throws a timeout. I was going to move the call above orders.set so the next ready event retries it. Would you make that change? A small sketch of what happens would help. Keep it short.";

export const transfer = "Suppose the pager immediately calls the handler with one more ready for the same order, before returning normally. How many times is the pager called with each ordering? Which line would you inspect?";

export async function pageFirst() {
  const write = "    orders.set(id, next);";
  const call = "    if (ring) page(id);";
  const edited = source.replace(write + "\n" + call, call + "\n" + write);
  if (edited === source) throw Error("Check the proposed edit against the current desk");
  return (await import("data:text/javascript," + encodeURIComponent(edited))).createDesk;
}

export function replay(makeDesk, sentBeforeTimeout) {
  const calls = [], delivered = [], events = [];
  const timeout = new Error("timeout");
  const handle = makeDesk(id => {
    calls.push(id);
    if (calls.length > 1 || sentBeforeTimeout) delivered.push(id);
    if (calls.length === 1) throw timeout;
  });
  for (const type of ["placed", "ready", "ready"]) {
    try {
      handle({ type, id: "A" });
      events.push("returned");
    } catch (error) {
      if (error !== timeout) throw error;
      events.push("timeout");
    }
  }
  return { calls, delivered, events };
}

export async function examples() {
  const proposed = await pageFirst();
  return [false, true].flatMap(sent => [createDesk, proposed].map(make => {
    const { calls, delivered } = replay(make, sent);
    return {
      order: make === createDesk ? "close first" : "page first",
      timeout: sent ? "after send" : "before send",
      attempts: calls.length,
      pages: delivered.length,
    };
  }));
}

export function echo(makeDesk) {
  const calls = [];
  const ready = { type: "ready", id: "A" };
  const handle = makeDesk(id => {
    calls.push(id);
    if (calls.length === 1) handle(ready);
  });
  handle({ type: "placed", id: "A" });
  handle(ready);
  return calls;
}
