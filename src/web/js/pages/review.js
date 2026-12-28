// Trang Rà soát giá: xem trước ở một ngày bất kỳ rồi mới ghi.
import { get, post } from "../api.js";
import { t, tr } from "../i18n.js";
import { codeLabel, day, decimal, field, h, head, money, run, table, toast } from "../ui.js";
import { moveOut } from "./today.js";

export async function reviewPage(app, params, overview) {
  const date = params.date || overview.today;
  const r = await get("review", { date });
  const input = h("input", { type: "date", name: "review-date", value: date, onchange: () => { if (input.value) app.go("review", { date: input.value }); } });
  const apply = h("button", {
    class: "primary", disabled: !r.changes.length,
    onclick: (e) => run(e.target, async () => {
      const done = await post("review", { date });
      toast(summary(done.changes));
      app.reload();
    }),
  }, r.changes.length ? t("Áp dụng cho {n} món", { n: r.changes.length }) : t("Không có gì để áp dụng"));
  return [head(t("Rà soát giá"), t("Món nào đăng đủ {n} ngày mà chưa bán được thì hạ một bậc 10%, dừng ở giá sàn. Mỗi lần chỉ hạ một bậc để người mua kịp thấy mức giá ở giữa.", { n: r.cycle })),
    h("div", { class: "split" }, h("section", { class: "stack" },
      h("div", { class: "row", style: "align-items:end" }, h("div", { style: "width:12rem" }, field(t("Ngày rà soát"), input)), apply),
      date > overview.today && h("p", { class: "notice" }, t("Đang giả lập ngày {date}. Nếu áp dụng, giá mới được ghi thật vào kho.", { date: day(date) })),
      r.changes.length ? changes(app, r.changes) : h("p", { class: "panel" }, t("Ngày {date} không có món nào đến hạn.", { date: day(date) }), t(" "),
        overview.next_review && date < overview.next_review && h("button", { class: "link", onclick: () => app.go("review", { date: overview.next_review }) }, t("Xem trước ngày {date}", { date: day(overview.next_review) })))),
    h("div", { class: "stack" }, moveOut(app, overview), learned(app, r.factors)))];
}

function summary(list) {
  const n = (rule) => list.filter((c) => c.rule === rule).length;
  return t("Đã rà soát {n} món: hạ giá {lower}, chuyển sang tặng {give}, giữ giá {keep}", { n: list.length, lower: n("L4"), give: n("L5"), keep: n("L6") });
}

function changes(app, list) {
  const label = { L4: "Hạ giá", L5: "Chuyển sang tặng", L6: "Giữ giá, bạn quyết định" };
  return table(["Mã nhãn", "Món đồ", "Quyết định", "Giá (NT$)"].map((title) => t(title)), list.map((c) => [
    codeLabel(c.code), h("button", { class: "link name user-text", onclick: () => run(null, () => app.open(c.code)) }, c.name),
    [h("span", {}, t(label[c.rule])), h("span", { class: "desc" }, tr(c.reason))],
    c.old === c.new ? h("span", { class: "price" }, money(c.new)) : [h("span", { class: "was" }, money(c.old)), h("span", { class: "price cut" }, money(c.new))],
  ]), [3]);
}

export function learned(app, factors) {
  const [low, high] = app.info.factor_range;
  const at = (v) => `${(Math.min(high, Math.max(low, v)) - low) / (high - low) * 100}%`;
  return h("section", { class: "panel" }, h("h2", {}, t("Hệ số thị trường")),
    h("p", { class: "muted small", style: "margin:.3rem 0 .9rem" }, t("Học từ giá bán thật, cần ít nhất {n} món đã bán trong nhóm. Chỉ áp dụng cho món nhập sau này. Thang bên dưới từ {low} đến {high}, vạch đứt là {one}.", {
      n: app.info.factor_min_sales, low: decimal(low, 1), high: decimal(high, 1), one: decimal(1) })),
    h("dl", { class: "facts" }, factors.map((f) => h("div", { style: "align-items:center" }, h("dt", { style: "width:6rem" }, tr(f.category)),
      h("div", { class: "scale", style: "flex:1;min-width:5rem", "aria-hidden": "true" },
        h("span", { class: "one", style: `left:${at(1)}` }), h("span", { class: `dot${f.learned ? "" : " idle"}`, style: `left:${at(f.value)}` })),
      h("dd", { style: "min-width:7.2rem" }, h("span", { class: "fig" }, decimal(f.value)), " ", h("span", { class: "muted small", style: "font-weight:400" }, t("{n} món bán", { n: f.sales })))))));
}
