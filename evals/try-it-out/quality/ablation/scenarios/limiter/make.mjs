// Candidate transfer questions, answered by running the scenario's code.
import { RateLimiter } from "./code/limiter.mjs";

const cases = {
  "fourth-in-window": [0, 1, 2, 3],
  "boundary": [8, 9, 10, 11],
  "not-sliding": [5, 6, 7, 12],
  "same-second": [7, 7, 7, 7, 7, 7],
  "one-rejection": [0, 1, 2, 3, 10, 11, 12],
  "two-rejections": [0, 1, 2, 3, 4, 10, 11],
  "penalty-edge": [0, 1, 2, 3, 4, 19, 20, 21],
  "skipped-window": [0, 1, 2, 3, 4, 20, 21],
  "compounding": [0, 1, 2, 3, 4, 10, 11, 12, 20, 21],
  "penalty-one-reject": [0, 1, 2, 3, 4, 10, 11, 20, 21, 22],
  "recovers": [0, 1, 2, 3, 4, 10, 20, 21, 22, 23],
  "three-rejections": [20, 21, 22, 23, 24, 29, 30, 31],
  "late": [10, 11, 5, 12, 13],
  "late-penalty": [10, 3, 4, 20, 21],
  "late-one": [10, 11, 3, 12, 20, 21, 22],
  "late-same-window": [12, 11, 13, 14],
  "big-times": [1008, 1009, 1010, 1011, 1012, 1013],
  "under-limit": [0, 9, 10, 19, 20],
  "boundary-penalty": [7, 8, 9, 9, 9, 10, 10],
  "long-gap": [0, 1, 2, 3, 4, 100, 101, 102],
};

const out = Object.entries(cases).map(([id, times]) => {
  const limiter = new RateLimiter();
  const answer = times.map((t) => (limiter.allow("client", t) ? "y" : "n")).join("");
  const input = `One client sends requests at these times, in seconds, in this order: ${times.join(", ")}. Which requests are allowed?`;
  return { id, input, answer };
});
console.log(JSON.stringify(out, null, 1));
