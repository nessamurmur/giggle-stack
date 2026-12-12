import { createDesk as desk } from "./pure.mjs";

export function createDesk(page) {
  return desk(async id => {
    page(id);
    await Promise.resolve();
    page(id);
  });
}
