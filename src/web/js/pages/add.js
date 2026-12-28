// Trang Nhập món: biểu mẫu có giá gợi ý ngay khi gõ, và nhập hàng loạt từ CSV.
import { post, uploadCsv } from "../api.js";
import { parts, t, tr } from "../i18n.js";
import { advice, codeLabel, decimal, field, h, head, money, nt, run, select, table, toast } from "../ui.js";
import { sampleButtons } from "./today.js";

const TEMPLATE = "\ufeffname,description,category,buy_price,years_used,condition,usable\r\n書桌 IKEA,bàn trắng 120 cm,NT,2500,3,tot,1\r\nTai nghe hỏng,,DT,1200,2,kem,0\r\n";

export function addPage(app) {
  const result = h("div", { "aria-live": "polite" });
  const error = h("p", { class: "error", role: "alert" });
  const info = app.info;
  const form = h("form", { class: "form panel", novalidate: true, oninput: () => preview(), onsubmit: save },
    field(t("Tên món"), h("input", { name: "name", placeholder: t("Tiếng Trung, Anh hoặc Việt đều được"), autocomplete: "off" })),
    field(t("Mô tả"), h("input", { name: "description", placeholder: t("Kích thước, màu, phụ kiện đi kèm"), autocomplete: "off" })),
    h("div", { class: "pair" },
      field(t("Nhóm hàng"), select([["", t("Chọn nhóm hàng")], ...info.categories.map((c) => [c.prefix, `${tr(c.name)} (${c.prefix})`])], "", { name: "category" })),
      field(t("Giá lúc mua (NT$)"), h("input", { name: "price", inputmode: "numeric", autocomplete: "off" })),
      field(t("Số năm đã dùng"), h("input", { name: "years", inputmode: "decimal", placeholder: t("Ví dụ 2 hoặc 0,5"), autocomplete: "off" })),
      field(t("Giá bạn tự đặt (NT$)"), h("input", { name: "ask", inputmode: "numeric", placeholder: t("Bỏ trống để dùng giá gợi ý"), autocomplete: "off" }))),
    h("fieldset", { class: "field" }, h("legend", {}, t("Tình trạng")), h("div", { class: "choices", style: `grid-template-columns:repeat(${info.conditions.length},minmax(0,1fr))` },
      info.conditions.map((c, i) => h("label", {}, h("input", { type: "radio", name: "condition", value: c.key, checked: i === 1 }), tr(c.name))))),
    h("label", { class: "check" }, h("input", { type: "checkbox", name: "broken" }), t("Đã hỏng, không dùng được")),
    error, h("div", { class: "row" }, h("button", { class: "primary", type: "submit" }, t("Thêm vào kho"))));

  const read = () => {
    const f = new FormData(form);
    return { ...Object.fromEntries(f), broken: f.has("broken") };
  };
  let timer, turn = 0;
  function preview() {
    clearTimeout(timer);
    error.textContent = "";
    timer = setTimeout(async () => {
      const mine = ++turn, data = read();
      if (!data.category || !data.price.trim() || !data.years.trim()) return result.replaceChildren(idle());
      try {
        const s = await post("preview", data);
        if (mine === turn) result.replaceChildren(sticker(s, data.ask));
      } catch (problem) {
        if (mine === turn) result.replaceChildren(idle(problem.message));
      }
      return undefined;
    }, 180);
  }
  async function save(event) {
    event.preventDefault();
    error.textContent = "";
    const button = form.querySelector("button[type=submit]");
    button.disabled = true;
    try {
      const r = await post("add", read());
      form.reset();
      clearTimeout(timer);
      turn++;
      result.replaceChildren(h("div", { class: "stack" }, sticker(r.suggestion, r.custom_price ? String(r.item.current_price) : ""),
        h("div", { class: "notice" }, parts("Đã thêm {code} {name}. Hãy viết mã này lên nhãn và dán vào món đồ.", {
          code: codeLabel(r.item.code), name: h("span", { class: "user-text" }, r.item.name) }), t(" "),
        h("button", { class: "link", onclick: () => run(null, () => app.open(r.item.code)) }, t("Xem chi tiết")))));
      form.elements.name.focus();
      app.refresh();
    } catch (problem) {
      error.textContent = problem.message;
    } finally {
      button.disabled = false;
    }
  }
  result.replaceChildren(idle());
  return [head(t("Nhập món"), t("Chọn nhóm hàng, điền giá mua và số năm đã dùng, giá gợi ý hiện ngay ở bên cạnh.")),
    h("div", { class: "stack" }, h("div", { class: "split" }, form, result), importPanel(app))];
}

