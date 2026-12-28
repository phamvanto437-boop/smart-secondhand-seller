"""Giao diện đồ họa chạy trên máy: máy chủ HTTP nhỏ bằng thư viện chuẩn, chỉ nghe ở 127.0.0.1.

Các đường dẫn /api/... nằm trong api.py.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from .api import Api

WEB_DIR = Path(__file__).resolve().parent / "web"
# khai báo sẵn kiểu tệp, vì registry của Windows đôi khi ghi sai kiểu của .js
CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml",
                 ".json": "application/json; charset=utf-8", ".woff2": "font/woff2"}
MAX_BODY = 20 * 1024 * 1024


# ---------- máy chủ ----------

class Handler(BaseHTTPRequestHandler):
    """Trả tệp giao diện và gọi API; chỉ nhận yêu cầu từ chính trang này."""

    api: Api
    protocol_version = "HTTP/1.1"

    def log_message(self, *_args) -> None:
        """Không in nhật ký từng yêu cầu ra cửa sổ lệnh. [Giao diện · O(1)]"""

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        """Gửi một phản hồi, cấm lưu đệm để sửa giao diện là thấy ngay. [Giao diện · O(độ dài)]"""
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data: Any) -> None:
        """Gửi dữ liệu JSON. [Giao diện · O(độ dài)]"""
        self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _trusted(self) -> bool:
        """Chặn trang web lạ gọi vào máy chủ này qua trình duyệt của người dùng. [Giao diện · O(1)]"""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in {f"http://{h}" for h in hosts})

    def do_GET(self) -> None:
        """Yêu cầu đọc: tệp giao diện hoặc API. [Giao diện · tùy đường dẫn]"""
        url = urlsplit(self.path)
        if not self._trusted():
            self._json(403, {"error": "Yêu cầu không đến từ giao diện của chương trình"})
        elif url.path.startswith("/api/"):
            params = {k: v[-1] for k, v in parse_qs(url.query, keep_blank_values=True).items()}
            self._run("GET", url.path[5:], params)
        else:
            self._static(unquote(url.path))

    def do_POST(self) -> None:
        """Yêu cầu ghi: thân là JSON, riêng nhập CSV gửi thẳng nội dung tệp. [Giao diện · tùy đường dẫn]"""
        url = urlsplit(self.path)
        kind = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        length = self.headers.get("Content-Length") or "0"
        size = int(length) if length.isdigit() else MAX_BODY + 1
        if size > MAX_BODY:
            self.close_connection = True
            self._json(413, {"error": "Tệp quá lớn, tối đa 20 MB"})
            return
        body = self.rfile.read(size)
        if not self._trusted() or kind not in ("application/json", "text/csv"):
            self._json(403, {"error": "Yêu cầu không đến từ giao diện của chương trình"})
            return
        if url.path == "/api/quit":
            self._json(200, {"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        params: dict = {"_body": body}
        if kind == "application/json":
            try:
                params = json.loads(body or b"{}")
            except ValueError:
                params = None
            if not isinstance(params, dict):
                self._json(400, {"error": "Dữ liệu gửi lên không phải JSON"})
                return
        self._run("POST", url.path[5:] if url.path.startswith("/api/") else url.path, params)

    def _run(self, method: str, name: str, params: dict) -> None:
        """Gọi API rồi gửi kết quả; người dùng đóng trang giữa chừng thì bỏ qua. [Giao diện · tùy đường dẫn]"""
        status, data = self.api.respond(method, name, params)
        try:
            self._json(status, data)
        except ConnectionError:
            pass

    def _static(self, path: str) -> None:
        """Trả một tệp trong src/web, không cho đi ra ngoài thư mục này. [Giao diện · O(độ dài tệp)]"""
        target = (WEB_DIR / (path.lstrip("/") or "index.html")).resolve()
        if WEB_DIR in target.parents and target.is_file() and target.suffix in CONTENT_TYPES:
            self._send(200, target.read_bytes(), CONTENT_TYPES[target.suffix])
        else:
            self._send(404, "Không có trang này".encode("utf-8"), "text/plain; charset=utf-8")


class LocalServer(ThreadingHTTPServer):
    """Máy chủ chỉ phục vụ máy này."""

    daemon_threads = True
    # Trên Windows, SO_REUSEADDR cho phép hai chương trình cùng chiếm một cổng, nên phải tắt.
    allow_reuse_address = sys.platform != "win32"


def make_server(data_dir: str | None, port: int = 8765) -> LocalServer:
    """Mở máy chủ ở cổng ưu tiên, bận thì để hệ điều hành chọn cổng trống. [Giao diện · O(1)]"""
    handler = type("BoundHandler", (Handler,), {"api": Api(data_dir)})
    try:
        return LocalServer(("127.0.0.1", port), handler)
    except OSError:
        return LocalServer(("127.0.0.1", 0), handler)


def show_window(url: str) -> None:
    """Mở giao diện thành cửa sổ riêng bằng Edge hoặc Chrome; không có thì dùng trình duyệt mặc định. [Giao diện · O(1)]"""
    if sys.platform == "win32":
        bases = [os.environ.get(k) for k in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData")]
        for app in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            for base in filter(None, bases):
                if (exe := Path(base) / app).exists():
                    try:
                        subprocess.Popen([str(exe), f"--app={url}", "--window-size=1320,860"])
                        return
                    except OSError:
                        pass
    webbrowser.open(url)


def serve(data_dir: str | None = None, port: int = 8765, open_window: bool = True) -> None:
    """Chạy giao diện tới khi người dùng bấm Thoát, nhấn Ctrl+C hoặc đóng cửa sổ lệnh. [Giao diện · O(1)]"""
    server = make_server(data_dir, port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Giao diện đang chạy tại {url}")
    print("Để thoát: bấm Thoát trong giao diện, hoặc nhấn Ctrl+C ở đây.", flush=True)
    if open_window:
        threading.Timer(0.3, show_window, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    print("Đã thoát.")
