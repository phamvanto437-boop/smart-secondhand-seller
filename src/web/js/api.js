// Gọi phần Python: qua máy chủ trên máy, hoặc qua worker khi mở từ trang web.
// Mọi lỗi đều thành Error có nội dung cho người dùng đọc, theo tiếng đang chọn.
import { call, inBrowser } from "./browser.js";
import { t, tr } from "./i18n.js";

async function overHttp(method, name, params, body) {
  const options = method === "GET" ? {} : body
    ? { method, headers: { "Content-Type": "text/csv" }, body }
    : { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(params) };
  const query = method === "GET" ? `?${new URLSearchParams(params)}` : "";
  try {
    const response = await fetch(`/api/${name}${query}`, options);
    return { status: response.status, data: await response.json().catch(() => ({})) };
  } catch {
    throw new Error(t("Chương trình đã dừng. Hãy mở lại bằng run_app.bat rồi tải lại trang."));
  }
}

async function request(method, name, params, body) {
  const { status, data } = await (inBrowser ? call : overHttp)(method, name, params, body);
  if (status !== 200) throw new Error(tr(data.error) || t("Máy chủ báo lỗi {code}", { code: status }));
  return data;
}

export function get(name, params = {}) {
  const given = Object.entries(params).filter(([, v]) => v !== "" && v != null).map(([k, v]) => [k, String(v)]);
  return request("GET", name, Object.fromEntries(given));
}

export function post(name, body = {}) {
  return request("POST", name, body);
}

export async function uploadCsv(file) {
  return request("POST", "import", {}, await file.arrayBuffer());
}
