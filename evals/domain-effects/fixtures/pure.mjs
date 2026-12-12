export function decide(state, event) {
  if (state === undefined && event === "placed") return ["waiting", false];
  if (state === "waiting" && event === "cancelled") return ["closed", false];
  if (state === "waiting" && event === "ready") return ["closed", true];
  return [state, false];
}

export function createDesk(page) {
  const orders = new Map();
  return ({type, id}) => {
    const [next, ring] = decide(orders.get(id), type);
    orders.set(id, next);
    if (ring) page(id);
  };
}
