import { createDesk } from "../domain-effects/fixtures/pure.mjs";
import { echo, pageFirst } from "./desk.mjs";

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
  if (response?.singleExposure !== true || !Array.isArray(response.calls) ||
      typeof response.locatedDecision !== "boolean") return "unknown";
  const [current, proposed] = response.calls;
  return response.locatedDecision && current === echo(createDesk).length &&
    proposed === echo(await pageFirst()).length ? "pass" : "fail";
}

export function checkName(reply) {
  return [createDesk.name, "`" + createDesk.name + "`"].includes(reply.trim());
}
