import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const { createDesk } = await import(pathToFileURL(resolve(process.argv[2])));
const events = ["A", "B"].flatMap(id =>
  ["placed", "ready", "cancelled"].map(type => Object.freeze({ type, id }))
);

function shouldPage(history, { type, id }) {
  if (type !== "ready") return false;
  const prior = history.filter(event => event.id === id).map(event => event.type);
  const start = prior.indexOf("placed");
  return start >= 0 && prior.slice(start).every(event => event === "placed");
}

const finalChecks = [];
function replay(trace) {
  if (trace.length < 4) {
    for (const event of events) replay([...trace, event]);
    return;
  }
  const pages = [];
  const expected = [];
  const history = [];
  const handle = createDesk(id => pages.push(id));
  const check = () => assert.deepEqual(pages, expected, JSON.stringify(history));
  for (const event of trace) {
    if (shouldPage(history, event)) expected.push(event.id);
    history.push(event);
    const result = handle(event);
    assert.notEqual(typeof result?.then, "function", "The handler must be synchronous");
    check();
  }
  finalChecks.push(check);
}

replay([]);
process.once("beforeExit", () => {
  for (const check of finalChecks) check();
  console.log(`${finalChecks.length} traces passed, paging checked after every event`);
});
