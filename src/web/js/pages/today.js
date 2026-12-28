// Trang Hôm nay: việc cần làm, tình hình kho và hạn dọn nhà.
import { post } from "../api.js";
import { finish } from "../drawer.js";
import { parts, t } from "../i18n.js";
import { addDays, codeLabel, day, daysBetween, h, head, nt, run, toast } from "../ui.js";

export function todayPage(app, _params, o) {
  const total = Object.values(o.counts).reduce((a, b) => a + b, 0);
  if (!total) return welcome(app);
  return [head(t("Hôm nay, {date}", { date: day(o.today) })),
    h("div", { class: "split" }, todo(app, o), h("div", { class: "stack" }, facts(o), moveOut(app, o)))];
}

export function sampleButtons(app) {
  const load = (which, text) => h("button", {
    onclick: (e) => run(e.target, async () => {
      const r = await post("import-sample", { which });
      toast(t("Đã nhập {n} món", { n: r.items.length }));
      app.go("stock");
    }),
  }, text);
  return [load("sample", t("Nạp 12 món mẫu của đặc tả")), load("demo", t("Nạp kho demo 127 món"))];
}

function welcome(app) {
  return h("div", { class: "panel empty" }, h("h1", {}, t("Kho chưa có món nào")),
    h("p", { style: "max-width:62ch" }, t("Nhập món đầu tiên, hệ thống sẽ cho biết nên bán giá bao nhiêu, hay nên tặng hoặc tái chế, kèm lý do. Muốn xem thử trước thì nạp dữ liệu mẫu.")),
    h("div", { class: "row" }, h("a", { class: "button primary", href: "#/add" }, t("Nhập món đầu tiên")), sampleButtons(app)));
}

function todo(app, o) {
  const waiting = (status) => o.waiting.filter((i) => i.status === status);
  const group = (items, text, button) => items.length > 0 && h("li", {},
    h("span", { class: "n" }, items.length), h("h2", {}, text), h("span"),
    h("ul", { class: "sub" }, items.slice(0, 8).map((item) => h("li", {},
      h("span", {}, codeLabel(item.code), " ", h("button", { class: "link user-text", onclick: () => run(null, () => app.open(item.code)) }, item.name)),
      h("button", { onclick: () => finish(item).then((ok) => ok && app.reload()) }, button))),
    items.length > 8 && h("li", { class: "muted" }, t("và {n} món khác trong Kho đồ", { n: items.length - 8 }))));
  const next = o.next_review && t("Lần rà soát giá kế tiếp là ngày {date}.", { date: day(o.next_review) });
  const count = (status) => ({ n: waiting(status).length });
  const list = [
    o.due.length > 0 && h("li", {}, h("span", { class: "n" }, o.due.length),
      h("div", {}, h("h2", {}, t("món đến hạn rà soát giá", { n: o.due.length })), h("p", { class: "muted" }, t("Đăng đủ lâu mà chưa ai mua, nên hạ giá một bậc."))),
      h("a", { class: "button primary", href: "#/review" }, t("Xem và hạ giá"))),
    group(waiting(2), t("món chờ tặng", count(2)), t("Ghi đã tặng")), group(waiting(3), t("món chờ tái chế", count(3)), t("Ghi đã tái chế")),
  ].filter(Boolean);
  return h("section", {}, h("h2", { style: "margin-bottom:.8rem" }, t("Việc cần làm")),
    list.length ? h("ul", { class: "todo" }, list) : h("p", { class: "panel" }, t("Không còn việc nào."), t(" "), next),
    list.length > 0 && !o.due.length && next && h("p", { class: "muted", style: "margin-top:.9rem" }, next));
}

function facts(o) {
  const items = (n) => t("{n} món", { n });
  return h("section", { class: "panel" }, h("h2", { style: "margin-bottom:.8rem" }, t("Tình hình kho")), h("dl", { class: "facts" }, [
    [t("Đang bán"), items(o.counts[1])], [t("Tổng giá đang bán"), nt(o.selling_value)],
    [t("Đã bán"), items(o.sold)], [t("Tiền đã thu"), nt(o.income)],
    [t("Đã tặng"), items(o.given)], [t("Đã tái chế"), items(o.recycled)],
  ].map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, v)))));
}

export function moveOut(app, o) {
  const input = h("input", { type: "date", value: o.move_out_date || "", "aria-label": t("Ngày dọn nhà"), name: "move-out" });
  const save = (date) => async () => {
    const r = await post("move-out", { date });
    toast(r.move_out_date ? t("Đã đặt hạn dọn nhà {date}, chu kỳ rà soát là {n} ngày", { date: day(r.move_out_date), n: r.cycle }) : t("Đã bỏ hạn dọn nhà"));
    app.reload();
  };
  const { review_days: normal, rush_days: fast, rush_window: window } = app.info;
  return h("section", { class: "panel" }, h("h2", {}, t("Hạn dọn nhà")),
    o.move_out_date ? track(o, normal, fast, window)
      : h("p", { class: "muted", style: "margin:.4rem 0 .9rem" }, t("Đặt ngày chuyển đi để hệ thống hạ giá nhanh hơn: còn dưới {window} ngày thì rà soát mỗi {fast} ngày thay vì {normal} ngày.", { window, fast, normal })),
    h("div", { class: "row", style: "margin-top:.9rem" }, h("div", { style: "flex:1;min-width:9rem" }, input),
      h("button", { onclick: (e) => run(e.target, () => { if (!input.value) throw new Error(t("Hãy chọn ngày trước")); return save(input.value)(); }) }, t("Lưu ngày")),
      o.move_out_date && h("button", { onclick: (e) => run(e.target, save(null)) }, t("Bỏ hạn"))));
}

/** Dải ngày từ hôm nay tới ngày dọn nhà: vàng là giai đoạn gấp, chấm đen là lần rà soát dự kiến. */
function track(o, normal, fast, window) {
  if (o.days_left < 0) return h("p", { class: "notice", style: "margin-top:.7rem" }, t("Hạn {date} đã qua. Hãy đặt ngày mới hoặc bỏ hạn.", { date: day(o.move_out_date) }));
  const total = Math.min(o.days_left, 60);
  let next = o.next_review ? Math.max(0, daysBetween(o.today, o.next_review)) : null;
  const cells = [];
  for (let i = 0; i <= total; i++) {
    const left = o.days_left - i, rush = left < window;
    const mark = i === next && left > 0;
    if (mark) next = i + (rush ? fast : normal);
    cells.push(h("i", { class: `${left === 0 ? "end" : rush ? "rush" : ""}${mark ? " mark" : ""}`, title: t("{date}, còn {n} ngày", { date: day(addDays(o.today, i)), n: left }) }));
  }
  const days = h("strong", { class: "fig", style: "font-size:1.5rem" }, o.days_left);
  return [h("p", { style: "margin-top:.3rem" }, o.rush ? parts("Còn {days} ngày, đang rà soát mỗi {fast} ngày", { days, fast: String(fast) }) : parts("Còn {days} ngày", { days })),
    h("div", { class: "days", "aria-hidden": "true" }, cells),
    h("div", { class: "ends small muted" }, h("span", {}, t("Hôm nay")), h("span", {}, o.days_left > 60 ? t("60 ngày nữa") : day(o.move_out_date))),
    h("div", { class: "legend", style: "margin-top:.5rem" }, h("span", {}, h("i", { class: "dot" }), t("rà soát")),
      h("span", {}, h("i", { style: "background:var(--sticker)" }), t("còn dưới {n} ngày", { n: window })))];
}
