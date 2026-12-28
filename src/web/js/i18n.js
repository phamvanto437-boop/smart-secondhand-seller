// Ba thứ tiếng của giao diện. Tiếng Việt là bản gốc, hai tiếng kia nằm trong i18n/*.json.
//
//   t("Đã nhập {n} món", { n: 12 })   dịch chữ của giao diện, khóa chính là câu tiếng Việt
//   tr("còn dùng được; 2.500 x ...")  dịch câu do máy chủ hoặc cơ sở dữ liệu trả về
//
// Cơ sở dữ liệu vẫn lưu lý do bằng tiếng Việt đúng như đặc tả; việc dịch chỉ diễn ra lúc hiển thị,
// nên dữ liệu nhập từ trước cũng đổi tiếng được.

export const LANGUAGES = [["zh-Hant", "繁體中文"], ["en", "English"], ["vi", "Tiếng Việt"]];

let lang = "vi", ui = {}, exact = new Map(), patterns = [];

export const language = () => lang;

export async function loadLanguage(next) {
  let words = { ui: {}, server: {} };
  if (next !== "vi") {
    const response = await fetch(`i18n/${next}.json`);
    if (!response.ok) throw new Error(`i18n/${next}.json: ${response.status}`);
    words = await response.json();
  }
  lang = next;
  ui = words.ui;
  exact = new Map();
  patterns = [];
  for (const [source, target] of Object.entries(words.server)) {
    if (source.includes("{")) patterns.push(compile(source, target));
    else exact.set(source.toLowerCase(), target);
  }
  document.documentElement.lang = next;
}

/** Dịch câu của giao diện. {n|item|items} chọn dạng số ít hoặc số nhiều theo giá trị của n. */
export function t(text, params = {}) {
  return (ui[text] ?? text).replace(/\{(\w+)(?:\|([^|}]*)\|([^}]*))?\}/g, (whole, name, one, many) => (
    one === undefined ? params[name] ?? whole : Number(params[name]) === 1 ? one : many));
}

/** Như t(), nhưng tham số có thể là phần tử HTML; trả về một mảng để gắn vào trang. */
export function parts(text, params) {
  return (ui[text] ?? text).split(/(\{\w+\})/).map((piece) => {
    const name = /^\{(\w+)\}$/.exec(piece)?.[1];
    return name && name in params ? params[name] : piece;
  });
}

// ---------- câu do máy chủ trả về ----------

const NUMBER = "\\d{1,3}(?:\\.\\d{3})+(?:,\\d+)?|\\d+(?:,\\d+)?";   // số viết kiểu Việt Nam: 1.370 hoặc 0,75
const WHOLE_NUMBER = new RegExp(`^(?:${NUMBER})$`);

/** 1.370,5 thành 1,370.5 */
const western = (number) => number.replace(/[.,]/g, (c) => (c === "." ? "," : "."));

/** Đổi mẫu câu thành biểu thức chính quy. Chữ đầu của tên tham số cho biết cách xử lý:
 *  n: số, t: đoạn cần dịch tiếp, l: danh sách ngăn bằng dấu phẩy cần dịch từng mục, x: giữ nguyên. */
function compile(source, target) {
  const names = [];
  const body = source.split(/(\{\w+\})/).map((piece) => {
    const name = /^\{(\w+)\}$/.exec(piece)?.[1];
    if (!name) return piece.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    names.push(name);
    return name[0] === "n" ? `(${NUMBER})` : name[0] === "x" ? "(.*?)" : "(.+?)";
  }).join("");
  return { re: new RegExp(`^${body}$`), names, target };
}

const convert = {
  n: western, x: (v) => v, t: (v) => tr(v),
  l: (v) => v.split(", ").map((item) => item.replace(/\((.+)\)$/, (_, name) => `(${tr(name)})`)).join(", "),
};

export function tr(text) {
  if (lang === "vi" || !text) return text;
  if (text.includes("\n")) {
    return text.split("\n").map((line) => /^\s*/.exec(line)[0] + tr(line.trim())).join("\n");
  }
  const found = exact.get(text.toLowerCase());
  if (found) return found;
  if (WHOLE_NUMBER.test(text)) return western(text);
  for (const { re, names, target } of patterns) {
    const match = re.exec(text);
    if (match) {
      const values = Object.fromEntries(names.map((name, i) => [name, convert[name[0]](match[i + 1])]));
      return target.replace(/\{(\w+)\}/g, (whole, name) => values[name] ?? whole);
    }
  }
  // một lý do thường gồm nhiều vế nối bằng dấu chấm phẩy
  if (text.includes("; ")) return text.split("; ").map(tr).join(lang === "zh-Hant" ? "；" : "; ");
  return text;
}
