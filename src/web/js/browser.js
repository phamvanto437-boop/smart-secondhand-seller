// Cầu nối tới worker.js khi ứng dụng mở từ trang web tĩnh, thay cho máy chủ trên máy.

// webui.py luôn phục vụ ở "/", còn GitHub Pages phục vụ ở ".../src/web/"
export const inBrowser = new URL(".", document.baseURI).pathname.endsWith("/src/web/");

function connect(onLog) {
  const worker = new Worker(new URL("worker.js", import.meta.url), { type: "module" });
  const waiting = new Map();
  let last = 0;
  const failAll = (event) => {
    for (const { reject } of waiting.values()) reject(new Error(event.message || "worker"));
    waiting.clear();
  };
  worker.onerror = failAll;
  worker.onmessage = ({ data }) => {
    if ("log" in data) { onLog?.(data.log); return; }
    const { resolve, reject } = waiting.get(data.id);
    waiting.delete(data.id);
    if ("error" in data) reject(new Error(data.error));
    else resolve(data.result);
  };
  const ask = (task, args = {}) => new Promise((resolve, reject) => {
    waiting.set(++last, { resolve, reject });
    worker.postMessage({ id: last, task, args });
  });
  return { ask, stop: () => worker.terminate() };
}

let store;
export const status = { saved: true };

/** Mở kho; chỉ một thẻ được mở mỗi lúc, để hai thẻ không ghi đè dữ liệu của nhau. */
export async function openStore(onBusy) {
  if (navigator.locks) {
    const name = `store:${location.pathname}`;
    const busy = setTimeout(onBusy, 1500);
    await new Promise((ready) => { navigator.locks.request(name, () => { ready(); return new Promise(() => {}); }); });
    clearTimeout(busy);
  }
  store = connect();
  Object.assign(status, await store.ask("open"));
}

export const resetStore = () => store.ask("reset");

let bench = { running: false, log: [], markdown: null, error: null };

/** Cùng ý nghĩa với một yêu cầu HTTP: trả về { status, data }. */
export async function call(method, name, params, body) {
  if (name === "bench") {
    if (method === "POST" && !bench.running) startBench(params);
    return { status: 200, data: { ...bench, log: [...bench.log] } };
  }
  return store.ask("call", { method, name, params, body });
}

function startBench(params) {
  const state = { running: true, log: [], markdown: null, error: null };
  bench = state;
  const worker = connect((line) => state.log.push(line));
  worker.ask("bench", { full: Boolean(params.full) })
    .then((text) => { state.markdown = text; }, (error) => { state.error = error.message; })
    .finally(() => { state.running = false; worker.stop(); });
}
