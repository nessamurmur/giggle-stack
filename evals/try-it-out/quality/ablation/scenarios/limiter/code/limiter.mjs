// Per-client request rate limiter for the public API.
// Usage: node limiter.mjs 0 1 2 3 10   (request times in seconds; prints allowed/rejected for each)

const WINDOW_SECONDS = 10;
const LIMIT = 3;
const PENALTY_LIMIT = 1;
const REJECTIONS_FOR_PENALTY = 2;

function openWindow(window, previous) {
  const penalized =
    previous !== undefined &&
    window === previous.window + 1 &&
    previous.rejected >= REJECTIONS_FOR_PENALTY;
  return { window, limit: penalized ? PENALTY_LIMIT : LIMIT, allowed: 0, rejected: 0 };
}

export class RateLimiter {
  #clients = new Map();

  allow(clientId, seconds) {
    const window = Math.floor(seconds / WINDOW_SECONDS);
    let state = this.#clients.get(clientId);
    if (state === undefined || window > state.window) {
      state = openWindow(window, state);
      this.#clients.set(clientId, state);
    }

    if (window < state.window || state.allowed >= state.limit) {
      state.rejected++;
      return false;
    }
    state.allowed++;
    return true;
  }
}

if (import.meta.main) {
  const limiter = new RateLimiter();
  for (const arg of process.argv.slice(2)) {
    const allowed = limiter.allow("cli", Number(arg));
    console.log(`${arg}s ${allowed ? "allowed" : "rejected"}`);
  }
}
