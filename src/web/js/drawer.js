// Ngăn chi tiết một món: giá, lý do, lịch sử và các thao tác.
import { get, post } from "./api.js";
import { priceChart } from "./charts.js";
import { t, tr } from "./i18n.js";
import { ask, codeLabel, day, decimal, field, h, money, nt, run, select, state, statusName, toast, years } from "./ui.js";

const ACTIONS = ["ban", "tang", "tai-che"];
let lastFocus = null;

export function closeDrawer() {
  document.getElementById("drawer-host").replaceChildren();
  document.removeEventListener("keydown", onKey);
  if (lastFocus?.isConnected) lastFocus.focus();
  lastFocus = null;
}

function onKey(event) {
  if (event.key === "Escape" && !document.querySelector("dialog[open]")) closeDrawer();
}

export async function openItem(app, code) {
  const data = await get("item", { code });
  const { item, history, suggestion } = data;
  if (!lastFocus) lastFocus = document.activeElement;
  const again = async (newCode = item.code) => { await openItem(app, newCode); app.reload(); };
  const open = item.status !== 4;

  const panel = h("aside", { class: "drawer", role: "dialog", "aria-modal": "true", "aria-label": t("Chi tiết {code}", { code: item.code }), tabindex: "-1" },
    h("header", {},
      codeLabel(item.code),
      h("button", { type: "button", onclick: closeDrawer }, t("Đóng")),
      h("div", {}, h("h1", {}, item.name), item.description && h("p", { class: "muted user-text" }, item.description))),
    h("div", { class: "sticker" },
      item.sold_at
        ? [h("p", {}, t("Đã bán ngày {date}", { date: day(item.sold_at) })), h("p", { class: "big" }, money(item.sold_price), h("small", {}, "NT$"))]
        : [h("p", {}, open ? t("Giá hiện tại") : t("Giá trước khi xong")), h("p", { class: "big" }, money(item.current_price), h("small", {}, "NT$"))],
      h("p", { class: "line" }, h("span", {}, t("Giá ban đầu")), h("span", { class: "fig" }, nt(item.base_price))),
      h("p", { class: "line" }, h("span", {}, t("Giá sàn")), h("span", { class: "fig" }, nt(item.floor_price)))),
    h("div", {}, h("div", { class: "row" }, state(item.status)), h("p", { class: "reason", style: "margin-top:.6rem" }, tr(item.reason))),
    open && h("div", { class: "row" }, actions(app, item, again)),
    h("section", {}, h("h2", {}, t("Lịch sử giá")), priceChart(history, item.floor_price),
      h("ul", { class: "history" }, history.slice().reverse().map((e) => h("li", {},
        h("span", { class: "muted small" }, e.changed_at),
        h("span", { class: "fig" }, e.old_price != null && e.old_price !== e.new_price && h("span", { class: "was" }, money(e.old_price)), nt(e.new_price)),
        h("p", { class: "small muted" }, tr(e.reason)))))),
    h("section", {}, h("h2", { style: "margin-bottom:.6rem" }, t("Thông tin")), h("dl", { class: "facts" }, [
      [t("Nhóm hàng"), `${tr(item.category)} (${item.prefix})`],
      [t("Tình trạng"), item.usable ? tr(item.condition) : t("{condition}, đã hỏng", { condition: tr(item.condition) })],
      [t("Giá mua"), nt(item.buy_price)], [t("Đã dùng"), t("{n} năm", { n: years(item.years_used) })],
      [t("Ngày nhập"), item.created_at], item.next_review && [t("Rà soát kế tiếp"), item.next_review],
      open && [t("Nếu định giá lại hôm nay"), nt(suggestion.price)],
      [t("Tra mã trong tệp băm"), t("{n} lần dò", { n: data.probes })],
    ].filter(Boolean).map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, v))))));
  document.getElementById("drawer-host").replaceChildren(h("div", { class: "veil", onclick: closeDrawer }), panel);
  document.removeEventListener("keydown", onKey);
  document.addEventListener("keydown", onKey);
  panel.focus();
}

function actions(app, item, again) {
  const sell = h("button", { class: item.status === 1 ? "primary" : null, onclick: () => sellDialog(app, item).then((ok) => ok && again()) }, t("Ghi đã bán"));
  const done = item.status !== 1 && h("button", {
    class: "primary", onclick: () => finish(item).then((ok) => ok && again()),
  }, item.status === 2 ? t("Ghi đã tặng") : t("Ghi đã tái chế"));
  return [done, sell,
    h("button", { onclick: () => editDialog(app, item, again) }, t("Sửa món")),
    h("button", { onclick: () => priceDialog(item).then((ok) => ok && again()) }, t("Đặt giá, cách xử lý"))];
}

