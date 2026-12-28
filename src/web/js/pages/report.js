// Trang Báo cáo: tiền thu theo nhóm hàng và hệ số thị trường.
import { get } from "../api.js";
import { t, tr } from "../i18n.js";
import { decimal, h, head, money, nt, table } from "../ui.js";
import { learned } from "./review.js";

export async function reportPage(app) {
  const r = await get("report");
  if (!r.rows.length) {
    return [head(t("Báo cáo")), h("div", { class: "panel empty" }, h("h2", {}, t("Chưa có số liệu")),
      h("p", { class: "muted" }, t("Nhập món và ghi món đã bán, báo cáo sẽ tự có.")), h("a", { class: "button primary", href: "#/add" }, t("Nhập món")))];
  }
  const top = Math.max(...r.rows.map((x) => x.income), 1);
  return [head(t("Đã thu {price}", { price: nt(r.income) }), t("Đã bán {sold} món, đã tặng {given} món, đã tái chế {recycled} món. Còn {selling} món đang bán, {donate} món chờ tặng, {recycle} món chờ tái chế.", {
    sold: r.sold, given: r.given, recycled: r.recycled, selling: r.counts[1], donate: r.counts[2], recycle: r.counts[3] })),
  h("div", { class: "stack" }, h("section", {}, h("h2", { style: "margin-bottom:.8rem" }, t("Tiền thu theo nhóm hàng")),
    table(["Nhóm hàng", "Tiền thu (NT$)", "Đã bán", "Tổng món", "Giá bán so với giá ban đầu"].map((name) => t(name)), r.rows.map((x) => [tr(x.category),
      h("div", { class: "bar", title: `${tr(x.category)}: ${nt(x.income)}` }, h("i", { style: `width:${x.income / top * 100}%` }), h("span", { class: "fig num" }, money(x.income))),
      String(x.sold_items), String(x.total_items), x.sold_ratio == null ? h("span", { class: "muted" }, t("chưa bán")) : decimal(x.sold_ratio)]), [2, 3, 4])),
  learned(app, r.factors))];
}
