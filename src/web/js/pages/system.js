// Trang Chỉ mục và tốc độ: bốn tệp chỉ mục và phép đo thuật toán.
import { get, post } from "../api.js";
import { inBrowser } from "../browser.js";
import { t, tr } from "../i18n.js";
import { decimal, h, head, money, run, table, toast } from "../ui.js";

export async function systemPage(app) {
  const [index, bench] = await Promise.all([get("index"), get("bench")]);
  const area = h("div", { class: "stack" });
  drawBench(area, bench);
  return [head(t("Chỉ mục và tốc độ"), t("Phần này dành cho người muốn xem chương trình tìm nhanh nhờ đâu.")),
    h("div", { class: "stack", style: "gap:2.4rem" }, h("section", { class: "stack", style: "gap:.9rem" }, h("h2", {}, t("Tệp chỉ mục")), indexInfo(index),
      h("div", {}, h("button", { onclick: (e) => run(e.target, async () => {
        const { meta } = await post("index");
        toast(t("Đã lập lại chỉ mục trong {ms} ms", { ms: decimal(meta.build_ms, 1) }));
        app.reload();
      }) }, t("Lập lại chỉ mục")))),
    h("section", { class: "stack", style: "gap:.9rem" }, h("h2", {}, t("Đo tốc độ thuật toán")),
      h("p", { class: "muted" }, inBrowser ? t("Dữ liệu đo được sinh riêng, không đụng tới kho của bạn. Python trong trình duyệt chậm hơn trên máy, nên số đo ở đây chỉ để so sánh các thuật toán với nhau.")
        : t("Dữ liệu đo được sinh riêng trong thư mục tạm, không đụng tới kho của bạn. Đo đầy đủ ghi vào docs/benchmark.md, đo nhanh ghi vào docs/benchmark_quick.md.")), area))];
}

function indexInfo({ meta, stale }) {
  if (!meta) return h("p", { class: "panel" }, t("Chưa có chỉ mục. Chương trình sẽ tự lập ở lần tìm đầu tiên."));
  const file = (name, use, count, size) => [h("strong", {}, name), t(use), money(count), String(size), money(meta.sizes[name])];
  return [h("p", {}, stale ? t("Cần lập lại: {reason}. Lần tìm kế tiếp sẽ tự lập lại.", { reason: tr(stale) })
    : t("Đang khớp với cơ sở dữ liệu, lập lúc {time}.", { time: meta.built_at.replace("T", " ") })),
  table(["Tệp", "Dùng để", "Số bản ghi", "Byte mỗi bản ghi", "Tổng byte"].map((name) => t(name)), [
    file("vocab.idx", "Từ vựng đã sắp xếp, tìm nhị phân", meta.terms, 80), file("postings.dat", "Từ khóa dẫn tới các món", meta.postings, 6),
    file("items.dat", "Thẻ tóm tắt từng món", meta.items, 64), file("code_hash.dat", "Mã nhãn dẫn tới thẻ", meta.slots, 16)], [2, 3, 4])];
}

function drawBench(area, state) {
  const start = (full) => (e) => run(e.target, async () => watch(area, await post("bench", { full })));
  area.replaceChildren(h("div", { class: "row" }, h("button", { disabled: state.running, onclick: start(false) }, t("Đo nhanh ({a} và {b} món)", { a: money(1000), b: money(10000) })),
    h("button", { disabled: state.running, onclick: start(true) }, t("Đo đầy đủ (thêm {a} món)", { a: money(100000) }))),
  ...[state.running && h("p", { role: "status" }, t("Đang đo, có thể mất từ vài giây đến vài phút.")),
    state.log.length > 0 && state.running && h("ul", { class: "log" }, state.log.map((line) => h("li", {}, tr(line)))),
    state.error && h("p", { class: "error" }, tr(state.error)), state.markdown && markdown(state.markdown)].filter(Boolean));
  if (state.running && !area.dataset.watching) setTimeout(() => watch(area), 0);
}

async function watch(area, first) {
  area.dataset.watching = "1";
  let state = first;
  while (!state || state.running) {
    if (state) drawBench(area, state);
    await new Promise((done) => { setTimeout(done, 700); });
    if (!area.isConnected && state) return;
    state = await get("bench");
  }
  delete area.dataset.watching;
  drawBench(area, state);
}

/** Hiện báo cáo Markdown do bench.py sinh ra: tiêu đề, bảng, gạch đầu dòng và đoạn văn. */
function markdown(text) {
  const out = [], lines = text.split("\n");
  const title = (line) => {
    const m = /^(.+): (.+) và (.+)$/.exec(line);          // "Tra mã nhãn: quét items.dat và tệp băm"
    return m ? t("{task}: {a} và {b}", { task: tr(m[1]), a: tr(m[2]), b: tr(m[3]) }) : tr(line);
  };
  const column = (name) => {
    const m = /^(.+) \((ms|bước|KB)\)$/.exec(name);       // "Nhị phân (ms)"
    return m ? `${tr(m[1])} (${tr(m[2])})` : tr(name);
  };
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (line.startsWith("## ")) out.push(h("h3", {}, title(line.slice(3))));
    else if (line.startsWith("# ")) out.push(h("h2", {}, tr(line.slice(2))));
    else if (line.startsWith("- ")) out.push(h("p", { class: "small muted" }, tr(line.slice(2))));
    else if (line.startsWith("|")) {
      const cells = (l) => l.split("|").slice(1, -1).map((c) => c.trim());
      const header = cells(line).map(column), numeric = cells(lines[i + 1]).flatMap((c, k) => (c.endsWith(":") ? [k] : []));
      const rows = [];
      for (i += 2; lines[i]?.startsWith("|"); i++) rows.push(cells(lines[i]).map(tr));
      i--;
      out.push(table(header, rows, numeric));
    } else if (line.trim()) out.push(h("p", { class: "muted" }, tr(line)));
  }
  return h("div", { class: "md" }, out);
}
