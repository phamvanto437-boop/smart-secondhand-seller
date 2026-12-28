"""Kiểm thử máy chủ giao diện qua HTTP thật."""

import http.client
import json
import re
import threading
import time

import pytest

from src import bench, webui
from tests.conftest import ROOT, SAMPLE, new_store


@pytest.fixture
def web(tmp_path):
    server = webui.make_server(new_store(tmp_path / "kho"), 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]

    def call(method, path, body=None, headers=None, raw=False):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode("utf-8")
        head = {"Content-Type": "application/json"} if method == "POST" else {}
        conn.request(method, path, data, {**head, **(headers or {})})
        response = conn.getresponse()
        content = response.read()
        conn.close()
        return response.status, content if raw else json.loads(content)

    yield call
    server.shutdown()
    server.server_close()


def ok(answer):
    assert answer[0] == 200, answer
    return answer[1]


def test_tron_luong_su_dung(web):
    assert ok(web("GET", "/api/overview"))["counts"] == {"1": 0, "2": 0, "3": 0, "4": 0}
    assert len(ok(web("POST", "/api/import", SAMPLE.read_bytes(), {"Content-Type": "text/csv"}))["items"]) == 12
    found = ok(web("GET", "/api/items?q=ban%20hoc&status=1"))
    assert [i["code"] for i in found["items"]] == ["NT0002", "NT0003", "NT0001"]
    assert found["search"]["expansions"] == ["書桌", "desk", "bàn học"]
    assert ok(web("GET", "/api/items?cat=NT&max=1000&sort=price"))["count"] == 2
    s = ok(web("POST", "/api/preview", {"category": "NT", "price": "2500", "years": "3", "condition": "tot"}))
    assert (s["price"], s["low"], s["high"], s["floor"], s["rule"]) == (1370, 1230, 1510, 820, "L3")
    a = ok(web("POST", "/api/add", {"name": "Ghế", "category": "NT", "price": "1000", "years": "0,5", "condition": "tot"}))
    assert a["item"]["code"] == "NT0004"
    assert ok(web("POST", "/api/edit", {"code": "NT0004", "action": "tang"}))["item"]["status"] == 2
    assert ok(web("POST", "/api/done", {"code": "NT0004"}))["item"]["reason"].startswith("Đã tặng")
    plan = ok(web("GET", "/api/plan?hours=4&exact=1"))
    assert (plan["greedy"]["money"], plan["exact"]["money"], plan["exact"]["steps"]) == (15560, 16080, 89)
    day = ok(web("GET", "/api/item?code=DT0001"))["item"]["next_review"]
    assert len(ok(web("GET", f"/api/review?date={day}"))["changes"]) == 10
    assert ok(web("GET", "/api/item?code=DT0001"))["item"]["current_price"] == 9600
    assert len(ok(web("POST", "/api/review", {"date": day}))["changes"]) == 10
    item = ok(web("GET", "/api/item?code=dt0001"))
    assert item["item"]["current_price"] == 8640 and len(item["history"]) == 2
    assert ok(web("POST", "/api/sold", {"code": "DT0001", "price": "8000"}))["item"]["status"] == 4
    assert ok(web("GET", "/api/report"))["income"] == 8000
    assert ok(web("POST", "/api/move-out", {"date": "2099-01-01"}))["cycle"] == 7
    assert ok(web("GET", "/api/bootstrap"))["move_out_date"] == "2099-01-01"
    assert ok(web("POST", "/api/index", {}))["meta"]["items"] == 13


def test_du_lieu_mau_va_demo(web):
    assert len(ok(web("POST", "/api/import-sample", {"which": "sample"}))["items"]) == 12
    assert len(ok(web("POST", "/api/import-sample", {"which": "demo"}))["items"]) == 127


def test_doi_tieng_va_nho_lua_chon(web):
    assert ok(web("GET", "/api/bootstrap"))["language"] == "zh-Hant"        # mặc định mở bằng tiếng Trung
    for code in ("en", "vi", "zh-Hant"):
        assert ok(web("POST", "/api/language", {"language": code}))["language"] == code
        assert ok(web("GET", "/api/bootstrap"))["language"] == code
    for bad in ("fr", None, ["en"]):
        assert web("POST", "/api/language", {"language": bad})[0] == 400
    assert ok(web("GET", "/api/bootstrap"))["language"] == "zh-Hant"
    for code in ("en", "zh-Hant"):
        assert set(ok(web("GET", f"/i18n/{code}.json"))) == {"ui", "server"}


