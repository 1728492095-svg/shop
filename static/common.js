const $ = s => document.querySelector(s);
const esc = v => String(v).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const yuan = cents => "¥" + (cents / 100).toFixed(2);
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} },
};
let session = store.get("session", null);

function toast(message) {
  const t = $("#toast");
  // 打开弹窗时提示要放进弹窗里，否则会被遮住
  (document.querySelector("dialog[open]") || document.body).append(t);
  t.textContent = message;
  t.style.display = "block";
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (t.style.display = "none"), 2500);
}

async function api(path, body, method = body ? "POST" : "GET") {
  const headers = { "Content-Type": "application/json" };
  if (session) headers.Authorization = "Bearer " + session.token;
  const res = await fetch("/api" + path, { method, headers, body: body && JSON.stringify(body) });
  const data = await res.json();
  if (!res.ok) {
    if (res.status === 401 && session && path !== "/login") setSession(null);
    throw new Error(data.error);
  }
  return data;
}

function setSession(value) {
  session = value;
  store.set("session", value);
  window.onSession?.();
}

// 所有按钮和表单的异步错误统一弹提示
window.addEventListener("unhandledrejection", e => toast(e.reason.message));

function orderCard(o, actions) {
  return `<div class="card">
    <div class="row"><b>订单 #${o.id}${o.username ? " · " + esc(o.username) : ""}</b><span class="price">${esc(o.status)}</span></div>
    <div class="muted">${new Date(o.created * 1000).toLocaleString("zh-CN")}</div>
    ${o.items.map(i => `<div class="row"><span>${esc(i.name)} × ${i.qty}</span><span>${yuan(i.price * i.qty)}</span></div>`).join("")}
    <div class="muted">${esc(o.receiver)} ${esc(o.phone)}　${esc(o.address)}</div>
    <div class="row"><b>合计 <span class="price">${yuan(o.total)}</span></b><span>${actions}</span></div></div>`;
}
