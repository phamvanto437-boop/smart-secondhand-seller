"""Các đường dẫn /api/... của giao diện, không phụ thuộc cách gửi yêu cầu.

Dùng ở hai nơi: webui.py gọi qua HTTP khi chạy trên máy; js/worker.js gọi thẳng khi ứng dụng
chạy trong trình duyệt (GitHub Pages). Tệp này không chứa luật nào: mỗi đường dẫn chỉ gọi đúng
một hàm của service.Store, nên giao diện và dòng lệnh luôn cho cùng kết quả.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import traceback
from datetime import date
from typing import Any, Callable

from . import agent, bench, db, indexer
from .errors import AppError
from .planner import Plan, full_tree
from .service import Added, Store, parse_range
from .sorting import merge_sort

MAX_ROWS = 500          # số dòng tối đa gửi về giao diện mỗi lần
STATUS_CODES = {"ban": db.SELLING, "tang": db.TO_DONATE, "tai-che": db.TO_RECYCLE}
SAMPLES = {"sample": ("items.csv", "2026-12-28"), "demo": ("demo_items.csv", None)}


# ---------- đổi kết quả thành JSON ----------

def item_json(row: sqlite3.Row) -> dict:
    """Một món đồ dạng JSON. [Giao diện · O(1)]"""
    keys = ("code", "name", "description", "prefix", "category", "condition", "buy_price", "years_used",
            "created_at", "status", "base_price", "current_price", "floor_price", "next_review", "reason",
            "sold_price", "sold_at", "sell_minutes")
    return {**{k: row[k] for k in keys}, "usable": bool(row["usable"]),
            "condition_key": db.condition_key(row["condition"])}


def added_json(a: Added) -> dict:
    """Kết quả nhập hoặc sửa một món. [Giao diện · O(1)]"""
    return {"item": item_json(a.item), "suggestion": suggestion_json(a.suggestion, a.decision, a.factor),
            "custom_price": a.custom_price}


def suggestion_json(s, decision, factor) -> dict:
    """Giá gợi ý kèm cách xử lý và lý do. [Giao diện · O(1)]"""
    return {"price": s.price, "low": s.low, "high": s.high, "floor": s.floor, "formula": s.formula,
            "status": decision.status, "rule": decision.rule, "reason": decision.reason,
            "factor": factor.value, "factor_sales": factor.sales}


def plan_json(plan: Plan) -> dict:
    """Một phương án bán. [Giao diện · O(số món)]"""
    return {"money": plan.money, "minutes": plan.minutes, "steps": plan.steps,
            "jobs": [j._asdict() for j in plan.jobs]}


def factors_json(factors: list, minimum: int) -> list[dict]:
    """Hệ số thị trường của các nhóm hàng. [Giao diện · O(số nhóm)]"""
    return [{"prefix": c["prefix"], "category": c["name"], "value": f.value, "sales": f.sales,
             "average": f.average, "learned": f.sales >= minimum} for c, f in factors]


# ---------- các đường dẫn API ----------

class Api:
    """Bảng đường dẫn API; mỗi hàm nhận (kho, tham số) và trả về dữ liệu JSON."""

    def __init__(self, data_dir: str | None) -> None:
        """Ghi nhớ kho cần mở và chuẩn bị chỗ chứa kết quả đo hiệu năng. [Giao diện · O(1)]"""
        self.data_dir = data_dir
        self.lock = threading.Lock()   # mỗi lúc chỉ một yêu cầu đụng tới dữ liệu
        self.bench: dict[str, Any] = {"running": False, "log": [], "markdown": None, "error": None}
        self.routes: dict[tuple[str, str], Callable[[Store, dict], Any]] = {
            ("GET", "bootstrap"): self.bootstrap, ("GET", "overview"): self.overview,
            ("GET", "items"): self.items, ("GET", "item"): self.item,
            ("POST", "preview"): self.preview, ("POST", "add"): self.add, ("POST", "edit"): self.edit,
            ("POST", "sold"): self.sold, ("POST", "done"): self.done,
            ("POST", "import"): self.import_csv, ("POST", "import-sample"): self.import_sample,
            ("GET", "review"): self.review_preview, ("POST", "review"): self.review_run,
            ("POST", "move-out"): self.move_out, ("POST", "language"): self.language, ("GET", "plan"): self.plan,
            ("GET", "report"): self.report, ("GET", "index"): self.index_info,
            ("POST", "index"): self.index_build, ("GET", "bench"): self.bench_state,
            ("POST", "bench"): self.bench_start,
        }

    def call(self, method: str, name: str, params: dict) -> Any:
        """Gọi một đường dẫn, mở kho riêng cho từng yêu cầu. [Giao diện · tùy đường dẫn]"""
        handler = self.routes.get((method, name))
        if handler is None:
            raise AppError(f"Không có đường dẫn {method} /api/{name}")
        with self.lock, Store(self.data_dir) as store:
            return handler(store, params)

    def respond(self, method: str, name: str, params: dict) -> tuple[int, Any]:
        """Gọi API và đổi mọi lỗi thành (mã trạng thái, thông báo cho người dùng). [Giao diện · tùy đường dẫn]"""
        try:
            return 200, self.call(method, name, params)
        except AppError as exc:
            return 400, {"error": str(exc)}
        except sqlite3.OperationalError as exc:
            return 503, {"error": f"Cơ sở dữ liệu đang bận ({exc}). Đóng chương trình khác đang mở app.db rồi thử lại."}
        except Exception as exc:
            traceback.print_exc()
            return 500, {"error": f"Lỗi ngoài dự kiến: {exc}. Chi tiết nằm ở cửa sổ lệnh."}

    def respond_text(self, method: str, name: str, params: str, body: bytes | None = None) -> str:
        """Bản nhận và trả chuỗi JSON, dùng khi chạy trong trình duyệt. [Giao diện · tùy đường dẫn]"""
        values = json.loads(params)
        if body is not None:
            values["_body"] = bytes(body)
        status, data = self.respond(method, name, values)
        return json.dumps({"status": status, "data": data}, ensure_ascii=False)

    def bootstrap(self, store: Store, _p: dict) -> dict:
        """Dữ liệu cần khi mở giao diện: nhóm hàng, tình trạng, ngưỡng. [Ch.15 · O(1)]"""
        return {"today": date.today().isoformat(), "move_out_date": store.cfg.move_out_date,
                "language": store.cfg.language, "exact_max": store.cfg.exact_max_items, "review_days": store.cfg.review_days,
                "rush_days": store.cfg.rush_review_days, "rush_window": store.cfg.rush_window_days,
                "factor_min_sales": store.cfg.factor_min_sales,
                "factor_range": [store.cfg.factor_min, store.cfg.factor_max],
                "categories": [dict(r) for r in db.categories(store.conn)],
                "conditions": [{**dict(r), "key": db.condition_key(r["name"])} for r in db.conditions(store.conn)]}

    def overview(self, store: Store, _p: dict) -> dict:
        """Việc cần làm hôm nay và tình hình kho. [Ch.15 · O(N)]"""
        today = date.today().isoformat()
        percept = agent.perceive(store.conn, store.cfg, today)
        report = store.report()
        selling = db.list_items(store.conn, db.SELLING)
        return {"today": today, "move_out_date": store.cfg.move_out_date, "days_left": percept.days_left,
                "rush": percept.rush, "cycle": percept.cycle, "counts": report.counts,
                "due": [item_json(r) for r in percept.due],
                "next_review": min((r["next_review"] for r in selling if r["next_review"]), default=None),
                "waiting": [item_json(r) for s in (db.TO_DONATE, db.TO_RECYCLE)
                            for r in db.list_items(store.conn, s)],
                "selling_value": sum(r["current_price"] for r in selling), "income": report.income,
                "sold": report.sold, "given": report.given, "recycled": report.recycled}

    def items(self, store: Store, p: dict) -> dict:
        """Danh sách món; có từ khóa thì tìm bằng tệp chỉ mục. [Ch.8 · O(log V + df + k log k)]"""
        status = int(p["status"]) if p.get("status") in ("1", "2", "3", "4") else None
        keyword, info = (p.get("q") or "").strip(), None
        if keyword:
            r = store.find(keyword, min_price=p.get("min"), max_price=p.get("max"), category=p.get("cat"),
                           status=status, sort=p.get("sort") or "score")
            info = {"expansions": r.expansions, "folded": r.folded, "rebuilt": r.rebuilt,
                    "millis": round(r.millis, 2), "steps": r.vocab_steps}
            count = len(r.hits)
            rows = [db.get_item(store.conn, h.card.code) for h in r.hits[:MAX_ROWS]]
        else:
            low, high = parse_range(p.get("min"), p.get("max"))
            cat = db.find_category(store.conn, p["cat"])["id"] if p.get("cat") else None
            rows = [r for r in db.list_items(store.conn, status, cat)
                    if (low is None or r["current_price"] >= low) and (high is None or r["current_price"] <= high)]
            if p.get("sort") == "price":
                rows = merge_sort(rows, key=lambda r: (r["current_price"], r["code"]))
            count, rows = len(rows), rows[:MAX_ROWS]
        first = db.first_prices(store.conn)
        return {"items": [{**item_json(r), "first_price": first.get(r["id"])} for r in rows], "count": count,
                "total": sum(db.status_counts(store.conn).values()), "search": info}

    def item(self, store: Store, p: dict) -> dict:
        """Chi tiết một món, tra mã bằng tệp băm. [Ch.14 · trung bình O(1)]"""
        row, history, probes = store.show(p.get("code") or "")
        suggestion = store.suggest(row["prefix"], row["buy_price"], row["years_used"], row["condition"],
                                   not row["usable"])
        return {"item": item_json(row), "history": [dict(h) for h in history], "probes": probes,
                "suggestion": suggestion_json(*suggestion)}

    def preview(self, store: Store, p: dict) -> dict:
        """Giá gợi ý khi đang điền biểu mẫu, chưa ghi gì. [Ch.20 · O(1)]"""
        return suggestion_json(*store.suggest(p.get("category"), p.get("price"), p.get("years"),
                                              p.get("condition"), bool(p.get("broken"))))

    def add(self, store: Store, p: dict) -> dict:
        """Nhập một món (FR1). [Ch.15 · O(log N)]"""
        return added_json(store.add(p.get("name"), p.get("category"), p.get("price"), p.get("years"),
                                    p.get("condition"), p.get("description") or "", bool(p.get("broken")),
                                    p.get("ask"), p.get("date")))

    def edit(self, store: Store, p: dict) -> dict:
        """Sửa một món; chỉ những mục có trong yêu cầu mới bị đổi. [Ch.15 · O(log N)]"""
        action = p.get("action")
        if action is not None and action not in STATUS_CODES:
            raise AppError("Cách xử lý phải là bán, tặng hoặc tái chế")
        keys = ("name", "description", "category", "condition", "price", "years", "broken", "ask")
        return added_json(store.edit(p.get("code") or "", status=STATUS_CODES.get(action),
                                     **{k: p[k] for k in keys if k in p}))

    def sold(self, store: Store, p: dict) -> dict:
        """Ghi món đã bán (FR11, FR12). [Ch.15 · O(log N)]"""
        item, old, new = store.sell(p.get("code") or "", p.get("price"), p.get("date"))
        return {"item": item_json(item), "old_factor": old.value, "new_factor": new.value, "sales": new.sales}

    def done(self, store: Store, p: dict) -> dict:
        """Ghi món đã tặng hoặc đã tái chế (FR11). [Ch.15 · O(log N)]"""
        return {"item": item_json(store.finish(p.get("code") or "", p.get("date")))}

    def import_csv(self, store: Store, p: dict) -> dict:
        """Nhập CSV người dùng chọn (FR1). [Ch.15 · O(số dòng × log N)]"""
        return {"items": [added_json(a) for a in store.import_csv(p["_body"], p.get("date"))]}

    def import_sample(self, store: Store, p: dict) -> dict:
        """Nạp 12 món mẫu của đặc tả hoặc kho demo hơn 100 món. [Ch.15 · O(số dòng × log N)]"""
        if p.get("which") not in SAMPLES:
            raise AppError("Không có bộ dữ liệu này")
        name, day = SAMPLES[p["which"]]
        content = (store.paths.seed / name).read_bytes()
        return {"items": [added_json(a) for a in store.import_csv(content, p.get("date") or day)]}

    def _review_json(self, store: Store, r: agent.ReviewResult) -> dict:
        """Kết quả rà soát dạng JSON. [Giao diện · O(số món đến hạn)]"""
        p = r.percept
        return {"today": p.today, "cycle": p.cycle, "rush": p.rush, "days_left": p.days_left,
                "changes": [{"code": i["code"], "name": i["name"], "old": i["current_price"], "new": d.price,
                             "floor": i["floor_price"], "rule": d.rule, "status": d.status, "reason": d.reason}
                            for i, d in r.changes],
                "factors": factors_json(r.factors, store.cfg.factor_min_sales)}

    def review_preview(self, store: Store, p: dict) -> dict:
        """Xem trước lần rà soát ở một ngày bất kỳ, không ghi gì. [Ch.20 · O(d)]"""
        return self._review_json(store, store.review(p.get("date"), dry_run=True))

    def review_run(self, store: Store, p: dict) -> dict:
        """Chạy rà soát và ghi giá mới (FR8). [Ch.20 · O(d log N)]"""
        return self._review_json(store, store.review(p.get("date")))

    def move_out(self, store: Store, p: dict) -> dict:
        """Đặt hoặc bỏ hạn dọn nhà (FR14). [Ch.20 · O(1)]"""
        store.set_move_out(p.get("date") or None)
        left, rush, cycle = agent.review_schedule(store.cfg, date.today().isoformat())
        return {"move_out_date": store.cfg.move_out_date, "days_left": left, "rush": rush, "cycle": cycle}

    def language(self, store: Store, p: dict) -> dict:
        """Đổi tiếng của giao diện. [Giao diện · O(1)]"""
        store.set_language(p.get("language"))
        return {"language": store.cfg.language}

    def plan(self, store: Store, p: dict) -> dict:
        """Kế hoạch bán trong số giờ có hạn (FR9, FR13). [Ch.20 · O(n log n) hoặc O(2^n)]"""
        r = store.plan(p.get("hours"), p.get("exact") == "1")
        return {"limit": r.limit, "candidates": r.candidates, "greedy": plan_json(r.greedy),
                "exact": plan_json(r.exact) if r.exact else None, "exact_skipped": r.exact_skipped,
                "full_tree": full_tree(r.candidates) if r.exact else None}

    def report(self, store: Store, _p: dict) -> dict:
        """Báo cáo tiền thu và hệ số thị trường (FR11, FR12). [Ch.15 · O(N)]"""
        r = store.report()
        return {"rows": [dict(row) for row in r.rows], "counts": r.counts, "given": r.given,
                "recycled": r.recycled, "sold": r.sold, "income": r.income,
                "factors": factors_json(r.factors, store.cfg.factor_min_sales)}

    def index_info(self, store: Store, _p: dict) -> dict:
        """Tình trạng bốn tệp chỉ mục (FR4). [Ch.14 · O(1)]"""
        return {"meta": indexer.read_meta(store.paths), "stale": indexer.why_stale(store.paths)}

    def index_build(self, store: Store, _p: dict) -> dict:
        """Lập lại chỉ mục (FR4). [Ch.14 · O(L + V log V)]"""
        return {"meta": store.rebuild_index(), "stale": None}

    def bench_state(self, _store: Store, _p: dict) -> dict:
        """Tiến độ và kết quả đo hiệu năng. [Giao diện · O(1)]"""
        return dict(self.bench)

    def bench_start(self, _store: Store, p: dict) -> dict:
        """Chạy đo hiệu năng ở luồng riêng để giao diện không bị treo (FR10). [Ch.9 · tùy cỡ dữ liệu]"""
        if self.bench["running"]:
            raise AppError("Đang đo rồi, hãy chờ xong")
        full = bool(p.get("full"))
        sizes = bench.DEFAULT_SIZES if full else bench.DEFAULT_SIZES[:2]
        target = bench.DEFAULT_OUTPUT if full else bench.QUICK_OUTPUT
        self.bench = {"running": True, "log": [], "markdown": None, "error": None}
        state = self.bench

        def work() -> None:
            """Đo rồi ghi kết quả vào thư mục docs. [Ch.9 · tùy cỡ dữ liệu]"""
            try:
                text = bench.to_markdown(bench.run(sizes, state["log"].append))
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
                state["markdown"] = text
            except Exception as exc:  # luồng riêng: phải báo lỗi về giao diện thay vì chết lặng
                traceback.print_exc()
                state["error"] = str(exc)
            finally:
                state["running"] = False

        threading.Thread(target=work, daemon=True).start()
        return dict(state)
