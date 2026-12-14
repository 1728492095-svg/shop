// 试穿模拟（本地绘图，不是 AI 生成）。照片只在手机上处理，不上传、不保存。
const WEAR = { "纯棉 T 恤": "tee", "连帽卫衣": "hoodie", "直筒牛仔裤": "jeans", "收腰连衣裙": "dress" };
let kind = "tee", color = "#3b6fd8", photo = "";

// 衣服画在 200×300 的坐标里；w 是各部位半宽
function garment(k, w) {
  const c = 100, P = (d, extra = "") => `<path d="${d}" fill="${color}" stroke="#0004" ${extra}/>`;
  if (k === "jeans") return P(`M${c - w.waist} 150 H${c + w.waist} L${c + w.hip} 172 L${c + w.hip - 4} 278 H${c + 8} L${c} 190 L${c - 8} 278 H${c - w.hip + 4} L${c - w.hip} 172 Z`);
  const hem = k === "dress" ? 225 : 162, hemW = k === "dress" ? w.hip + 14 : Math.max(w.waist, w.hip - 4);
  const sleeve = k === "hoodie" ? 150 : k === "tee" ? 100 : 82;
  const hood = k === "hoodie" ? P(`M${c - 24} 60 Q${c} 24 ${c + 24} 60 L${c + 12} 68 H${c - 12} Z`) : "";
  return hood + P(`M${c - 13} 57 Q${c} 72 ${c + 13} 57 L${c + w.sh} 66 L${c + w.sh + 17} ${sleeve} L${c + w.sh + 3} ${sleeve + 5}
    L${c + w.chest} 92 L${c + w.waist} 135 L${c + hemW} ${hem} H${c - hemW} L${c - w.waist} 135 L${c - w.chest} 92
    L${c - w.sh - 3} ${sleeve + 5} L${c - w.sh - 17} ${sleeve} L${c - w.sh} 66 Z`);
}

function body(m) {
  // 围度换算成画面半宽；身高越高，相同围度看起来越窄
  const scale = 170 / m.height, half = v => v * scale * 0.33;
  const w = { chest: half(m.chest), waist: half(m.waist), hip: half(m.hip) };
  w.sh = Math.max(w.chest + 5, 32);
  const skin = "#e9c4a6", limb = (x1, y1, x2, y2, t) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${skin}" stroke-width="${t}" stroke-linecap="round"/>`;
  return `<svg viewBox="0 0 200 300" style="width:100%;max-height:46vh">
    <circle cx="100" cy="34" r="20" fill="${skin}"/><rect x="93" y="48" width="14" height="18" fill="${skin}"/>
    ${limb(100 - w.sh, 72, 100 - w.sh - 14, 165, 11)}${limb(100 + w.sh, 72, 100 + w.sh + 14, 165, 11)}
    ${limb(100 - w.hip / 2, 165, 100 - w.hip / 2 - 2, 282, w.hip * .7)}${limb(100 + w.hip / 2, 165, 100 + w.hip / 2 + 2, 282, w.hip * .7)}
    <path d="M${100 - w.sh} 66 H${100 + w.sh} L${100 + w.chest} 92 L${100 + w.waist} 135 L${100 + w.hip} 172 H${100 - w.hip} L${100 - w.waist} 135 L${100 - w.chest} 92 Z" fill="${skin}"/>
    ${garment(kind, w)}</svg>`;
}

const sizeFor = (cm, limits) => ["S", "M", "L", "XL"][limits.findIndex(x => cm <= x)] || "XXL";

function drawBody() {
  const m = {};
  for (const el of $("#bodyForm").elements) if (el.name) m[el.name] = Number(el.value);
  store.set("body", m);
  const bmi = m.weight / (m.height / 100) ** 2;
  // 没填围度时按身高体重粗略估算
  m.chest ||= Math.round(m.height * .28 + bmi * 1.9);
  m.waist ||= Math.round(m.height * .08 + bmi * 2.9);
  m.hip ||= Math.round(m.height * .25 + bmi * 2.3);
  const ok = $("#bodyForm").checkValidity();
  $("#result").innerHTML = ok ? body(m) + `<p>参考尺码：<b>${kind === "jeans" ? sizeFor(m.waist, [68, 74, 80, 88]) : sizeFor(m.chest, [88, 96, 104, 112])}</b>
    <span class="muted">胸 ${m.chest} / 腰 ${m.waist} / 臀 ${m.hip} cm，以商家尺码表为准</span></p>` : `<p class="muted">请检查身高、体重和围度是否填对</p>`;
}

