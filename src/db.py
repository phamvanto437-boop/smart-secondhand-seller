"""Cơ sở dữ liệu SQLite: lược đồ, nạp bảng tri thức, giao dịch và các truy vấn (Ch.15, mục 7.3)."""

from __future__ import annotations

import csv
import secrets
import sqlite3
import struct
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .config import Paths
from .errors import AppError
from .normalize import clean, fold

SELLING, TO_DONATE, TO_RECYCLE, FINISHED = 1, 2, 3, 4

SCHEMA = """
CREATE TABLE categories(
  id INTEGER PRIMARY KEY, prefix TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
  yearly_dep REAL NOT NULL CHECK(yearly_dep BETWEEN 0 AND 1),
  sell_minutes INTEGER NOT NULL);
CREATE TABLE conditions(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, factor REAL NOT NULL);
CREATE TABLE items(
  id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL, description TEXT DEFAULT '',
  category_id INTEGER NOT NULL REFERENCES categories(id),
  condition_id INTEGER NOT NULL REFERENCES conditions(id),
  buy_price INTEGER NOT NULL CHECK(buy_price > 0),
  years_used REAL NOT NULL CHECK(years_used >= 0),
  usable INTEGER NOT NULL DEFAULT 1 CHECK(usable IN (0, 1)),
  created_at TEXT NOT NULL);
CREATE TABLE listings(
  item_id INTEGER PRIMARY KEY REFERENCES items(id),
  status INTEGER NOT NULL CHECK(status BETWEEN 1 AND 4),
  base_price INTEGER NOT NULL, current_price INTEGER NOT NULL,
  floor_price INTEGER NOT NULL, next_review TEXT, reason TEXT NOT NULL);
CREATE TABLE price_history(
  id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES items(id),
  changed_at TEXT NOT NULL, old_price INTEGER, new_price INTEGER NOT NULL,
  reason TEXT NOT NULL);
CREATE TABLE sales(
  item_id INTEGER PRIMARY KEY REFERENCES items(id),
  sold_price INTEGER NOT NULL CHECK(sold_price >= 0), sold_at TEXT NOT NULL);
CREATE TABLE aliases(
  group_id INTEGER NOT NULL, term TEXT NOT NULL UNIQUE,
  lang TEXT NOT NULL CHECK(lang IN ('zh', 'en', 'vi')));
CREATE INDEX idx_items_category ON items(category_id);
CREATE INDEX idx_listings_review ON listings(status, next_review);
CREATE VIEW v_report AS
  SELECT c.name AS category, COUNT(i.id) AS total_items,
         COUNT(s.item_id) AS sold_items,
         COALESCE(SUM(s.sold_price), 0) AS income,
         ROUND(AVG(1.0 * s.sold_price / l.base_price), 2) AS sold_ratio
  FROM categories c
  JOIN items i ON i.category_id = c.id
  JOIN listings l ON l.item_id = i.id
  LEFT JOIN sales s ON s.item_id = i.id
  GROUP BY c.id;
"""

ITEM_QUERY = """
SELECT i.id, i.code, i.name, i.description, i.category_id, c.prefix, c.name AS category,
       c.yearly_dep, c.sell_minutes, i.condition_id, k.name AS condition, k.factor AS condition_factor,
       i.buy_price, i.years_used, i.usable, i.created_at,
       l.status, l.base_price, l.current_price, l.floor_price, l.next_review, l.reason,
       s.sold_price, s.sold_at
FROM items i
JOIN categories c ON c.id = i.category_id
JOIN conditions k ON k.id = i.condition_id
JOIN listings l ON l.item_id = i.id
LEFT JOIN sales s ON s.item_id = i.id
"""


# ---------- kết nối ----------

