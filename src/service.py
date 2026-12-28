"""Các ca sử dụng dùng chung cho dòng lệnh (main.py) và giao diện (webui.py).

Mỗi hàm là một việc trọn vẹn của người bán: kiểm tra dữ liệu, gọi tác tử, ghi trong một giao dịch,
rồi giữ cho tệp chỉ mục khớp với cơ sở dữ liệu.
"""

from __future__ import annotations

import csv
import io
import math
import re
import sqlite3
from dataclasses import dataclass, field

from . import agent, db, indexer, planner, search
from .config import Config, Paths, load_config, make_paths, save_config
from .errors import AppError
from .fmt import money, parse_date
from .normalize import clean, fold
from .pricing import Factor, Suggestion, learn_factor, suggest_price

MAX_PRICE = 1_000_000_000     # giữ mọi giá vừa trường 4 byte của items.dat
MAX_YEARS = 100
MAX_TEXT = 2000
GIVEN, RECYCLED = "Đã tặng", "Đã tái chế"

# tên cột chấp nhận trong tệp CSV, sau khi bỏ dấu
CSV_COLUMNS = {
    "name": ("name", "ten"),
    "description": ("description", "mo ta"),
    "category": ("category", "nhom hang", "nhom"),
    "condition": ("condition", "tinh trang"),
    "buy_price": ("buy_price", "gia mua"),
    "years_used": ("years_used", "so nam", "so nam da dung"),
    "usable": ("usable", "dung duoc", "con dung duoc"),
}
CSV_OPTIONAL = {"description", "usable"}


# ---------- kiểm tra dữ liệu nhập ----------

def parse_price(value: object, label: str = "Giá", minimum: int = 1) -> int:
    """Đọc giá tiền nguyên; nhận cả 2.500 và 2,500. [Phụ trợ · O(1)]"""
    text = str(value if value is not None else "").strip()
    if re.fullmatch(r"-?\d{1,3}([.,]\d{3})+", text):
        text = re.sub(r"[.,]", "", text)
    if not re.fullmatch(r"-?\d{1,18}", text):
        raise AppError(f"{label} '{text}' phải là số nguyên, ví dụ 2500")
    number = int(text)
    if number < minimum:
        raise AppError(f"{label} phải lớn hơn 0" if minimum == 1 else f"{label} không được âm")
    if number > MAX_PRICE:
        raise AppError(f"{label} không được quá {money(MAX_PRICE)}")
    return number


def parse_range(low: object, high: object) -> tuple[int | None, int | None]:
    """Đọc khoảng giá để lọc, bỏ trống nghĩa là không giới hạn. [Phụ trợ · O(1)]"""
    first = None if low in (None, "") else parse_price(low, "Giá tối thiểu", 0)
    last = None if high in (None, "") else parse_price(high, "Giá tối đa", 0)
    if first is not None and last is not None and first > last:
        raise AppError("Giá tối thiểu đang lớn hơn giá tối đa")
    return first, last


def parse_number(value: object, label: str, high: float, positive: bool = False) -> float:
    """Đọc số thập phân; nhận cả 0,5 và 0.5. [Phụ trợ · O(1)]"""
    text = str(value if value is not None else "").strip().replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        raise AppError(f"{label} '{text}' phải là một số, ví dụ 0,5") from None
    if not math.isfinite(number) or number < 0 or number > high or (positive and number == 0):
        low = "lớn hơn 0" if positive else "từ 0"
        raise AppError(f"{label} phải {low} và không quá {high:g}")
    return number


def parse_bool(value: object, default: bool = True) -> bool:
    """Đọc giá trị có/không trong CSV hoặc JSON. [Phụ trợ · O(1)]"""
    if isinstance(value, bool):
        return value
    text = fold(str(value if value is not None else ""))
    if not text:
        return default
    if text in ("1", "yes", "true", "co", "x", "con", "dung duoc"):
        return True
    if text in ("0", "no", "false", "khong", "hong"):
        return False
    raise AppError(f"Cột 'usable' chỉ nhận 1 (dùng được) hoặc 0 (hỏng), không nhận '{value}'")


