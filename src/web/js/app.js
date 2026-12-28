// Khung ứng dụng: thanh bên, ô tìm, chọn tiếng và chuyển trang theo địa chỉ #/...
import { get, post } from "./api.js";
import { inBrowser, openStore, resetStore, status } from "./browser.js";
import { closeDrawer, openItem } from "./drawer.js";
import { LANGUAGES, language, loadLanguage, t } from "./i18n.js";
import { ask, h, run, toast } from "./ui.js";
import { addPage } from "./pages/add.js";
import { planPage } from "./pages/plan.js";
import { reportPage } from "./pages/report.js";
import { reviewPage } from "./pages/review.js";
import { stockPage } from "./pages/stock.js";
import { systemPage } from "./pages/system.js";
import { todayPage } from "./pages/today.js";

const PAGES = [
  ["today", "Hôm nay", todayPage], ["stock", "Kho đồ", stockPage], ["add", "Nhập món", addPage],
  ["review", "Rà soát giá", reviewPage], ["plan", "Kế hoạch bán", planPage],
  ["report", "Báo cáo", reportPage], ["system", "Chỉ mục và tốc độ", systemPage],
];
const byId = (id) => document.getElementById(id);

export const app = {
  info: null,
  /** Đọc lại nhóm hàng, tình trạng, hạn dọn nhà. */
  async refresh() {
    app.info = await get("bootstrap");
    const overview = await get("overview");
    drawNav(overview.due.length);
    return overview;
  },
  go(page, params = {}) {
    const query = new URLSearchParams(params).toString();
    const target = `#/${page}${query ? `?${query}` : ""}`;
    if (location.hash === target) render();
    else location.hash = target;
  },
  /** Vẽ lại trang hiện tại sau khi dữ liệu đổi. */
  reload: () => render(false),
  open: (code) => openItem(app, code),
};

function route() {
  const [path, query] = location.hash.replace(/^#\//, "").split("?");
  const page = PAGES.find(([id]) => id === path) || PAGES[0];
  return { page, params: Object.fromEntries(new URLSearchParams(query || "")) };
}

/** Phần chữ cố định của khung trang. */
function drawFrame() {
  byId("skip").textContent = t("Tới nội dung chính");
  byId("side").setAttribute("aria-label", t("Các mục"));
  byId("brand").textContent = t("Thanh lý đồ cũ");
  byId("tagline").textContent = t("智慧二手物品出清系統");
  byId("quit").textContent = inBrowser ? t("Xóa hết dữ liệu") : t("Thoát chương trình");
  byId("where").hidden = !inBrowser;
  byId("where").textContent = status.saved ? t("Dữ liệu chỉ lưu trong trình duyệt này.") : t("Trình duyệt không cho lưu, đóng trang là mất dữ liệu.");
  byId("q-label").textContent = t("Có người hỏi mua?");
  byId("q").placeholder = t("Gõ 書桌, desk, bàn học hoặc ban hoc");
  byId("q-go").textContent = t("Tìm món");
  byId("langs").replaceChildren(...LANGUAGES.map(([code, name]) => h("button", {
    type: "button", lang: code, "aria-pressed": String(code === language()),
    onclick: (e) => run(e.target, async () => {
      await post("language", { language: code });
      await loadLanguage(code);
      byId("toast").replaceChildren();
      closeDrawer();
      drawFrame();
      await render(false);
    }),
  }, name)));
  byId("boot").hidden = true;
  byId("app").hidden = false;
}

function drawNav(due) {
  const current = route().page[0];
  byId("nav").replaceChildren(...PAGES.map(([id, title]) => h("li", {},
    h("a", { href: `#/${id}`, "aria-current": id === current ? "page" : null }, t(title),
      id === "review" && due > 0 && h("span", { class: "count", title: t("{n} món đến hạn rà soát", { n: due }) }, due)))));
}

let ticket = 0;
async function render(moveFocus = true) {
  const mine = ++ticket;
  const { page: [, title, draw], params } = route();
  const host = byId("page");
  document.title = `${t(title)} - ${t("Thanh lý đồ cũ")}`;
  byId("q").value = params.q || "";
  try {
    const overview = await app.refresh();
    const content = await draw(app, params, overview);
    if (mine !== ticket) return;          // người dùng đã chuyển sang trang khác
    host.replaceChildren(...[content].flat(3).filter(Boolean));
    if (moveFocus) { host.focus({ preventScroll: true }); window.scrollTo(0, 0); }
  } catch (error) {
    if (mine === ticket) {
      host.replaceChildren(h("div", { class: "panel empty" }, h("h1", {}, t("Chưa mở được trang này")),
        h("p", { class: "error" }, error.message), h("button", { onclick: () => render() }, t("Thử lại"))));
    }
  }
}

byId("search").addEventListener("submit", (event) => {
  event.preventDefault();
  const q = byId("q").value.trim();
  if (/^[a-z]{2}\d{4,6}$/i.test(q)) run(null, () => app.open(q));   // gõ mã nhãn thì mở thẳng món đó
  else app.go("stock", q ? { q, status: "1" } : {});
});
/** Bản trên web không có gì để thoát, nên nút này xóa dữ liệu để bắt đầu lại. */
function eraseAll() {
  return ask({
    title: t("Xóa hết dữ liệu trong trình duyệt này?"), submit: t("Xóa hết dữ liệu"),
    body: [h("p", {}, t("Mọi món đồ, giá và báo cáo bạn đã nhập ở trang này sẽ mất và không lấy lại được."))],
    work: async () => {
      await resetStore();
      location.hash = "";
      location.reload();
    },
  });
}
byId("quit").addEventListener("click", (event) => (inBrowser ? eraseAll() : run(event.target, async () => {
  await post("quit");
  document.body.replaceChildren(h("div", { class: "empty" }, h("h1", {}, t("Đã thoát")),
    h("p", {}, t("Dữ liệu đã được lưu. Bạn có thể đóng cửa sổ này."))));
})));
window.addEventListener("hashchange", () => { closeDrawer(); render(); });
window.addEventListener("unhandledrejection", (event) => toast(event.reason?.message || t("Có lỗi ngoài dự kiến"), true));

async function start() {
  if (inBrowser) {
    const note = byId("boot-note");
    byId("boot").hidden = false;
    try {
      await openStore(() => { note.textContent = "此程式已在另一個分頁開啟，請先關閉該分頁。\nAlready open in another tab. Close that tab to continue here."; });
      note.textContent = "";
    } catch (error) {
      byId("boot").querySelector("progress").hidden = true;
      note.textContent = `無法載入，請使用最新版的 Chrome 或 Edge，並重新整理此頁。\nCould not load. Use an up-to-date Chrome or Edge and reload.\n(${error.message})`;
      return;
    }
  }
  try {
    await loadLanguage((await get("bootstrap")).language);
  } catch {
    // chưa biết tiếng nào thì vẫn vẽ khung; render() bên dưới sẽ hiện lỗi kèm nút Thử lại
  }
  drawFrame();
  await render();
}
start();
