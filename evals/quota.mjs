import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

function windows(snapshot) {
  const limit = snapshot?.rateLimitsByLimitId?.codex ?? snapshot?.rateLimits;
  if (snapshot?.ordinaryUsageAllowed !== true || limit?.limitId !== "codex" ||
      limit.spendControlReached !== false || limit.rateLimitReachedType !== null ||
      limit.credits?.hasCredits !== false || !limit.primary || limit.secondary === undefined) {
    return null;
  }
  return limit.secondary === null ? [limit.primary] : [limit.primary, limit.secondary];
}

export function decide(readings, { closing = false } = {}) {
  if (!Array.isArray(readings) || readings.length < (closing ? 2 : 1) || readings.length > 3) {
    return "skip: missing readings";
  }
  const [first, next, last] = readings.map(windows);
  if (!first || next === null || last === null) return "skip: unconfirmed allowance or credit status";
  for (const w of [...first, ...(next ?? []), ...(last ?? [])]) {
    if (!Number.isFinite(w?.usedPercent) || w.usedPercent < 0 || w.usedPercent > 100 ||
        !Number.isInteger(w.windowDurationMins) || w.windowDurationMins <= 0 ||
        !Number.isInteger(w.resetsAt) || w.resetsAt <= Date.now() / 1000) {
      return "skip: unknown or expired window";
    }
  }
  if (closing || last) return "recorded";
  if ([...first, ...(next ?? [])].some(w => w.usedPercent > 50)) return "skip: over half used";
  if (!next) return "eligible: first session";
  if (first.length !== next.length || first.some((w, i) =>
    w.resetsAt !== next[i].resetsAt || w.windowDurationMins !== next[i].windowDurationMins ||
    next[i].usedPercent < w.usedPercent || next[i].usedPercent - w.usedPercent >= 1)) {
    return "skip: usage rose by a point or the window changed";
  }
  return "eligible: second session";
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const verdict = decide(JSON.parse(readFileSync(0, "utf8")));
  console.log(verdict);
  if (verdict.startsWith("skip")) process.exitCode = 1;
}
