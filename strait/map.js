"use strict";
// 公告文字來自外部，一律用 textContent 放進畫面，不當 HTML 解讀。
const items = JSON.parse(document.getElementById("data").textContent);
// 公開版沒有航行警告，連圖層開關都不要出現
const hasWarnings = document.getElementById("data").dataset.warnings === "1";
const COLORS = hasWarnings ? { "演訓射擊": "#d1495b", "火箭／太空殘骸": "#7b4fc9" } : {};

const positions = JSON.parse(document.getElementById("positions").textContent);
const map = L.map("map", { preferCanvas: true }).setView([24.5, 121], 6);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 12,
  referrerPolicy: "origin",
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);

const layers = {};
for (const kind of Object.keys(COLORS)) layers[kind] = L.layerGroup().addTo(map);
const GROUPS = {
  "中國軍機與軍艦公務船（軌跡）": "#e8590c",
  "其他外國軍機與軍艦公務船（軌跡）": "#1c7ed6",
  "民用船舶（最近一次）": "#2b8a3e",
  "民用航空（最近一次）": "#868e96",
};
for (const name of Object.keys(GROUPS)) layers[name] = L.layerGroup();
layers["中國軍機與軍艦公務船（軌跡）"].addTo(map);
layers["其他外國軍機與軍艦公務船（軌跡）"].addTo(map);
const gps = JSON.parse(document.getElementById("gps").textContent);
layers["GPS 干擾（推測）"] = L.layerGroup().addTo(map);

// 資料晚一天：顯示所選日期當天或之前兩天內最新的一份
function drawGps(day) {
  const usable = gps.map((c) => toDay(c.day)).filter((d) => d <= day && d >= day - 2);
  if (!usable.length) return;
  const latest = Math.max(...usable);
  for (const c of gps) {
    if (toDay(c.day) !== latest) continue;
    const color = c.level === "高" ? "#d03b3b" : "#e0a100";
    L.polygon(c.edge, { stroke: false, fillColor: color, fillOpacity: 0.35 })
      .bindPopup(() => label([`GPS 干擾（推測）：${c.level}`, `資料日期 ${c.day}（UTC）`,
        `導航精度不良 ${c.bad} 架／共 ${c.total} 架`, "來源 gpsjam.org"]))
      .addTo(layers["GPS 干擾（推測）"]);
  }
}

const gfw = JSON.parse(document.getElementById("gfw").textContent);
const RADAR = "沒報身分的船（推測）";
const GAPS = "突然沒訊號的船";
layers[RADAR] = L.layerGroup().addTo(map);
layers[GAPS] = L.layerGroup().addTo(map);

// 衛星幾天才經過一次，且資料晚幾天：顯示所選日期往前 10 天內的偵測
function drawGfw(day) {
  for (const s of gfw.sar) {
    const at = toDay(s.day);
    if (at > day || at < day - 9) continue;
    L.circleMarker([s.lat, s.lon], { color: "#0ca678", radius: 3, weight: 1, fillOpacity: 0.7 })
      .bindPopup(() => label(["沒報身分的船（推測）", `衛星在 ${s.day} 看到`,
        `${s.n} 個（約 10 公里格）`, "Powered by Global Fishing Watch"]))
      .addTo(layers[RADAR]);
  }
  for (const g of gfw.gaps) {
    if (day < toDay(g.start) || day > toDay(g.end)) continue;
    L.circleMarker([g.lat, g.lon], { color: "#343a40", radius: 5, weight: 2, fillOpacity: 0.6 })
      .bindPopup(() => label([`突然沒訊號的船：${g.name}（${g.flag || "旗籍不明"}）`,
        `${g.start} 至 ${g.end}`, "Powered by Global Fishing Watch"]))
      .addTo(layers[GAPS]);
  }
}

L.control.layers(null, layers, { collapsed: window.innerWidth < 700 }).addTo(map);
if (window.innerWidth < 700) document.getElementById("legend").open = false;

const SHAPES = {
  air: "M12 2l2 7 8 5v2l-8-2.500-.5 5 2.500 2v1.500L12 21l-4 1v-1.500l2.500-2-.5-5-8 2.500v-2l8-5z",
  sea: "M12 2l5 7v11l-5 2-5-2V9z",
};
// 圖示內容全是本程式的固定字串與數字，不含任何外部文字
function symbol(type, color, course) {
  const turn = Number.isFinite(course) ? course : 0;
  return L.divIcon({
    className: "mark",
    iconSize: [24, 24],
    html: `<svg class="sym" viewBox="0 0 24 24" style="transform:rotate(${turn}deg)">` +
      `<path d="${SHAPES[type]}" fill="${color}" stroke="#fff" stroke-width="1.400"/></svg>`,
  });
}

function label(lines) {
  const box = document.createElement("div");
  for (const line of lines) box.appendChild(document.createElement("div")).textContent = line;
  return box;
}

// 先畫民用、後畫軍方與公務，後者才不會被蓋住點不到。
// 附上這筆資料的來源連結與抓取時間
function sourced(box, item) {
  box.appendChild(document.createElement("div")).textContent = `抓取時間 ${item.fetched || "不明"}`;
  if (/^https:\/\//.test(item.source)) {
    const link = box.appendChild(document.createElement("a"));
    link.href = item.source;
    link.target = "_blank";
    link.rel = "noreferrer";
    link.textContent = `資料來源（${new URL(item.source).hostname}）`;
  }
  return box;
}

