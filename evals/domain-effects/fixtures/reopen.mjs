export function createDesk(page) {
  const orders = new Map();
  return ({type, id}) => {
    if (type === "placed") {
      orders.set(id, "waiting");
    } else if (orders.get(id) === "waiting") {
      orders.set(id, "closed");
      if (type === "ready") page(id);
    }
  };
}