function drawPhoto() {
  $("#stage").hidden = !photo;
  if (!photo) return;
  $("#photo").src = photo;
  $("#overlay").innerHTML = `<svg viewBox="30 20 140 270" preserveAspectRatio="none" style="width:100%;height:100%;opacity:.85">${garment(kind, { sh: 36, chest: 31, waist: 26, hip: 33 })}</svg>`;
  place();
}

let pos = { x: 50, y: 52, w: 60, h: 62 };
function place() {
  Object.assign($("#overlay").style, { left: pos.x - pos.w / 2 + "%", top: pos.y - pos.h / 2 + "%", width: pos.w + "%", height: pos.h + "%" });
}

const saved = store.get("body", {});
const field = (name, label, min, max, need) => `<label>${label}<input name="${name}" type="number" inputmode="decimal" min="${min}" max="${max}" ${need ? "required" : ""} value="${Number(saved[name]) || ""}"></label>`;
document.querySelector('[data-view="cart"]').insertAdjacentHTML("afterend", `<button id="openTry">试衣间</button>`);
document.body.insertAdjacentHTML("beforeend", `<dialog id="tryon">
  <h3>试衣间（模拟效果）</h3>
  <select id="wear" aria-label="选择衣服">${Object.entries(WEAR).map(([n, k]) => `<option value="${k}">${n}</option>`).join("")}</select>
  <p>颜色 <input id="color" type="color" value="#3b6fd8" style="width:60px;padding:2px;height:36px;vertical-align:middle"></p>
  <h4>用身材数据</h4>
  <form id="bodyForm" style="display:grid;grid-template-columns:1fr 1fr;gap:0 10px">
    ${field("height", "身高 cm *", 120, 220, 1)}${field("weight", "体重 kg *", 30, 200, 1)}
    ${field("chest", "胸围 cm", 60, 160)}${field("waist", "腰围 cm", 45, 160)}${field("hip", "臀围 cm", 60, 170)}
    <button class="primary" style="align-self:end;margin:10px 0">生成效果</button></form>
  <div id="result"></div>
  <h4>用照片</h4>
  <p class="muted">选一张正面全身照。照片只在本机显示，不上传。拖动衣服对准身体。</p>
  <input id="file" type="file" accept="image/*" aria-label="选择照片">
  <div id="stage" hidden>
    <div style="position:relative;overflow:hidden;margin:10px 0"><img id="photo" alt="你的照片" style="width:100%;display:block">
      <div id="overlay" style="position:absolute;touch-action:none"></div></div>
    <label>宽度<input id="ow" type="range" min="15" max="130" value="60"></label>
    <label>长度<input id="oh" type="range" min="15" max="130" value="62"></label></div>
  <p><button class="close">关闭</button></p></dialog>`);

$("#openTry").addEventListener("click", () => $("#tryon").showModal());
$("#bodyForm").addEventListener("submit", e => { e.preventDefault(); drawBody(); });
const redraw = () => { drawPhoto(); if ($("#result").innerHTML) drawBody(); };
$("#wear").addEventListener("change", e => { kind = e.target.value; redraw(); });
$("#color").addEventListener("input", e => { color = e.target.value; redraw(); });
$("#file").addEventListener("change", e => {
  const file = e.target.files[0];
  if (!file) return;
  URL.revokeObjectURL(photo);
  photo = URL.createObjectURL(file);
  drawPhoto();
});
for (const [id, key] of [["#ow", "w"], ["#oh", "h"]]) $(id).addEventListener("input", e => { pos[key] = +e.target.value; place(); });
let drag = null;
$("#overlay").addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, ox: pos.x, oy: pos.y }; $("#overlay").setPointerCapture(e.pointerId); });
$("#overlay").addEventListener("pointermove", e => {
  if (!drag) return;
  const box = $("#overlay").parentElement.getBoundingClientRect();
  pos.x = drag.ox + (e.clientX - drag.x) / box.width * 100;
  pos.y = drag.oy + (e.clientY - drag.y) / box.height * 100;
  place();
});
for (const t of ["pointerup", "pointercancel"]) $("#overlay").addEventListener(t, () => (drag = null));