def test_loi_tra_ve_thong_bao(web):
    for method, path, body in [("GET", "/api/item?code=ZZ9999", None), ("GET", "/api/items?q=!!", None),
                               ("GET", "/api/items?min=abc", None), ("POST", "/api/add", {"name": "x"}),
                               ("POST", "/api/import", b"a,b\n1,2"), ("GET", "/api/khongco", None),
                               ("POST", "/api/edit", {"code": "x", "action": "dot"}), ("POST", "/api/add", b"[1]")]:
        status, data = web(method, path, body)
        assert status == 400 and data["error"], path


def test_chan_yeu_cau_tu_trang_khac(web):
    assert web("GET", "/api/report", headers={"Host": "evil.example"})[0] == 403
    assert web("POST", "/api/import-sample", {"which": "sample"}, {"Origin": "http://evil.example"})[0] == 403
    assert web("POST", "/api/import-sample", {"which": "sample"}, {"Content-Type": "text/plain"})[0] == 403
    assert ok(web("GET", "/api/items"))["total"] == 0


def test_tep_giao_dien(web):
    status, page = web("GET", "/", raw=True)
    assert status == 200 and "二手物品出清".encode("utf-8") in page
    assert web("GET", "/js/pages/plan.js", raw=True)[0] == 200
    for path in ("/../webui.py", "/..%2f..%2fconfig.json", "/%2e%2e/service.py", "/khongco.js", "/fonts"):
        assert web("GET", path, raw=True)[0] == 404


def test_giao_dien_khong_tai_gi_tu_mang():
    for path in webui.WEB_DIR.rglob("*"):
        if path.suffix in (".html", ".css", ".js"):
            text = path.read_text(encoding="utf-8").replace("http://www.w3.org/2000/svg", "")
            assert "http://" not in text and "https://" not in text, path.name


def test_nhieu_yeu_cau_cung_luc(web):
    errors = []

    def add(i):
        status, data = web("POST", "/api/add", {"name": f"Ghế {i}", "category": "NT", "price": "100",
                                                "years": "1", "condition": "tot"})
        if status != 200:
            errors.append(data)

    threads = [threading.Thread(target=add, args=(i,)) for i in range(25)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors
    items = ok(web("GET", "/api/items"))["items"]
    assert len({i["code"] for i in items}) == 25


def test_do_hieu_nang_o_luong_rieng(web, tmp_path, monkeypatch):
    full, quick = tmp_path / "docs" / "benchmark.md", tmp_path / "docs" / "benchmark_quick.md"
    monkeypatch.setattr(bench, "DEFAULT_SIZES", [100, 200, 300])
    monkeypatch.setattr(bench, "DEFAULT_OUTPUT", full)
    monkeypatch.setattr(bench, "QUICK_OUTPUT", quick)
    for body, target in (({}, quick), ({"full": True}, full)):
        assert not target.exists()
        assert ok(web("POST", "/api/bench", body))["running"] is True
        for _ in range(400):
            state = ok(web("GET", "/api/bench"))
            if not state["running"]:
                break
            time.sleep(0.05)
        assert state["error"] is None and "Cấu hình máy" in state["markdown"]
        assert target.exists()


def test_trang_web_tinh_co_du_tep():
    """GitHub Pages không liệt kê được thư mục, nên worker.js phải kê đúng mọi tệp Python và CSV cần tải."""
    text = (webui.WEB_DIR / "js" / "worker.js").read_text(encoding="utf-8")
    listed = set(re.findall(r'"((?:src|data)/[\w/]+\.(?:py|csv)|config\.json)"', text))
    wanted = {p.relative_to(ROOT).as_posix() for p in [*(ROOT / "src").glob("*.py"), *(ROOT / "data" / "seed").glob("*.csv")]}
    assert listed == wanted - {"src/__init__.py", "src/webui.py"} | {"config.json"}
    for path in [*listed, "index.html", ".nojekyll", *(f"src/web/pyodide/{n}" for n in (
            "pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"))]:
        assert (ROOT / path).is_file(), path
    page = (webui.WEB_DIR / "index.html").read_text(encoding="utf-8")
    assert not re.search(r'(?:href|src)="/', page)      # đường dẫn tương đối, vì trang nằm trong /tên-kho/src/web/


def test_goi_api_bang_chuoi_nhu_trong_trinh_duyet(tmp_path):
    from src.api import Api
    api = Api(new_store(tmp_path / "kho"))
    added = json.loads(api.respond_text("POST", "import", "{}", SAMPLE.read_bytes()))
    assert added["status"] == 200 and len(added["data"]["items"]) == 12
    assert json.loads(api.respond_text("GET", "item", '{"code": "ZZ9999"}'))["status"] == 400