const idle = (text) => h("div", { class: "sticker idle" }, text || t("Giá gợi ý sẽ hiện ở đây khi bạn chọn nhóm hàng, điền giá mua và số năm đã dùng."));

function sticker(s, asking) {
  const custom = /^\d[\d.,]*$/.test((asking || "").trim()) ? asking.trim().replace(/[.,]/g, "") : "";
  const line = (label, value) => h("p", { class: "line" }, h("span", {}, label), h("span", { class: "fig" }, value));
  return h("div", { class: "stack", style: "gap:1rem" }, h("div", { class: "sticker" },
    h("p", {}, t("Giá gợi ý")), h("p", { class: "big" }, money(s.price), h("small", {}, "NT$")),
    line(t("Khoảng giá"), t("{low} đến {high}", { low: money(s.low), high: money(s.high) })),
    line(t("Giá sàn"), money(s.floor)),
    custom && line(t("Bạn đặt giá"), money(Number(custom))),
    s.factor !== 1 && line(t("Hệ số thị trường, từ {n} món đã bán", { n: s.factor_sales }), decimal(s.factor))),
  h("div", {}, h("h2", {}, advice(s.status)), h("p", { class: "reason", style: "margin-top:.5rem" }, tr(s.reason))));
}

function importPanel(app) {
  const result = h("div", { "aria-live": "polite" });
  const input = h("input", { type: "file", accept: ".csv,text/csv", hidden: true, onchange: () => { if (input.files[0]) load(input.files[0]); input.value = ""; } });
  async function load(file) {
    try {
      const r = await uploadCsv(file);
      toast(t("Đã nhập {n} món từ {file}", { n: r.items.length, file: file.name }));
      result.replaceChildren(table(["Mã nhãn", "Tên món", "Giá gợi ý", "Cách xử lý", "Lý do"].map((title) => t(title)), r.items.map((a) => [codeLabel(a.item.code),
        h("span", { class: "user-text" }, a.item.name), h("span", { class: "price" }, nt(a.suggestion.price)), advice(a.item.status),
        h("span", { class: "small muted" }, tr(a.item.reason))]), [2]));
      app.refresh();
    } catch (problem) {
      result.replaceChildren(h("p", { class: "error", role: "alert" }, problem.message));
    }
  }
  const template = h("a", { download: "items_template.csv", href: URL.createObjectURL(new Blob([TEMPLATE], { type: "text/csv" })) }, t("Tải tệp mẫu"));
  const drop = h("section", {
    class: "drop",
    ondragover: (e) => { e.preventDefault(); drop.classList.add("over"); },
    ondragleave: () => drop.classList.remove("over"),
    ondrop: (e) => { e.preventDefault(); drop.classList.remove("over"); if (e.dataTransfer.files[0]) load(e.dataTransfer.files[0]); },
  }, h("h2", {}, t("Nhập nhiều món từ tệp CSV")),
  h("p", { class: "muted" }, t("Kéo tệp vào đây hoặc chọn tệp. Một dòng sai thì cả tệp không được nhập, nên không bao giờ bị nhập dở dang."), t(" "), template),
  h("div", { class: "row" }, h("button", { type: "button", onclick: () => input.click() }, t("Chọn tệp CSV")), sampleButtons(app)), input, result);
  return drop;
}