def parse_text(value: object, label: str, required: bool = False) -> str:
    """Làm sạch tên và mô tả. [Phụ trợ · O(độ dài)]"""
    text = clean(value or "")
    if required and not text:
        raise AppError(f"{label} không được để trống")
    if len(text) > MAX_TEXT:
        raise AppError(f"{label} dài quá {MAX_TEXT} chữ")
    return text


# ---------- kết quả trả về ----------

@dataclass
class Added:
    """Kết quả nhập hoặc sửa một món."""

    item: sqlite3.Row
    suggestion: Suggestion
    decision: agent.Decision
    factor: Factor
    custom_price: bool = False


@dataclass
class PlanResult:
    """Kết quả lập kế hoạch bằng hai cách."""

    limit: int
    candidates: int
    greedy: planner.Plan
    exact: planner.Plan | None = None
    exact_skipped: str | None = None


@dataclass
class Report:
    """Số liệu báo cáo tiền thu và hệ số thị trường."""

    rows: list[sqlite3.Row] = field(default_factory=list)
    counts: dict[int, int] = field(default_factory=dict)
    given: int = 0
    recycled: int = 0
    sold: int = 0
    income: int = 0
    factors: list[tuple[sqlite3.Row, Factor]] = field(default_factory=list)


class Store:
    """Một kho đồ đang mở: kết nối cơ sở dữ liệu, cấu hình và tệp chỉ mục."""

    def __init__(self, data_dir: str | None = None) -> None:
        """Mở kho; lần đầu sẽ tự tạo app.db và nạp bảng tri thức. [Ch.15 · O(số dòng CSV)]"""
        self.paths: Paths = make_paths(data_dir)
        self.cfg: Config = load_config(self.paths)
        self.conn: sqlite3.Connection = db.connect(self.paths)

    def close(self) -> None:
        """Đóng kết nối cơ sở dữ liệu. [Ch.15 · O(1)]"""
        self.conn.close()

    def __enter__(self) -> "Store":
        """Dùng với câu lệnh with. [Phụ trợ · O(1)]"""
        return self

    def __exit__(self, *_exc) -> None:
        """Đóng kho khi ra khỏi with. [Phụ trợ · O(1)]"""
        self.close()

    # ---------- FR1, FR2, FR3: nhập món, gợi ý giá và cách xử lý ----------

    def suggest(self, category: str, price: object, years: object, condition: str,
                broken: bool = False) -> tuple[Suggestion, agent.Decision, Factor]:
        """Tính giá và cách xử lý mà không ghi gì, dùng để xem trước. [Ch.20 · O(1)]"""
        cat = db.find_category(self.conn, category)
        cond = db.find_condition(self.conn, condition)
        return self._think(cat, cond, parse_price(price, "Giá mua"),
                           parse_number(years, "Số năm đã dùng", MAX_YEARS), not broken)

    def _think(self, cat: sqlite3.Row, cond: sqlite3.Row, price: int, years: float,
               usable: bool) -> tuple[Suggestion, agent.Decision, Factor]:
        """Bước suy luận rồi quyết định của tác tử cho một món. [Ch.20 · O(1)]"""
        factor = learn_factor(self.conn, cat["id"], self.cfg)
        suggestion = suggest_price(price, years, cat["yearly_dep"], cond["factor"], factor.value, self.cfg)
        worst = min(db.conditions(self.conn), key=lambda r: r["factor"])
        decision = agent.decide(agent.Situation(
            agent.INTAKE, usable=usable, condition=cond["name"],
            worst_condition=cond["id"] == worst["id"], suggestion=suggestion), self.cfg)
        return suggestion, decision, factor

    def add(self, name: str, category: str, price: object, years: object, condition: str,
            description: str = "", broken: bool = False, ask: object = None,
            day: str | None = None) -> Added:
        """Nhập một món (luồng A): kiểm tra, định giá, chọn cách xử lý, ghi ba bảng. [Ch.15 · O(log N)]"""
        with db.transaction(self.conn):
            added = self._insert(name, category, price, years, condition, description, broken, ask, day)
        indexer.mark_stale(self.paths)
        return added

    def _insert(self, name: str, category: str, price: object, years: object, condition: str,
                description: str, broken: bool, ask: object, day: str | None) -> Added:
        """Ghi items, listings và price_history; nơi gọi mở sẵn giao dịch. [Ch.15 · O(log N)]"""
        name = parse_text(name, "Tên món", required=True)
        description = parse_text(description, "Mô tả")
        cat = db.find_category(self.conn, category)
        cond = db.find_condition(self.conn, condition)
        buy_price = parse_price(price, "Giá mua")
        years = parse_number(years, "Số năm đã dùng", MAX_YEARS)
        asking = None if ask in (None, "") else parse_price(ask, "Giá tự đặt")
        day = parse_date(day)
        suggestion, decision, factor = self._think(cat, cond, buy_price, years, not broken)
        code = db.next_code(self.conn, cat)
        item_id = self.conn.execute(
            "INSERT INTO items(code, name, description, category_id, condition_id, buy_price, "
            "years_used, usable, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (code, name, description, cat["id"], cond["id"], buy_price, years, int(not broken), day)).lastrowid
        current = asking or suggestion.price
        reason = decision.reason + (f"; người bán tự đặt giá {money(asking)}" if asking else "")
        review = agent.next_review_date(self.cfg, day) if decision.status == db.SELLING else None
        self.conn.execute("INSERT INTO listings VALUES (?,?,?,?,?,?,?)",
                          (item_id, decision.status, suggestion.base_price, current,
                           min(suggestion.floor, current), review, reason))
        db.add_history(self.conn, item_id, day, None, current, reason)
        return Added(db.get_item(self.conn, code), suggestion, decision, factor, bool(asking))

    def import_csv(self, content: bytes, day: str | None = None) -> list[Added]:
        """Nhập hàng loạt từ CSV trong một giao dịch: một dòng sai thì không nhập dòng nào. [Ch.15 · O(số dòng × log N)]"""
        rows = _read_items_csv(content)
        added, errors = [], []
        try:
            with db.transaction(self.conn):
                for line, row in rows:
                    try:
                        added.append(self._insert(row["name"], row["category"], row["buy_price"],
                                                  row["years_used"], row["condition"], row["description"],
                                                  not parse_bool(row["usable"]), None, day))
                    except AppError as exc:
                        errors.append(f"dòng {line}: {exc}")
                if errors:
                    raise AppError("Chưa nhập món nào vì tệp có lỗi:\n  " + "\n  ".join(errors[:20]) + (
                        f"\n  và {len(errors) - 20} lỗi khác" if len(errors) > 20 else ""))
        finally:
            indexer.mark_stale(self.paths)
        return added

    # ---------- sửa món đồ và trạng thái ----------

    def edit(self, code: str, *, name: str | None = None, description: str | None = None,
             category: str | None = None, condition: str | None = None, price: object = None,
             years: object = None, broken: bool | None = None, ask: object = None,
             status: int | None = None, day: str | None = None) -> Added:
        """Sửa thông tin, giá tự đặt hoặc cách xử lý; chỉ đổi những gì được truyền vào. [Ch.15 · O(log N)]

        Đổi giá mua, số năm, tình trạng, nhóm hàng hoặc còn dùng được thì tính lại giá gợi ý.
        Đổi nhóm hàng thì cấp mã nhãn mới, vì hai chữ đầu của mã là nhóm hàng.
        """
        day = parse_date(day)
        before = indexer.before_write(self.paths)
        with db.transaction(self.conn):
            item = self._require(code)
            facts_changed = any(v is not None for v in (category, condition, price, years, broken))
            if item["status"] == db.FINISHED and (facts_changed or ask not in (None, "") or status):
                raise AppError(f"{item['code']} đã xong, chỉ còn sửa được tên và mô tả")
            if status is not None and status not in (db.SELLING, db.TO_DONATE, db.TO_RECYCLE):
                raise AppError("Cách xử lý phải là bán, tặng hoặc tái chế")
            cat = db.find_category(self.conn, category if category is not None else item["prefix"])
            cond = db.find_condition(self.conn, condition if condition is not None else item["condition"])
            buy_price = item["buy_price"] if price is None else parse_price(price, "Giá mua")
            used = item["years_used"] if years is None else parse_number(years, "Số năm đã dùng", MAX_YEARS)
            usable = bool(item["usable"]) if broken is None else not broken
            new_code = item["code"] if cat["id"] == item["category_id"] else db.next_code(self.conn, cat)
            new_name = item["name"] if name is None else parse_text(name, "Tên món", required=True)
            new_desc = item["description"] if description is None else parse_text(description, "Mô tả")
            self.conn.execute(
                "UPDATE items SET code=?, name=?, description=?, category_id=?, condition_id=?, "
                "buy_price=?, years_used=?, usable=? WHERE id=?",
                (new_code, new_name, new_desc, cat["id"], cond["id"], buy_price, used, int(usable), item["id"]))
            suggestion, decision, factor = self._think(cat, cond, buy_price, used, usable)
            asking = None if ask in (None, "") else parse_price(ask, "Giá tự đặt")
            if facts_changed or asking or status is not None:
                self._relist(item, suggestion, decision, facts_changed, asking, status, day)
            result = Added(db.get_item(self.conn, new_code), suggestion, decision, factor, bool(asking))
        only_price = (new_code, new_name, new_desc, cond["id"]) == (
            item["code"], item["name"], item["description"], item["condition_id"])
        if only_price:
            now = result.item
            indexer.patch_cards(self.paths, before, [
                (new_code, now["current_price"], now["floor_price"], now["status"])])
        else:
            indexer.mark_stale(self.paths)
        return result

    def _relist(self, item: sqlite3.Row, suggestion: Suggestion, decision: agent.Decision,
                facts_changed: bool, asking: int | None, status: int | None, day: str) -> None:
        """Cập nhật listings và lịch sử giá sau khi sửa món. [Ch.15 · O(log N)]"""
        new_status = status or (decision.status if facts_changed else item["status"])
        base = suggestion.base_price if facts_changed else item["base_price"]
        floor = suggestion.floor if facts_changed else item["floor_price"]
        current = asking or (suggestion.price if facts_changed else item["current_price"])
        parts = [f"sửa thông tin; {decision.reason}"] if facts_changed else []
        if asking:
            parts.append(f"người bán tự đặt giá {money(asking)}")
        if status:
            parts.append(f"người bán chọn {('bán', 'tặng', 'tái chế')[status - 1]}")
        reason = "; ".join(parts)
        db.set_listing(self.conn, item["id"], status=new_status, base_price=base, current_price=current,
                       floor_price=min(floor, current), reason=reason,
                       next_review=agent.next_review_date(self.cfg, day) if new_status == db.SELLING else None)
        db.add_history(self.conn, item["id"], day, item["current_price"], current, reason)

    # ---------- FR5, FR6, FR7: tìm kiếm và tra mã ----------

    def find(self, keyword: str, *, min_price: object = None, max_price: object = None,
             category: str | None = None, status: int | None = db.SELLING,
             sort: str = "score") -> search.SearchResult:
        """Tìm món theo từ khóa ba thứ tiếng, có lọc và sắp xếp. [Ch.8 · O(log V + df + k log k)]"""
        low, high = parse_range(min_price, max_price)
        cat = db.find_category(self.conn, category)["id"] if category else None
        return search.search(self.conn, self.paths, keyword, min_price=low, max_price=high,
                             category_id=cat, status=status, sort=sort)

    def show(self, code: str) -> tuple[sqlite3.Row, list[sqlite3.Row], int]:
        """Tra mã nhãn bằng tệp băm, rồi lấy chi tiết và lịch sử giá. [Ch.14 · trung bình O(1)]"""
        code = clean(code).upper()
        card, probes = search.find_card(self.conn, self.paths, code)
        if card is None:
            raise AppError(f"Không có món nào mang mã {code}")
        item = self._require(code)
        return item, db.price_history(self.conn, item["id"]), probes

    def _require(self, code: str) -> sqlite3.Row:
        """Lấy món theo mã, không có thì báo lỗi. [Ch.15 · O(log N)]"""
        code = clean(code).upper()
        item = db.get_item(self.conn, code)
        if item is None:
            raise AppError(f"Không có món nào mang mã {code}")
        return item

    # ---------- FR8, FR14: rà soát ----------

    def review(self, day: str | None = None, dry_run: bool = False) -> agent.ReviewResult:
        """Rà soát các món đến hạn, `dry_run` chỉ xem trước. [Ch.20 · O(d log N)]"""
        return agent.run_review(self.conn, self.paths, self.cfg, parse_date(day), dry_run)

    def set_move_out(self, day: str | None) -> None:
        """Đặt hoặc bỏ hạn dọn nhà (FR14). [Ch.20 · O(1)]"""
        self.cfg.move_out_date = parse_date(day) if day else None
        save_config(self.paths, self.cfg)

    def set_language(self, language: str) -> None:
        """Đổi tiếng của giao diện và nhớ cho lần mở sau. [Phụ trợ · O(1)]"""
        self.cfg.language = language
        save_config(self.paths, self.cfg)

    # ---------- FR9, FR13: kế hoạch thanh lý ----------

    def plan(self, hours: object, exact: bool = False) -> PlanResult:
        """Chọn món nên bán trong số giờ cho trước. [Ch.20 · O(n log n), thêm O(2^n) khi vét cạn]"""
        limit = int(round(parse_number(hours, "Số giờ", 1000, positive=True) * 60))
        jobs = [planner.Job(r["code"], r["name"], r["current_price"], r["sell_minutes"])
                for r in db.list_items(self.conn, db.SELLING)]
        result = PlanResult(limit, len(jobs), planner.greedy(jobs, limit))
        if exact:
            most = self.cfg.exact_max_items
            if len(jobs) > most:
                result.exact_skipped = (f"có {len(jobs)} món đang bán, vét cạn chỉ chạy khi có tối đa "
                                        f"{most} món vì số trạng thái tăng gấp đôi theo từng món")
            else:
                result.exact = planner.exhaustive(jobs, limit)
        return result

    # ---------- FR11, FR12: ghi nhận và báo cáo ----------

    def sell(self, code: str, price: object, day: str | None = None) -> tuple[sqlite3.Row, Factor, Factor]:
        """Ghi món đã bán, trả về món và hệ số thị trường trước, sau. [Ch.15, Ch.20 · O(log N)]"""
        sold_price = parse_price(price, "Giá bán", 0)
        before = indexer.before_write(self.paths)
        with db.transaction(self.conn):
            item = self._require(code)
            day = self._closing_day(item, day)
            old = learn_factor(self.conn, item["category_id"], self.cfg)
            self.conn.execute("INSERT INTO sales VALUES (?,?,?)", (item["id"], sold_price, day))
            db.set_listing(self.conn, item["id"], status=db.FINISHED, next_review=None,
                           reason=f"Đã bán {money(sold_price)} NT$ ngày {day}")
            new = learn_factor(self.conn, item["category_id"], self.cfg)
            result = db.get_item(self.conn, item["code"])
        self._patch_one(before, result)
        return result, old, new

    def finish(self, code: str, day: str | None = None) -> sqlite3.Row:
        """Ghi món đã tặng hoặc đã tái chế, tùy trạng thái đang chờ. [Ch.15 · O(log N)]"""
        before = indexer.before_write(self.paths)
        with db.transaction(self.conn):
            item = self._require(code)
            day = self._closing_day(item, day)
            if item["status"] == db.SELLING:
                raise AppError(f"{item['code']} đang bán. Nếu đã bán, hãy ghi món đã bán; nếu muốn cho đi, "
                               "hãy chuyển cách xử lý sang tặng hoặc tái chế trước")
            verb = GIVEN if item["status"] == db.TO_DONATE else RECYCLED
            db.set_listing(self.conn, item["id"], status=db.FINISHED, next_review=None,
                           reason=f"{verb} ngày {day}")
            result = db.get_item(self.conn, item["code"])
        self._patch_one(before, result)
        return result

    def _closing_day(self, item: sqlite3.Row, day: str | None) -> str:
        """Ngày kết thúc của món; chặn ghi nhận hai lần và ngày ghi rõ mà sớm hơn ngày nhập. [Phụ trợ · O(1)]

        Không ghi ngày thì lấy hôm nay. Món được nhập với ngày giả lập ở tương lai thì lấy ngày nhập.
        """
        if item["status"] == db.FINISHED:
            raise AppError(f"{item['code']} đã xong từ trước: {item['reason']}")
        chosen = parse_date(day)
        if chosen < item["created_at"]:
            if day:
                raise AppError(f"Ngày {chosen} sớm hơn ngày nhập món ({item['created_at']})")
            return item["created_at"]
        return chosen

    def _patch_one(self, before: tuple[int, int] | None, item: sqlite3.Row) -> None:
        """Sửa tại chỗ thẻ của một món trong items.dat. [Ch.14 · O(1)]"""
        indexer.patch_cards(self.paths, before, [
            (item["code"], item["current_price"], item["floor_price"], item["status"])])

    def report(self) -> Report:
        """Báo cáo tiền thu theo nhóm hàng và hệ số thị trường. [Ch.15 · O(N)]"""
        rows = db.report_rows(self.conn)
        done = dict(self.conn.execute(
            "SELECT CASE WHEN s.item_id IS NOT NULL THEN 'sold' "
            "            WHEN SUBSTR(l.reason, 1, ?) = ? THEN 'given' ELSE 'recycled' END AS kind, COUNT(*) "
            "FROM listings l LEFT JOIN sales s ON s.item_id = l.item_id "
            "WHERE l.status = 4 GROUP BY kind", (len(GIVEN), GIVEN)).fetchall())
        return Report(rows, db.status_counts(self.conn), done.get("given", 0), done.get("recycled", 0),
                      done.get("sold", 0), sum(r["income"] for r in rows),
                      [(c, learn_factor(self.conn, c["id"], self.cfg)) for c in db.categories(self.conn)])

    # ---------- FR4: chỉ mục ----------

    def rebuild_index(self) -> dict:
        """Lập lại chỉ mục ngay, không cần chờ tới lần tìm. [Ch.14 · O(L + V log V)]"""
        return indexer.build_index(self.conn, self.paths)


def _read_items_csv(content: bytes) -> list[tuple[int, dict]]:
    """Đọc CSV món đồ thành (số dòng, các cột); nhận dấu phẩy hoặc chấm phẩy. [Ch.14 · O(số dòng)]"""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise AppError("Tệp CSV phải lưu bằng UTF-8. Trong Excel, chọn Lưu thành rồi chọn "
                       "'CSV UTF-8 (Comma delimited)'") from None
    first = text.split("\n", 1)[0]
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=";" if first.count(";") > first.count(",") else ",")
    try:
        header = next(reader, [])
        position: dict[str, int] = {}
        for i, title in enumerate(header):
            for column, names in CSV_COLUMNS.items():
                if fold(title) in names:
                    position.setdefault(column, i)
        missing = [c for c in CSV_COLUMNS if c not in position and c not in CSV_OPTIONAL]
        if missing:
            raise AppError(f"Tệp CSV thiếu cột: {', '.join(missing)}. Xem mẫu ở data/seed/items.csv")
        rows = []
        for values in reader:
            if any(v.strip() for v in values):
                rows.append((reader.line_num, {
                    c: values[position[c]] if c in position and position[c] < len(values) else ""
                    for c in CSV_COLUMNS}))
    except csv.Error as exc:
        raise AppError(f"Tệp CSV sai định dạng ở dòng {reader.line_num}: {exc}") from None
    if not rows:
        raise AppError("Tệp CSV không có món nào")
    return rows
