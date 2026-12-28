// Biểu đồ vẽ bằng SVG, không cần thư viện ngoài.
import { t } from "./i18n.js";
import { daysBetween, h, money, nt } from "./ui.js";

const s = (tag, attrs = {}, ...kids) => h(tag, { svg: true, ...attrs }, ...kids);

/** Lịch sử giá dạng bậc thang, kèm đường giá sàn. Bảng số liệu nằm ngay bên dưới biểu đồ. */
export function priceChart(history, floor) {
  if (history.length < 2) return null;
  const W = 460, H = 170, left = 8, right = 62, top = 22, bottom = 24;
  const first = history[0].changed_at;
  const span = Math.max(1, daysBetween(first, history.at(-1).changed_at));
  const prices = history.map((e) => e.new_price);
  const low = Math.min(floor, ...prices), high = Math.max(...prices);
  const min = low - (high - low || high) * 0.12;
  const x = (e) => left + (W - left - right) * daysBetween(first, e.changed_at) / span;
  const y = (v) => top + (H - top - bottom) * (1 - (v - min) / (high - min || 1));
  let path = `M${x(history[0])},${y(prices[0])}`;
  history.slice(1).forEach((e) => { path += `H${x(e)}V${y(e.new_price)}`; });
  const last = history.at(-1);
  const tip = h("div", { class: "tip", hidden: true });
  const cursor = s("circle", { r: 5, fill: "#0e6b50", stroke: "#fff", "stroke-width": 2, visibility: "hidden" });
  const nearFloor = Math.abs(y(floor) - y(last.new_price)) < 16;
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": t("Giá từ {first} tới {last}, giá sàn {floor}", { first: nt(prices[0]), last: nt(last.new_price), floor: nt(floor) }) },
    s("line", { x1: left, x2: W - right, y1: y(floor), y2: y(floor), stroke: "#55645d", "stroke-width": 1.5, "stroke-dasharray": "6 4" }),
    s("text", { x: left, y: y(floor) + 15, fill: "#55645d" }, t("Giá sàn {price}", { price: money(floor) })),
    s("path", { d: path, fill: "none", stroke: "#0e6b50", "stroke-width": 2, "stroke-linejoin": "round" }),
    s("text", { x: left, y: y(prices[0]) - 8, fill: "#17231e" }, money(prices[0])),
    s("circle", { cx: x(last), cy: y(last.new_price), r: 4.5, fill: "#0e6b50", stroke: "#fff", "stroke-width": 2 }),
    s("text", { x: x(last) + 9, y: y(last.new_price) + (nearFloor ? -4 : 4), fill: "#17231e" }, money(last.new_price)),
    s("text", { x: left, y: H - 4, fill: "#55645d" }, first),
    s("text", { x: W - right, y: H - 4, fill: "#55645d", "text-anchor": "end" }, last.changed_at), cursor);
  const box = h("div", { class: "chart" }, svg, tip);
  box.addEventListener("pointermove", (event) => {
    const r = svg.getBoundingClientRect();
    const px = (event.clientX - r.left) * W / r.width;
    const e = history.reduce((a, b) => (Math.abs(x(b) - px) <= Math.abs(x(a) - px) ? b : a));
    cursor.setAttribute("cx", x(e));
    cursor.setAttribute("cy", y(e.new_price));
    cursor.setAttribute("visibility", "visible");
    tip.hidden = false;
    tip.textContent = `${e.changed_at}: ${nt(e.new_price)}`;
    tip.style.left = `${Math.min(80, Math.max(20, x(e) / W * 100))}%`;
    tip.style.top = `${y(e.new_price) / H * 100}%`;
  });
  box.addEventListener("pointerleave", () => { tip.hidden = true; cursor.setAttribute("visibility", "hidden"); });
  return box;
}
