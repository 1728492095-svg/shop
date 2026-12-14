// 单机版：用手机本地存储代替服务器接口（DATA 由 build_offline.py 写入）
session = { username: "本机" };
const db = store.get("offline", { stock: {}, orders: [] });
const save = () => store.set("offline", db);
const stockOf = p => db.stock[p.id] ?? p.stock;

api = async function (path, body) {
  const url = new URL(path, "https://jackshop.local");
  const route = url.pathname;
  if (route === "/products") {
    const q = (url.searchParams.get("q") || "").toLowerCase(), cat = url.searchParams.get("category");
    const sort = url.searchParams.get("sort");
    const products = DATA.products
      .filter(p => (!cat || p.category === cat) && (p.name + "\n" + p.description).toLowerCase().includes(q))
      .map(p => ({ ...p, stock: stockOf(p) }));
    if (sort) products.sort((a, b) => sort === "price_asc" ? a.price - b.price : b.price - a.price);
    return { products, categories: [...new Set(DATA.products.map(p => p.category))] };
  }
  let m = route.match(/^\/products\/(\d+)\/offers$/);
  if (m) {
    const p = DATA.products.find(x => x.id === +m[1]);
    return { product: { ...p, stock: stockOf(p) }, offers: p.offers };
  }
  if (route === "/orders" && !body) return db.orders;
  if (route === "/orders") {
    if (!body.items.length) throw new Error("购物车是空的");
    const items = body.items.map(({ id, qty }) => {
      const p = DATA.products.find(x => x.id === id);
      if (stockOf(p) < qty) throw new Error(`“${p.name}”库存不足，仅剩 ${stockOf(p)} 件`);
      return { product_id: id, name: p.name, price: p.price, qty };
    });
    for (const i of items) db.stock[i.product_id] = stockOf(DATA.products.find(p => p.id === i.product_id)) - i.qty;
    const order = { id: db.orders.length + 1, status: "待付款", created: Date.now() / 1000, items,
      total: items.reduce((s, i) => s + i.price * i.qty, 0),
      receiver: body.receiver, phone: body.phone, address: body.address };
    db.orders.unshift(order); save();
    return order;
  }
  m = route.match(/^\/orders\/(\d+)\/(pay|cancel|receive)$/);
  const order = db.orders.find(o => o.id === +m[1]);
  const [from, to] = { pay: ["待付款", "待收货"], cancel: ["待付款", "已取消"], receive: ["待收货", "已完成"] }[m[2]];
  if (order.status !== from) throw new Error("订单状态已变化");
  order.status = to;
  if (to === "已取消") for (const i of order.items) db.stock[i.product_id] += i.qty;
  save();
  return { status: to };
};
document.querySelector("#account").hidden = true;
