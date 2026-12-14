// 单机版界面：本店不收款，付款一律跳到对应的购物 App
const APPS = {
  taobao: q => "taobao://s.taobao.com?q=" + q,
  jd: q => "openjd://virtual?params=" + encodeURIComponent(JSON.stringify(
    { des: "productList", keyWord: decodeURIComponent(q), from: "search", category: "jump" })),
  pdd: q => "pinduoduo://com.xunmeng.pinduoduo/search_result.html?search_key=" + q,
  xianyu: () => "fleamarket://",  // 只打开 App，关键词靠剪贴板
};

function jump(platform, keyword) {
  const web = DATA.platforms[platform].search.replace("{}", encodeURIComponent(keyword));
  const message = { app: APPS[platform](encodeURIComponent(keyword)), web, keyword };
  const native = window.webkit?.messageHandlers?.jump;
  if (native) native.postMessage(message); else window.open(web, "_blank", "noopener");
}

const buttons = keyword => Object.entries(DATA.platforms).map(([key, p]) =>
  `<button data-jump="${key}" data-kw="${esc(keyword)}">${esc(p.name)}</button>`).join(" ");

compare = async function (id) {
  const p = DATA.products.find(x => x.id === id);
  const best = Math.min(...p.offers.filter(o => o.platform !== "xianyu").map(o => o.price));
  $("#compare").innerHTML = `<h3>${esc(p.name)} · 去哪买</h3>
    <p class="muted">⚠️ 价格都是示例数据，实际价格以各 App 为准。闲鱼是二手，不参与最低价比较。</p>
    ${p.offers.map(o => `<div class="row" style="margin:10px 0">
      <span><b>${esc(DATA.platforms[o.platform].name)}</b> ${o.price === best && o.platform !== "xianyu" ? "🏷️最低" : ""}<br>
        <span class="price">${yuan(o.price)}</span> <span class="muted">示例价</span></span>
      <button class="primary" data-jump="${o.platform}" data-kw="${esc(p.name)}">打开购买</button></div>`).join("")}
    <p class="muted">商品名会自动复制，没直接进搜索结果时，在对方 App 里粘贴搜索。</p>
    <button class="close">关闭</button>`;
  if (!$("#compare").open) $("#compare").showModal();
};

renderCart = function () {
  $("#cart").innerHTML = cart.length ? cart.map(i => `<div class="card">
      <div class="row"><span>${esc(i.emoji)} <b>${esc(i.name)}</b> × ${i.qty}</span>
        <button data-qty="${i.id}" data-d="${-i.qty}">移除</button></div>
      <p><button class="primary" data-compare="${i.id}">选择平台付款</button></p></div>`).join("")
    : `<p class="muted">清单是空的，去首页看看吧</p>`;
};

function renderSearchElsewhere() {
  const q = $("#q").value.trim();
  $("#elsewhere").innerHTML = q ? `<p>在其他平台搜索“${esc(q)}”的全部商品：</p><p>${buttons(q)}</p>` : "";
}
$("#products").insertAdjacentHTML("beforebegin", `<div id="elsewhere"></div>`);
$("#q").addEventListener("input", renderSearchElsewhere);
$("#q").placeholder = "搜任何商品，可跳到淘宝、闲鱼等";
document.querySelector('[data-view="orders"]').hidden = true;
$('[data-view="cart"]').firstChild.textContent = "清单 ";

document.addEventListener("click", e => {
  const b = e.target.closest("[data-jump]");
  if (b) jump(b.dataset.jump, b.dataset.kw);
});
