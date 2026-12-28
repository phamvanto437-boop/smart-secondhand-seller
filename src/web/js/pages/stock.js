// Trang Kho đồ: tìm ba thứ tiếng, lọc theo giá, nhóm hàng, trạng thái và sắp xếp.
import { get } from "../api.js";
import { t, tr } from "../i18n.js";
import { codeLabel, decimal, field, h, head, price, run, select, state } from "../ui.js";

export async function stockPage(app, params) {
  const data = await get("items", params);
  const set = (key) => (event) => {
    const next = { ...params, [key]: event.target.value };
    for (const k of Object.keys(next)) if (next[k] === "") delete next[k];
    app.go("stock", next);
  };
  const number = (key, hint) => h("input", { inputmode: "numeric", value: params[key] || "", placeholder: hint, onchange: set(key) });
  return [head(params.q ? t("Tìm “{keyword}”", { keyword: params.q }) : t("Kho đồ")),
    h("div", { class: "filters" },
      field(t("Trạng thái"), select([["", t("Mọi trạng thái")], ["1", t("Đang bán")], ["2", t("Chờ tặng")], ["3", t("Chờ tái chế")], ["4", t("Đã xong")]], params.status || "", { onchange: set("status") })),
      field(t("Nhóm hàng"), select([["", t("Mọi nhóm")], ...app.info.categories.map((c) => [c.prefix, tr(c.name)])], params.cat || "", { onchange: set("cat") })),
      field(t("Giá từ (NT$)"), number("min", "0")), field(t("Giá đến (NT$)"), number("max", t("không giới hạn"))),
      field(t("Sắp xếp"), select([["", params.q ? t("Khớp nhất trước") : t("Nhập trước xếp trước")], ["price", t("Rẻ nhất trước")]], params.sort || "", { onchange: set("sort") }))),
    summary(app, params, data),
    data.items.length > 0 && list(app, data.items)];
}

function summary(app, params, data) {
  const s = data.search;
  const names = (list) => h("span", { class: "user-text" }, list.join(t(", ")));
  const clear = Object.keys(params).length > 0 && h("button", { class: "link", onclick: () => app.go("stock") }, t("Bỏ lọc, xem cả kho"));
  if (!data.items.length) {
    return h("div", { class: "panel empty" }, h("h2", {}, data.total ? t("Không tìm thấy món nào") : t("Kho chưa có món nào")),
      s ? h("p", { class: "muted" }, t("Đã tìm cả: "), names([params.q, ...s.expansions]), t(". Thử từ ngắn hơn hoặc bỏ bớt điều kiện lọc."))
        : h("p", { class: "muted" }, data.total ? t("Không có món nào khớp điều kiện lọc.") : t("Bắt đầu bằng cách nhập món hoặc nạp dữ liệu mẫu ở trang Nhập món.")),
      clear || h("a", { class: "button primary", href: "#/add" }, t("Nhập món")));
  }
  return h("div", { class: "found" }, h("p", {}, h("strong", {}, t("{n} món", { n: data.count })),
    data.count > data.items.length && t(", đang hiện {n} món đầu", { n: data.items.length }),
    s && s.expansions.length > 0 && [t(", tìm cả: "), names(s.expansions)],
    s && h("span", { class: "muted" }, ` (${decimal(s.millis)} ms)`), " ", clear),
  s?.folded && h("p", { class: "muted" }, t("Không có món khớp đúng dấu, đây là kết quả khi bỏ dấu.")),
  s?.rebuilt && h("p", { class: "muted" }, t("Vừa lập lại chỉ mục: {reason}.", { reason: tr(s.rebuilt) })));
}

function list(app, items) {
  const open = (code) => run(null, () => app.open(code));
  return h("div", { class: "table-wrap" }, h("table", {},
    h("thead", {}, h("tr", {}, ["Mã nhãn", "Món đồ", "Nhóm hàng", "Tình trạng"].map((title) => h("th", { scope: "col" }, t(title))),
      h("th", { scope: "col", class: "num" }, t("Giá (NT$)")), h("th", { scope: "col" }, t("Trạng thái")), h("th", { scope: "col" }, t("Rà soát")))),
    h("tbody", {}, items.map((i) => h("tr", { class: "open", onclick: (e) => { if (!e.target.closest("button")) open(i.code); } },
      h("td", {}, codeLabel(i.code)),
      h("td", { class: "user-text" }, h("button", { class: "link name", onclick: () => open(i.code) }, i.name), i.description && h("span", { class: "desc" }, i.description)),
      h("td", {}, tr(i.category)), h("td", {}, i.usable ? tr(i.condition) : t("{condition}, hỏng", { condition: tr(i.condition) })),
      h("td", { class: "num" }, price(i)), h("td", {}, state(i.status)), h("td", { class: "muted", style: "white-space:nowrap" }, i.next_review || ""))))));
}