def connect(paths: Paths) -> sqlite3.Connection:
    """Mở app.db, bật kiểm tra khóa ngoại, tạo bảng khi chạy lần đầu, nạp tri thức. [Ch.15 · O(số dòng CSV)]"""
    paths.data.mkdir(parents=True, exist_ok=True)
    try:
        conn = sqlite3.connect(paths.db, timeout=15, isolation_level=None, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        exists = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'v_report'").fetchone()
    except sqlite3.DatabaseError as exc:
        raise AppError(f"Không mở được {paths.db}: {exc}. Nếu tệp đã hỏng, hãy chép bản sao lưu "
                       "vào đây, hoặc đổi tên tệp để tạo kho mới.") from None
    if not exists:
        _create_schema(conn)
    sync_knowledge(conn, paths.seed)
    return conn


def _create_schema(conn: sqlite3.Connection) -> None:
    """Tạo 7 bảng, 2 chỉ mục và 1 view trong một giao dịch. [Ch.15 · O(1)]

    application_id là một số ngẫu nhiên riêng cho mỗi tệp app.db, để tệp chỉ mục nhận ra
    khi cơ sở dữ liệu bị thay bằng một tệp khác.
    """
    with transaction(conn):
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'v_report'").fetchone():
            return
        for statement in SCHEMA.split(";"):
            if statement.strip():
                conn.execute(statement)
        conn.execute(f"PRAGMA application_id = {secrets.randbelow(2**31 - 1) + 1}")


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[None]:
    """Gói nhiều lệnh ghi thành một giao dịch: lỗi ở đâu cũng hoàn lại tất cả. [Ch.15 · O(1)]"""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def file_signature(db_path: Path) -> tuple[int, int] | None:
    """Đọc (mã tệp, bộ đếm thay đổi) ngay trong phần đầu tệp SQLite, không chạy SQL. [Ch.14 · O(1)]

    SQLite tăng bộ đếm ở byte 24 sau mỗi giao dịch ghi, và cất application_id ở byte 68.
    Hai số này khác lúc lập chỉ mục nghĩa là chỉ mục đã cũ.
    """
    try:
        with open(db_path, "rb") as f:
            head = f.read(100)
    except OSError:
        return None
    if len(head) < 100:
        return None
    return struct.unpack_from(">I", head, 68)[0], struct.unpack_from(">I", head, 24)[0]


# ---------- bảng tri thức từ CSV ----------

def _read_seed(path: Path, columns: list[str]) -> list[dict] | None:
    """Đọc một tệp CSV tri thức và kiểm tra đủ cột; không có tệp thì trả None. [Ch.14 · O(số dòng)]"""
    if not path.exists():
        return None
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            missing = [c for c in columns if c not in (reader.fieldnames or [])]
            if missing:
                raise AppError(f"{path.name} thiếu cột: {', '.join(missing)}")
            return list(reader)
    except UnicodeDecodeError:
        raise AppError(f"{path.name} phải được lưu bằng mã hóa UTF-8") from None


def sync_knowledge(conn: sqlite3.Connection, seed: Path) -> None:
    """Đưa ba tệp CSV tri thức vào cơ sở dữ liệu khi chúng có thay đổi. [Ch.15, Ch.20 · O(số dòng CSV)]

    Nhờ vậy sửa mức khấu hao hay thêm tên gọi trong CSV là có tác dụng ngay, không phải đổi code.
    """
    cats = _read_seed(seed / "categories.csv", ["id", "prefix", "name", "yearly_dep", "sell_minutes"])
    conds = _read_seed(seed / "conditions.csv", ["id", "name", "factor"])
    alias = _read_seed(seed / "aliases.csv", ["group_id", "term", "lang"])
    try:
        wanted = {
            "categories": None if cats is None else [
                (int(r["id"]), r["prefix"].strip().upper(), clean(r["name"]),
                 float(r["yearly_dep"]), int(r["sell_minutes"])) for r in cats],
            "conditions": None if conds is None else [
                (int(r["id"]), clean(r["name"]), float(r["factor"])) for r in conds],
            "aliases": None if alias is None else [
                (int(r["group_id"]), clean(r["term"]), r["lang"].strip()) for r in alias],
        }
    except (TypeError, ValueError, AttributeError) as exc:
        raise AppError(f"Tệp tri thức trong {seed} có giá trị sai: {exc}") from None
    _check_knowledge(wanted)
    changed = []
    for name, rows in wanted.items():
        if rows is None:
            continue
        stored = [tuple(r) for r in conn.execute(f"SELECT * FROM {name} ORDER BY rowid")]
        same = rows == stored if name == "aliases" else set(rows) <= set(stored)
        if not same:
            changed.append(name)
    if not changed:
        return
    try:
        with transaction(conn):
            if "categories" in changed:
                conn.executemany(
                    "INSERT INTO categories VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET "
                    "prefix=excluded.prefix, name=excluded.name, yearly_dep=excluded.yearly_dep, "
                    "sell_minutes=excluded.sell_minutes", wanted["categories"])
            if "conditions" in changed:
                conn.executemany(
                    "INSERT INTO conditions VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET "
                    "name=excluded.name, factor=excluded.factor", wanted["conditions"])
            if "aliases" in changed:
                conn.execute("DELETE FROM aliases")
                conn.executemany("INSERT INTO aliases VALUES (?,?,?)", wanted["aliases"])
    except sqlite3.IntegrityError as exc:
        raise AppError(f"Tệp tri thức có dòng trùng hoặc sai: {exc}") from None


def _check_knowledge(wanted: dict) -> None:
    """Chặn các giá trị tri thức làm hỏng công thức giá hoặc bản ghi cố định. [Ch.20 · O(số dòng)]"""
    for name in ("categories", "conditions"):
        ids = [row[0] for row in wanted[name] or []]
        if len(ids) != len(set(ids)):
            raise AppError(f"{name}.csv có hai dòng trùng id")
    for id_, prefix, name, dep, minutes in wanted["categories"] or []:
        if not (1 <= id_ <= 65535 and prefix.isascii() and prefix.isalpha() and len(prefix) == 2
                and 0 <= dep <= 1 and minutes > 0):
            raise AppError(f"categories.csv: nhóm '{name}' có giá trị sai (mã nhóm gồm 2 chữ cái, "
                           "khấu hao từ 0 đến 1, số phút lớn hơn 0)")
    for id_, name, factor in wanted["conditions"] or []:
        if not (1 <= id_ <= 255 and 0 < factor <= 1):
            raise AppError(f"conditions.csv: tình trạng '{name}' phải có hệ số lớn hơn 0 và không quá 1")


# ---------- tra bảng tri thức ----------

def categories(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Danh sách nhóm hàng. [Ch.15 · O(số nhóm)]"""
    return conn.execute("SELECT * FROM categories ORDER BY id").fetchall()


def conditions(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Danh sách tình trạng. [Ch.15 · O(số tình trạng)]"""
    return conn.execute("SELECT * FROM conditions ORDER BY id").fetchall()


def find_category(conn: sqlite3.Connection, text: str) -> sqlite3.Row:
    """Tìm nhóm hàng theo mã (NT) hoặc theo tên (Nội thất). [Ch.15 · O(số nhóm)]"""
    key = fold(str(text or ""))
    rows = categories(conn)
    for row in rows:
        if key and key in (row["prefix"].lower(), fold(row["name"])):
            return row
    options = ", ".join(f"{r['prefix']} ({r['name']})" for r in rows)
    raise AppError(f"Nhóm hàng '{text}' không có trong bảng. Các nhóm: {options}")


def condition_key(name: str) -> str:
    """Giá trị nhập của một tình trạng: 'Như mới' thành nhu_moi. [Ch.8 · O(độ dài)]"""
    return fold(name).replace(" ", "_")


def find_condition(conn: sqlite3.Connection, text: str) -> sqlite3.Row:
    """Tìm tình trạng theo giá trị nhập (nhu_moi, tot, tam, kem) hoặc theo tên. [Ch.15 · O(số tình trạng)]"""
    key = condition_key(str(text or "").replace("_", " ").replace("-", " "))
    rows = conditions(conn)
    exact = [r for r in rows if condition_key(r["name"]) == key]
    near = [r for r in rows if key and condition_key(r["name"]).startswith(key + "_")]  # tam: tam_duoc
    for found in (exact, near):
        if len(found) == 1:
            return found[0]
    options = ", ".join(f"{condition_key(r['name'])} ({r['name']})" for r in rows)
    raise AppError(f"Tình trạng '{text}' không có trong bảng. Các giá trị: {options}")


# ---------- món đồ ----------

def next_code(conn: sqlite3.Connection, category: sqlite3.Row) -> str:
    """Cấp mã nhãn kế tiếp của nhóm hàng, ví dụ NT0004. [Ch.15 · O(số món trong nhóm)]"""
    last = conn.execute(
        "SELECT MAX(CAST(SUBSTR(code, 3) AS INTEGER)) FROM items WHERE SUBSTR(code, 1, 2) = ?",
        (category["prefix"],)).fetchone()[0]
    return f"{category['prefix']}{(last or 0) + 1:04d}"


def get_item(conn: sqlite3.Connection, code: str) -> sqlite3.Row | None:
    """Lấy đầy đủ thông tin một món bằng JOIN năm bảng. [Ch.15 · O(log N)]"""
    return conn.execute(ITEM_QUERY + "WHERE i.code = ?", (code,)).fetchone()


def list_items(conn: sqlite3.Connection, status: int | None = None,
               category_id: int | None = None) -> list[sqlite3.Row]:
    """Danh sách món theo trạng thái và nhóm hàng, cũ trước mới sau. [Ch.15 · O(N)]"""
    where, args = [], []
    if status is not None:
        where.append("l.status = ?")
        args.append(status)
    if category_id is not None:
        where.append("i.category_id = ?")
        args.append(category_id)
    clause = "WHERE " + " AND ".join(where) if where else ""
    return conn.execute(f"{ITEM_QUERY} {clause} ORDER BY i.id", args).fetchall()


def price_history(conn: sqlite3.Connection, item_id: int) -> list[sqlite3.Row]:
    """Lịch sử giá của một món, cũ trước mới sau. [Ch.15 · O(số lần đổi giá)]"""
    return conn.execute("SELECT changed_at, old_price, new_price, reason FROM price_history "
                        "WHERE item_id = ? ORDER BY id", (item_id,)).fetchall()


def first_prices(conn: sqlite3.Connection) -> dict[int, int]:
    """Giá lúc mới nhập của mọi món, để biết món nào đã hạ giá. [Ch.15 · O(số dòng lịch sử)]"""
    return dict(conn.execute("SELECT item_id, new_price FROM price_history WHERE old_price IS NULL").fetchall())


def due_items(conn: sqlite3.Connection, today: str, cycle: int, rush: bool) -> list[sqlite3.Row]:
    """Các món đang bán đã đến hạn rà soát. [Ch.15 · O(log N + số món đến hạn), khi gấp là O(N)]

    Khi sắp dọn nhà (FR14), món đã được đặt lịch 7 ngày vẫn đến hạn sau 3 ngày kể từ lần đổi
    giá hoặc rà soát gần nhất, nhờ JOIN với ngày cuối trong price_history.
    """
    if not rush:
        return conn.execute(ITEM_QUERY + "WHERE l.status = 1 AND l.next_review <= ? ORDER BY i.id",
                            (today,)).fetchall()
    return conn.execute(
        ITEM_QUERY +
        "JOIN (SELECT item_id, MAX(changed_at) AS last_at FROM price_history GROUP BY item_id) h "
        "  ON h.item_id = i.id "
        "WHERE l.status = 1 AND (l.next_review <= ? OR DATE(h.last_at, ?) <= ?) ORDER BY i.id",
        (today, f"+{cycle} days", today)).fetchall()


def add_history(conn: sqlite3.Connection, item_id: int, day: str, old: int | None,
                new: int, reason: str) -> None:
    """Thêm một dòng lịch sử giá. [Ch.15 · O(log n)]"""
    conn.execute("INSERT INTO price_history(item_id, changed_at, old_price, new_price, reason) "
                 "VALUES (?,?,?,?,?)", (item_id, day, old, new, reason))


def set_listing(conn: sqlite3.Connection, item_id: int, **values) -> None:
    """Cập nhật một số cột của listings. [Ch.15 · O(log N)]"""
    columns = ", ".join(f"{name} = ?" for name in values)
    conn.execute(f"UPDATE listings SET {columns} WHERE item_id = ?", (*values.values(), item_id))


def recent_sale_ratios(conn: sqlite3.Connection, category_id: int, limit: int) -> list[float]:
    """Tỉ lệ giá bán thật so với base_price của các món bán gần nhất trong nhóm. [Ch.15 · O(s log s)]"""
    rows = conn.execute(
        "SELECT 1.0 * s.sold_price / l.base_price AS ratio FROM sales s "
        "JOIN listings l ON l.item_id = s.item_id JOIN items i ON i.id = s.item_id "
        "WHERE i.category_id = ? ORDER BY s.sold_at DESC, s.item_id DESC LIMIT ?",
        (category_id, limit))
    return [r["ratio"] for r in rows]


def report_rows(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Báo cáo theo nhóm hàng, lấy từ view v_report. [Ch.15 · O(N)]"""
    return conn.execute("SELECT * FROM v_report").fetchall()


def status_counts(conn: sqlite3.Connection) -> dict[int, int]:
    """Số món theo từng trạng thái. [Ch.15 · O(N)]"""
    counts = {SELLING: 0, TO_DONATE: 0, TO_RECYCLE: 0, FINISHED: 0}
    counts.update(conn.execute("SELECT status, COUNT(*) FROM listings GROUP BY status").fetchall())
    return counts


def load_aliases(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Bảng tên gọi ba thứ tiếng; đây là lần duy nhất phần tìm kiếm chạm tới SQL. [Ch.15 · O(số tên gọi)]"""
    return conn.execute("SELECT group_id, term, lang FROM aliases ORDER BY rowid").fetchall()


def cards_source(conn: sqlite3.Connection) -> Iterator[sqlite3.Row]:
    """Dữ liệu để lập chỉ mục, theo thứ tự id. [Ch.15 · O(N)]"""
    return conn.execute(
        "SELECT i.code, i.name, i.description, i.category_id, i.condition_id, "
        "l.current_price, l.floor_price, l.status "
        "FROM items i JOIN listings l ON l.item_id = i.id ORDER BY i.id")
