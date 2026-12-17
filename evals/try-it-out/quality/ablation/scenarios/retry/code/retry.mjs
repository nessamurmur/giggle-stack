// Retry policy for outgoing HTTP requests.
// Usage: node retry.mjs 503 429:2 200   (one response per attempt: status, or status:retry-after-seconds)

const BASE_DELAY_MS = 100;
const MAX_DELAY_MS = 3000;
const MAX_ATTEMPTS = 8;
const TIME_BUDGET_MS = 10_000;

function isRetryable(status) {
  return status >= 500 || status === 408 || status === 429;
}

export class RetryPolicy {
  #attempts = 0;
  #backoffStep = 0;
  #waitedMs = 0;

  // Delay in ms before the next attempt, or null to stop retrying.
  nextDelay({ status, retryAfter }) {
    this.#attempts++;
    if (!isRetryable(status) || this.#attempts >= MAX_ATTEMPTS) return null;

    let delay;
    if (status === 429 && retryAfter !== undefined) {
      delay = retryAfter * 1000;
      if (delay > MAX_DELAY_MS) return null;
    } else {
      delay = Math.min(BASE_DELAY_MS * 2 ** this.#backoffStep, MAX_DELAY_MS);
      this.#backoffStep++;
    }

    if (this.#waitedMs + delay > TIME_BUDGET_MS) return null;
    this.#waitedMs += delay;
    return delay;
  }
}

// Replays a list of responses and reports the waits and how it ended.
export function replay(responses) {
  const policy = new RetryPolicy();
  const delays = [];
  for (const response of responses) {
    if (response.status < 400) return { delays, outcome: "ok" };
    const delay = policy.nextDelay(response);
    if (delay === null) return { delays, outcome: "giveup" };
    delays.push(delay);
  }
  return { delays, outcome: "pending" };
}

if (import.meta.main) {
  const responses = process.argv.slice(2).map((arg) => {
    const [status, retryAfter] = arg.split(":").map(Number);
    return { status, retryAfter };
  });
  const { delays, outcome } = replay(responses);
  console.log(`waits: ${delays.join(", ") || "none"} ms; ${outcome}`);
}
