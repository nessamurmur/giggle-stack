// Candidate transfer questions, answered by running the scenario's code.
import { replay } from "./code/retry.mjs";

const cases = {
  "first-try": "200",
  "one-retry": "503 200",
  "doubling": "503 503 503 200",
  "cap": "503 503 503 503 503 503 503 200",
  "attempt-limit": "503 503 503 503 429:0 429:0 429:0 503 200",
  "retry-after": "429:2 200",
  "retry-after-at-cap": "429:3 200",
  "retry-after-over-cap": "429:4 200",
  "retry-after-zero": "429:0 200",
  "429-keeps-step": "503 429:1 503 200",
  "429-no-header": "429 503 200",
  "429s-keep-step": "503 429:1 429:1 503 503 200",
  "not-found": "404 200",
  "bad-request-later": "503 400 200",
  "timeout-408": "408 408 200",
  "budget-exact": "429:3 429:3 429:3 429:1 200",
  "budget-over": "429:3 429:3 429:3 429:2 200",
  "budget-backoff": "429:3 429:3 429:3 503 503 503 503 200",
  "attempts-count-429": "429:1 429:1 429:1 429:1 429:1 429:1 429:1 503 200",
  "over-cap-later": "500 502 429:5 200",
};

function describe(token) {
  const [status, retryAfter] = token.split(":");
  return retryAfter === undefined ? status : `${status} with Retry-After: ${retryAfter}`;
}

const out = Object.entries(cases).map(([id, spec]) => {
  const tokens = spec.split(" ");
  const responses = tokens.map((t) => {
    const [status, retryAfter] = t.split(":").map(Number);
    return { status, retryAfter };
  });
  const { delays, outcome } = replay(responses);
  if (outcome === "pending") throw new Error(`${id}: ran out of responses`);
  const answer = [...delays, outcome].join(",");
  const input = `The server would answer the client's attempts at one request with these responses, in order: ${tokens.map(describe).join("; ")}. Retry-After is in seconds.`;
  return { id, input, answer };
});
console.log(JSON.stringify(out, null, 1));