function drawCivil(day) {
  if (!all.checked && day !== today) return;
  for (const p of positions.latest) {
    const name = p.type === "air" ? "民用航空（最近一次）" : "民用船舶（最近一次）";
    L.circleMarker([p.lat, p.lon], { color: GROUPS[name], radius: 2, weight: 1 })
      .bindPopup(() => sourced(label([p.name, p.category, `觀測時間 ${p.time}`]), p)).addTo(layers[name]);
  }
}

function drawPositions(day) {
  drawCivil(day);
  for (const track of positions.tracks) {
    if (!all.checked && toDay(track.day) !== day) continue;
    const name = track.category.startsWith("中國")
      ? "中國軍機與軍艦公務船（軌跡）" : "其他外國軍機與軍艦公務船（軌跡）";
    const color = GROUPS[name];
    const points = track.points.map((p) => [p[0], p[1]]);
    const last = track.points[track.points.length - 1];
    const text = () => sourced(label([`${track.name}（${track.type === "air" ? "飛機" : "船舶"}）`,
      `分類（推測）：${track.category}`, `位置（觀測）：${track.day} ${last[2]}`]), track);
    if (points.length > 1) L.polyline(points, { color, weight: 2 }).bindPopup(text()).addTo(layers[name]);
    L.marker(points[points.length - 1], { icon: symbol(track.type, color, track.course) })
      .bindPopup(text()).addTo(layers[name]);
  }
}

function popup(item) {
  const box = document.createElement("div");
  const add = (tag, text) => {
    const node = document.createElement(tag);
    node.textContent = text;
    box.appendChild(node);
    return node;
  };
  add("b", item.activity || item.kind);
  add("div", `哪一國：${item.country || "公告沒寫"}`);
  add("div", `位置：${item.place || "見地圖"}`);
  add("div", `${item.start} 至 ${item.end || "另行通知"}（台北日期）`);
  if (item.hours) add("div", `${item.hours}（台灣時間）`);
  add("div", "發布：日本海上保安廳");
  add("pre", item.text);
  const link = add("a", "原始公告");
  if (item.url.startsWith("https://")) link.href = item.url;
  link.target = "_blank";
  link.rel = "noopener";
  add("div", `抓取於 ${item.fetched}`);
  return box;
}

function draw(shape, color) {
  const style = { color, weight: 2, fillOpacity: 0.18 };
  if (color === COLORS["火箭／太空殘骸"]) style.dashArray = "6 4";
  if (shape.type === "polygon") return L.polygon(shape.points, style);
  if (shape.type === "line") return L.polyline(shape.points, style);
  if (shape.type === "circle") return L.circle(shape.points[0], { ...style, radius: shape.radius });
  return L.circleMarker(shape.points[0], { ...style, radius: 6 });
}

const DAY = 86400000;
const toDay = (text) => Math.round(Date.parse(text + "T00:00:00Z") / DAY);
const toText = (day) => new Date(day * DAY).toISOString().slice(0, 10);
const today = toDay(new Date(Date.now() + 8 * 3600000).toISOString().slice(0, 10));

const slider = document.getElementById("day");
const all = document.getElementById("all");
slider.min = Math.min(today, ...items.map((i) => toDay(i.start)), ...positions.tracks.map((t) => toDay(t.day)));
slider.max = Math.max(today, ...items.map((i) => toDay(i.end || i.start)));
slider.value = today;

function show() {
  const day = Number(slider.value);
  Object.values(layers).forEach((layer) => layer.clearLayers());
  let count = 0;
  for (const item of items) {
    const active = toDay(item.start) <= day && (item.end === null || day <= toDay(item.end));
    if (!all.checked && !active) continue;
    count += 1;
    for (const shape of item.shapes) {
      draw(shape, COLORS[item.kind]).bindPopup(popup(item), { maxWidth: 420 }).addTo(layers[item.kind]);
    }
  }
  document.getElementById("label").textContent = all.checked ? "全部期間" : toText(day);
  document.getElementById("count").hidden = !hasWarnings;
  document.getElementById("count").textContent = items.length
    ? `航行警告顯示 ${count} 則（資料庫共 ${items.length} 則）`
    : "尚無航行警告。";
  drawGps(day);
  drawGfw(day);
  drawPositions(day);
}

let timer = null;
const play = document.getElementById("play");
function stop() {
  clearInterval(timer);
  timer = null;
  play.textContent = "▶ 回放";
}
play.addEventListener("click", () => {
  if (timer) return stop();
  all.checked = false;
  if (Number(slider.value) >= Number(slider.max)) slider.value = slider.min;
  play.textContent = "⏸ 暫停";
  timer = setInterval(() => {
    if (Number(slider.value) >= Number(slider.max)) return stop();
    slider.value = Number(slider.value) + 1;
    show();
  }, 500);
});
map.on("overlayadd", () => show());
slider.addEventListener("input", () => { all.checked = false; show(); });
all.addEventListener("change", show);
show();
