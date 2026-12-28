// Chạy chính mã Python trong src/ ngay trên trình duyệt, ở một luồng riêng để giao diện không bị treo.
// Chỉ dùng khi ứng dụng mở từ trang web tĩnh (GitHub Pages); chạy trên máy thì đã có webui.py.
import { loadPyodide } from "../pyodide/pyodide.mjs";

const ROOT = new URL("../../../", import.meta.url);      // thư mục gốc của dự án
const FILES = [
  "config.json",
  "data/seed/aliases.csv", "data/seed/categories.csv", "data/seed/conditions.csv",
  "data/seed/demo_items.csv", "data/seed/items.csv",
  "src/agent.py", "src/api.py", "src/bench.py", "src/config.py", "src/db.py", "src/errors.py", "src/fmt.py",
  "src/indexer.py", "src/normalize.py", "src/planner.py", "src/pricing.py", "src/search.py",
  "src/service.py", "src/sorting.py", "src/storage.py",
];
const APP = "/app", STORE = "/thanh-ly-do-cu";            // STORE được lưu trong IndexedDB của trình duyệt

let py, api;

async function boot() {
  const load = loadPyodide({ indexURL: new URL("../pyodide/", import.meta.url).href });
  const files = await Promise.all(FILES.map(async (path) => {
    const response = await fetch(new URL(path, ROOT));
    if (!response.ok) throw new Error(`${path}: ${response.status}`);
    return [path, new Uint8Array(await response.arrayBuffer())];
  }));
  py = await load;
  for (const [path, bytes] of files) {
    py.FS.mkdirTree(`${APP}/${path.slice(0, path.lastIndexOf("/") + 1)}`);
    py.FS.writeFile(`${APP}/${path}`, bytes);
  }
  py.FS.writeFile(`${APP}/src/__init__.py`, "");
  py.runPython(`import sys; sys.path.insert(0, "${APP}")`);
}

/** Chép giữa bộ nhớ và IndexedDB; fromDisk = true là đọc lên lúc mở, false là lưu xuống. */
const sync = (fromDisk) => new Promise((resolve, reject) => {
  py.FS.syncfs(fromDisk, (error) => (error ? reject(error) : resolve()));
});

const tasks = {
  /** Mở kho đã lưu trong trình duyệt. */
  async open() {
    await boot();
    py.FS.mkdirTree(STORE);
    py.FS.mount(py.FS.filesystems.IDBFS, {}, STORE);
    let saved = true;
    await sync(true).catch(() => { saved = false; });     // chế độ ẩn danh có thể không cho lưu
    api = py.runPython(`from src.api import Api; Api("${STORE}")`);
    return { saved };
  },
  async call({ method, name, params, body }) {
    const answer = JSON.parse(api.respond_text(method, name, JSON.stringify(params), body ? new Uint8Array(body) : undefined));
    if (method === "POST" && name !== "preview") await sync(false).catch(() => {});
    return answer;
  },
  /** Xóa mọi dữ liệu của ứng dụng trong trình duyệt này. */
  async reset() {
    const clear = (folder) => {
      for (const name of py.FS.readdir(folder)) {
        if (name === "." || name === "..") continue;
        const path = `${folder}/${name}`;
        if (py.FS.isDir(py.FS.stat(path).mode)) { clear(path); py.FS.rmdir(path); } else py.FS.unlink(path);
      }
    };
    clear(STORE);
    await sync(false);
  },
  /** Đo tốc độ ở một luồng khác, để các trang còn lại vẫn dùng được. */
  async bench({ full }) {
    await boot();
    const measure = py.runPython("from src import bench\nlambda sizes, log: bench.to_markdown(bench.run(list(sizes), log))");
    const sizes = full ? [1000, 10000, 100000] : [1000, 10000];
    return measure(sizes, (line) => { self.postMessage({ log: line }); });
  },
};

// xử lý lần lượt từng yêu cầu
let queue = Promise.resolve();
self.onmessage = ({ data: { id, task, args } }) => {
  queue = queue.then(async () => {
    try {
      self.postMessage({ id, result: await tasks[task](args) });
    } catch (error) {
      self.postMessage({ id, error: String(error?.message || error) });
    }
  });
};