/** Hỏi lại trước khi ghi, vì món đã xong thì không mở lại được. */
export function finish(item) {
  const give = item.status === 2;
  return ask({
    title: give ? t("Ghi {code} đã tặng?", { code: item.code }) : t("Ghi {code} đã tái chế?", { code: item.code }),
    submit: give ? t("Ghi đã tặng") : t("Ghi đã tái chế"),
    body: [h("p", { class: "user-text" }, item.name), h("p", { class: "muted" }, t("Món này sẽ chuyển sang đã xong và không mở lại được."))],
    work: async () => {
      const { item: after } = await post("done", { code: item.code });
      toast(`${after.code}: ${tr(after.reason)}`);
    },
  });
}

export function sellDialog(app, item) {
  return ask({
    title: t("Ghi đã bán {code}", { code: item.code }), submit: t("Ghi đã bán"),
    body: [h("p", { class: "user-text" }, item.name),
      field(t("Giá bán thật (NT$)"), h("input", { name: "price", inputmode: "numeric", value: String(item.current_price), autofocus: true })),
      field(t("Ngày bán"), h("input", { name: "date", type: "date", value: app.info.today < item.created_at ? item.created_at : app.info.today }))],
    work: async (form) => {
      const r = await post("sold", { code: item.code, price: form.get("price"), date: form.get("date") });
      const need = app.info.factor_min_sales - r.sales, category = tr(item.category);
      toast(t("Đã bán {code}, thu {price}.", { code: item.code, price: nt(r.item.sold_price) }) + t(" ") + (need > 0
        ? t("Bán thêm {n} món nhóm {category} nữa thì hệ thống bắt đầu học giá.", { n: need, category })
        : t("Hệ số thị trường nhóm {category}: {old} thành {new}.", { category, old: decimal(r.old_factor), new: decimal(r.new_factor) })));
    },
  });
}

function priceDialog(item) {
  return ask({
    title: t("Đặt giá và cách xử lý {code}", { code: item.code }), submit: t("Lưu quyết định"),
    body: [h("p", { class: "muted" }, t("Hệ thống chỉ gợi ý, bạn là người quyết định cuối cùng.")),
      field(t("Giá đang bán (NT$)"), h("input", { name: "ask", inputmode: "numeric", value: String(item.current_price), autofocus: true })),
      field(t("Cách xử lý"), select([["ban", t("Bán")], ["tang", t("Tặng")], ["tai-che", t("Tái chế")]], ACTIONS[item.status - 1], { name: "action" }))],
    work: async (form) => {
      const change = { code: item.code };
      if (form.get("ask").trim() !== String(item.current_price)) change.ask = form.get("ask").trim() || "0";
      if (form.get("action") !== ACTIONS[item.status - 1]) change.action = form.get("action");
      if (!("ask" in change) && !change.action) throw new Error(t("Bạn chưa đổi giá hay cách xử lý"));
      const r = await post("edit", change);
      toast(t("{code}: {status}, giá {price}", { code: r.item.code, status: statusName(r.item.status), price: nt(r.item.current_price) }));
    },
  });
}

async function editDialog(app, item, again) {
  let after = item.code;
  const ok = await ask({
    title: t("Sửa {code}", { code: item.code }), submit: t("Lưu thay đổi"),
    body: [
      field(t("Tên món"), h("input", { name: "name", value: item.name, autofocus: true })),
      field(t("Mô tả"), h("input", { name: "description", value: item.description || "" })),
      h("div", { class: "pair" },
        field(t("Nhóm hàng"), select(app.info.categories.map((c) => [c.prefix, tr(c.name)]), item.prefix, { name: "category" }), t("Đổi nhóm thì mã nhãn cũng đổi")),
        field(t("Tình trạng"), select(app.info.conditions.map((c) => [c.key, tr(c.name)]), item.condition_key, { name: "condition" })),
        field(t("Giá mua (NT$)"), h("input", { name: "price", inputmode: "numeric", value: String(item.buy_price) })),
        field(t("Số năm đã dùng"), h("input", { name: "years", inputmode: "decimal", value: years(item.years_used) }))),
      h("label", { class: "check" }, h("input", { type: "checkbox", name: "broken", checked: !item.usable }), t("Đã hỏng, không dùng được")),
      h("p", { class: "small muted" }, t("Đổi giá mua, số năm, tình trạng hoặc nhóm hàng thì giá được tính lại."))],
    work: async (form) => {
      const now = { name: item.name, description: item.description || "", category: item.prefix, condition: item.condition_key,
        price: String(item.buy_price), years: years(item.years_used) };
      const change = {};
      for (const [key, old] of Object.entries(now)) if (form.get(key).trim() !== old) change[key] = form.get(key).trim();
      if (form.has("broken") === item.usable) change.broken = form.has("broken");
      if (!Object.keys(change).length) throw new Error(t("Bạn chưa sửa mục nào"));
      const r = await post("edit", { code: item.code, ...change });
      after = r.item.code;
      toast(after === item.code ? t("Đã lưu {code}", { code: after })
        : t("Mã nhãn đổi từ {old} thành {new}, hãy dán lại nhãn", { old: item.code, new: after }));
    },
  });
  if (ok) await again(after);
}
