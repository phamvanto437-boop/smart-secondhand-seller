// Trang Kế hoạch bán: chọn món trong số giờ có hạn, so tham lam với vét cạn.
import { get } from "../api.js";
import { t, tr } from "../i18n.js";
import { codeLabel, decimal, h, head, money, nt, run, table, years } from "../ui.js";

export async function planPage(app, params) {
  const hours = params.hours || "4";
  const exact = params.exact !== "0";
  const r = await get("plan", { hours, exact: exact ? "1" : "0" });
  const go = (next) => app.go("plan", { hours, exact: exact ? "1" : "0", ...next });
  const show = (value) => (Number.isFinite(Number(value)) ? years(Number(value)) : value);
  const box = h("input", { inputmode: "decimal", value: show(hours), "aria-label": t("Số giờ"), onchange: () => go({ hours: box.value.replace(",", ".") }) });
  const slide = h("input", { type: "range", min: "0.5", max: "24", step: "0.5", value: hours, "aria-label": t("Kéo để chọn số giờ"),
    oninput: () => { box.value = show(slide.value); }, onchange: () => go({ hours: slide.value }) });
  const top = [head(t("Kế hoạch bán"), t("Bạn còn bao nhiêu giờ để chụp ảnh, trả lời người mua và giao hàng? Hệ thống chọn những món đáng bán nhất trong số giờ đó.")),
    h("div", { class: "panel form", style: "margin-bottom:1.8rem" }, h("div", { class: "hours" }, slide, h("div", { class: "row", style: "flex-wrap:nowrap" }, box, h("span", { style: "white-space:nowrap" }, t("giờ")))),
      h("label", { class: "check" }, h("input", { type: "checkbox", checked: exact, onchange: (e) => go({ exact: e.target.checked ? "1" : "0" }) }),
        t("So với phương án tốt nhất (vét cạn, tối đa {n} món)", { n: app.info.exact_max })))];
  if (!r.candidates) return [top, h("p", { class: "panel" }, t("Chưa có món nào đang bán để lập kế hoạch."))];
  const g = new Set(r.greedy.jobs.map((j) => j.code)), e = new Set((r.exact?.jobs || []).map((j) => j.code));
  return [top, h("div", { class: "stack", style: "gap:2.2rem" },
    r.exact && h("p", { class: "notice" }, r.exact.money === r.greedy.money
      ? t("Cách tham lam đã ra đúng phương án tốt nhất.")
      : t("Vét cạn thu thêm {price}, tức {percent}%.", { price: nt(r.exact.money - r.greedy.money), percent: decimal((r.exact.money / r.greedy.money - 1) * 100, 1) }),
    t(" "), t("Vét cạn đã xét {n} trạng thái, cây đầy đủ có {all}.", { n: money(r.exact.steps), all: money(r.full_tree) })),
    r.exact_skipped && h("p", { class: "notice" }, t("Không chạy vét cạn: {reason}.", { reason: tr(r.exact_skipped) })),
    section(app, t("Tham lam"), t("Lấy lần lượt món nhiều tiền trên mỗi phút nhất."), r.greedy, r.limit, r.exact ? e : null),
    r.exact && section(app, t("Vét cạn"), t("Thử mọi cách chọn, bỏ sớm những nhánh chắc chắn kém hơn."), r.exact, r.limit, g),
    r.exact && h("div", { class: "legend" }, h("span", {}, h("i", { style: "background:var(--brand)" }), t("có ở cả hai cách")),
      h("span", {}, h("i", { style: "background:var(--sticker)" }), t("chỉ có ở cách này"))))];
}

function section(app, title, text, plan, limit, other) {
  const only = (j) => other && !other.has(j.code);
  return h("section", {}, h("h2", {}, title), h("p", { class: "muted" }, text),
    h("p", { class: "plan-sum", style: "margin-top:.6rem" }, h("span", { class: "fig" }, nt(plan.money)),
      h("span", {}, t("{n} món, dùng {used} trong {limit} phút", { n: plan.jobs.length, used: plan.minutes, limit }))),
    h("div", { class: "strip", "aria-hidden": "true" }, plan.jobs.map((j) => h("span", { class: only(j) ? "only" : null, style: `flex:0 0 calc(${j.minutes / limit * 100}% - 2px)`,
      title: t("{code} {name}: {price}, {n} phút", { code: j.code, name: j.name, price: nt(j.money), n: j.minutes }) }, j.minutes / limit > 0.055 ? j.code : ""))),
    h("div", { style: "margin-top:.8rem" }, plan.jobs.length ? table(["Thứ tự", "Mã nhãn", "Món đồ", "Thu về (NT$)", "Phút", "Tiền mỗi phút"].map((name) => t(name)), plan.jobs.map((j, i) => [
      String(i + 1), codeLabel(j.code), [h("button", { class: "link name user-text", onclick: () => run(null, () => app.open(j.code)) }, j.name), only(j) && h("span", { class: "muted small" }, ` (${t("chỉ có ở cách này")})`)],
      h("span", { class: "price" }, money(j.money)), String(j.minutes), decimal(j.money / j.minutes, 1)]), [3, 4, 5])
      : h("p", { class: "panel" }, t("Không có món nào bán kịp trong thời gian này."))));
}
