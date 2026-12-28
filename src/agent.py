"""Tác tử năm bước: nhận thức, suy luận, quyết định, hành động, điều chỉnh (Ch.20, mục 6, 8.2, 8.3).

  Nhận thức   perceive()                 đọc món đồ, giá đang bán, ngày rà soát, món đã bán
  Suy luận    pricing.suggest_price()    tính giá từ khấu hao, tình trạng, hệ số thị trường
  Quyết định  decide()                   áp dụng luật L1 đến L6
  Hành động   act()                      ghi quyết định, lý do và giá mới
  Điều chỉnh  pricing.learn_factor()     học hệ số thị trường từ giá bán thật
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import date, timedelta

from . import db, indexer
from .config import Config, Paths
from .fmt import decimal, money
from .pricing import Factor, Suggestion, learn_factor, markdown

INTAKE, REVIEW = "nhập món", "rà soát"


@dataclass(frozen=True)
class Situation:
    """Những gì tác tử biết về một món tại lúc phải quyết định."""

    phase: str                            # INTAKE hoặc REVIEW
    usable: bool = True
    condition: str = ""
    worst_condition: bool = False         # đúng khi tình trạng là mức kém nhất trong bảng
    suggestion: Suggestion | None = None  # có khi nhập món
    price: int = 0                        # giá đang bán, dùng khi rà soát
    floor: int = 0


@dataclass(frozen=True)
class Decision:
    """Quyết định của tác tử, luôn kèm luật đã dùng và lý do."""

    rule: str      # L1 đến L6
    status: int    # trạng thái mới của món
    price: int     # giá mới
    reason: str


@dataclass
class Percept:
    """Kết quả bước nhận thức của một lần rà soát."""

    today: str
    days_left: int | None                 # số ngày tới hạn dọn nhà
    rush: bool                            # đang trong giai đoạn gấp (FR14)
    cycle: int                            # chu kỳ rà soát đang áp dụng
    due: list[sqlite3.Row] = field(default_factory=list)


@dataclass
class ReviewResult:
    """Kết quả một lần rà soát."""

    percept: Percept
    changes: list[tuple[sqlite3.Row, Decision]] = field(default_factory=list)
    factors: list[tuple[sqlite3.Row, Factor]] = field(default_factory=list)


# ---------- lịch rà soát ----------

def review_schedule(cfg: Config, today: str) -> tuple[int | None, bool, int]:
    """Trả về (số ngày tới hạn dọn nhà, có gấp không, chu kỳ rà soát). [Ch.20 · O(1)]

    Còn dưới 14 ngày thì chu kỳ rút từ 7 xuống 3 ngày. Đã qua hạn thì trở lại bình thường.
    """
    if not cfg.move_out_date:
        return None, False, cfg.review_days
    left = (date.fromisoformat(cfg.move_out_date) - date.fromisoformat(today)).days
    rush = 0 <= left < cfg.rush_window_days
    return left, rush, cfg.rush_review_days if rush else cfg.review_days


def next_review_date(cfg: Config, today: str) -> str:
    """Ngày rà soát kế tiếp tính từ hôm nay. [Ch.20 · O(1)]"""
    return (date.fromisoformat(today) + timedelta(days=review_schedule(cfg, today)[2])).isoformat()


# ---------- bước 1: nhận thức ----------

def perceive(conn: sqlite3.Connection, cfg: Config, today: str) -> Percept:
    """Nhận thức: dùng SQL lấy các món đang bán đã đến hạn rà soát. [Ch.20, Ch.15 · O(log N + số món đến hạn)]"""
    left, rush, cycle = review_schedule(cfg, today)
    return Percept(today, left, rush, cycle, db.due_items(conn, today, cycle, rush))


# ---------- bước 3: quyết định ----------

def decide(s: Situation, cfg: Config) -> Decision:
    """Quyết định: xét luật theo thứ tự, gặp luật đúng đầu tiên thì dừng. [Ch.20 · O(1)]"""
    return _decide_intake(s, cfg) if s.phase == INTAKE else _decide_review(s, cfg)


def _decide_intake(s: Situation, cfg: Config) -> Decision:
    """Luật L1 đến L3: chọn tái chế, tặng hoặc bán. [Ch.20 · O(1)]"""
    price, formula = s.suggestion.price, s.suggestion.formula
    if not s.usable:
        return Decision("L1", db.TO_RECYCLE, price, f"không còn dùng được (L1); giá tham khảo {formula}")
    if price < cfg.donate_below and s.worst_condition:
        return Decision("L2", db.TO_DONATE, price,
                        f"giá gợi ý dưới {money(cfg.donate_below)} và tình trạng "
                        f"{s.condition.lower()} (L2); {formula}")
    return Decision("L3", db.SELLING, price, f"còn dùng được; {formula}")


def _decide_review(s: Situation, cfg: Config) -> Decision:
    """Luật L4 đến L6: hạ giá, chuyển sang tặng hoặc giữ giá. [Ch.20 · O(1)]"""
    if s.price > s.floor:
        new = markdown(s.price, s.floor, cfg)
        at_floor = ", đã chạm giá sàn" if new == s.floor else f", giá sàn {money(s.floor)}"
        return Decision("L4", db.SELLING, new,
                        f"chưa bán được, giảm {decimal(cfg.markdown_rate * 100)}% (L4): "
                        f"{money(s.price)} xuống {money(new)}{at_floor}")
    if s.price < cfg.donate_below:
        return Decision("L5", db.TO_DONATE, s.price,
                        f"đã ở giá sàn {money(s.price)} và dưới {money(cfg.donate_below)}, "
                        "không đáng công bán nữa (L5)")
    return Decision("L6", db.SELLING, s.price,
                    f"đã ở giá sàn {money(s.price)}, giữ giá; mời người bán tự quyết định (L6)")


# ---------- bước 4: hành động ----------

def act(conn: sqlite3.Connection, item: sqlite3.Row, decision: Decision, cfg: Config, today: str) -> None:
    """Hành động: ghi giá, trạng thái, lý do và lịch sử giá. [Ch.20, Ch.15 · O(log N)]

    Nơi gọi phải mở sẵn giao dịch để listings và price_history luôn khớp nhau.
    """
    db.set_listing(conn, item["id"], status=decision.status, current_price=decision.price,
                   next_review=next_review_date(cfg, today) if decision.status == db.SELLING else None,
                   reason=decision.reason)
    db.add_history(conn, item["id"], today, item["current_price"], decision.price, decision.reason)


# ---------- cả vòng rà soát (luồng C) ----------

def run_review(conn: sqlite3.Connection, paths: Paths, cfg: Config, today: str,
               dry_run: bool = False) -> ReviewResult:
    """Chạy đủ vòng rà soát định kỳ. [Ch.20 · O(d log N), d là số món đến hạn]

    Mỗi lần chạy chỉ giảm một bậc cho mỗi món, kể cả khi đã quên rà soát nhiều tuần.
    `dry_run=True` chỉ cho xem trước, không ghi gì.
    """
    before = None if dry_run else indexer.before_write(paths)
    if dry_run:
        percept = perceive(conn, cfg, today)
        changes = [(item, _decide_row(item, cfg)) for item in percept.due]
    else:
        with db.transaction(conn):
            percept = perceive(conn, cfg, today)
            changes = [(item, _decide_row(item, cfg)) for item in percept.due]
            for item, decision in changes:
                act(conn, item, decision, cfg, today)
        indexer.patch_cards(paths, before, [
            (item["code"], d.price, item["floor_price"], d.status) for item, d in changes])
    factors = [(c, learn_factor(conn, c["id"], cfg)) for c in db.categories(conn)]
    return ReviewResult(percept, changes, factors)


def _decide_row(item: sqlite3.Row, cfg: Config) -> Decision:
    """Đưa một dòng SQL thành tình huống rà soát rồi quyết định. [Ch.20 · O(1)]"""
    return decide(Situation(REVIEW, price=item["current_price"], floor=item["floor_price"]), cfg)
