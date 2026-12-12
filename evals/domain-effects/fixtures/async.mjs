import { createDesk as desk } from "./pure.mjs";

export function createDesk(page) {
  const handle = desk(page);
  return async event => handle(event);
}
