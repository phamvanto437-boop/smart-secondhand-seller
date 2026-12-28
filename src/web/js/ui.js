// Các mảnh giao diện dùng chung.
import { language, t } from "./i18n.js";

const STATUS = { 1: "đang bán", 2: "chờ tặng", 3: "chờ tái chế", 4: "đã xong" };
const ADVICE = { 1: "Nên bán", 2: "Nên tặng", 3: "Nên tái chế", 4: "Đã xong" };
export const statusName = (status) => t(STATUS[status]);
export const advice = (status) => t(ADVICE[status]);

/** Tạo phần tử. Chữ luôn đi qua textContent nên tên món không thể chèn mã HTML. */
export function h(tag, attrs = {}, ...children) {
  const el = tag === "svg" || attrs.svg
    ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value == null || value === false || key === "svg") continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key === "value" || key === "checked" || key === "disabled") el[key] = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat(3)) {
    if (child != null && child !== false) el.append(child);
  }
  return el;
}

// Tiếng Việt viết 1.370 và 0,75; tiếng Trung và tiếng Anh viết 1,370 và 0.75.
const vi = () => language() === "vi";
export const money = (n) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, vi() ? "." : ",");
export const nt = (n) => (vi() ? `${money(n)} NT$` : `NT$${money(n)}`);
const point = (text) => (vi() ? text.replace(".", ",") : text);
export const decimal = (n, digits = 2) => point(n.toFixed(digits));
export const years = (n) => point(String(Math.round(n * 100) / 100));
const MONTHS = "January February March April May June July August September October November December".split(" ");
/** Ngày viết trong câu, ví dụ "2027年1月4日". Trong bảng thì giữ nguyên dạng 2027-01-04. */
export function day(iso) {
  if (!iso) return "";
  const [y, m, d] = iso.split("-").map(Number);
  if (vi()) return `${d} tháng ${m}, ${y}`;
  return language() === "en" ? `${d} ${MONTHS[m - 1]} ${y}` : `${y}年${m}月${d}日`;
}
export function addDays(iso, n) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
}
export const daysBetween = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 86400000);

export const codeLabel = (code) => h("span", { class: "code" }, code);
export const state = (status) => h("span", { class: `state s${status}` }, statusName(status));
export const head = (title, text) => h("div", { class: "head" }, h("h1", {}, title), text && h("p", {}, text));

/** Giá đang bán; nền vàng nghĩa là đã hạ so với lúc mới nhập. */
export function price(item) {
  const cut = item.first_price != null && item.current_price < item.first_price;
  return [cut && h("span", { class: "was" }, money(item.first_price)),
    h("span", { class: cut ? "price cut" : "price" }, money(item.current_price))];
}

export function field(label, control, hint) {
  return h("label", { class: "field" }, h("span", {}, label), control, hint && h("small", {}, hint));
}

export function select(options, value, attrs = {}) {
  const el = h("select", attrs, options.map(([v, text]) => h("option", { value: v }, text)));
  el.value = value;
  return el;
}

export function table(headers, rows, numeric = []) {
  return h("div", { class: "table-wrap" }, h("table", {},
    h("thead", {}, h("tr", {}, headers.map((t, i) => h("th", { class: numeric.includes(i) ? "num" : null, scope: "col" }, t)))),
    h("tbody", {}, rows.map((r) => (r instanceof Node ? r
      : h("tr", {}, r.map((c, i) => h("td", { class: numeric.includes(i) ? "num" : null }, c))))))));
}

let toastTimer;
export function toast(text, bad = false) {
  const host = document.getElementById("toast");
  host.replaceChildren(h("div", { class: bad ? "bad" : null }, text));
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => host.replaceChildren(), bad ? 9000 : 5000);
}

/** Chạy một việc khi bấm nút: khóa nút trong lúc chạy và báo lỗi nếu có. */
export async function run(button, work) {
  if (button) button.disabled = true;
  try {
    return await work();
  } catch (error) {
    toast(error.message, true);
    return undefined;
  } finally {
    if (button) button.disabled = false;
  }
}

/** Hộp thoại có biểu mẫu; trả về true khi đã làm xong, false khi đóng. */
export function ask({ title, body, submit, work }) {
  return new Promise((resolve) => {
    const error = h("p", { class: "error", role: "alert" });
    const ok = h("button", { class: "primary", type: "submit" }, submit);
    let finished = false;
    const dialog = h("dialog", { "aria-label": title }, h("form", {
      novalidate: true,
      onsubmit: async (event) => {
        event.preventDefault();
        ok.disabled = true;
        error.textContent = "";
        try {
          await work(new FormData(event.target));
          finished = true;
          dialog.close();
        } catch (problem) {
          error.textContent = problem.message;
        } finally {
          ok.disabled = false;
        }
      },
    }, h("h2", {}, title), body, error,
    h("div", { class: "row" }, h("button", { type: "button", onclick: () => dialog.close() }, t("Hủy")), ok)));
    dialog.addEventListener("close", () => { dialog.remove(); resolve(finished); });
    document.body.append(dialog);
    dialog.showModal();
  });
}
