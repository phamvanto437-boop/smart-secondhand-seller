"""Định giá, hạ giá và học hệ số thị trường (Ch.20, mục 8.1, 8.3 và 8.4)."""

from __future__ import annotations

import math
import sqlite3
from dataclasses import dataclass

from . import db
from .config import Config
from .fmt import decimal, money


@dataclass(frozen=True)
class Factor:
    """Hệ số thị trường m của một nhóm hàng."""

    value: float           # m dùng để tính giá
    sales: int             # số món đã bán được xét (k)
    average: float | None  # tỉ lệ trung bình trước khi chặn trên, chặn dưới


@dataclass(frozen=True)
class Suggestion:
    """Giá gợi ý của một món và cách tính ra nó."""

    price: int       # giá gợi ý P, đã nhân hệ số thị trường
    base_price: int  # giá khi m = 1, lưu lại để học hệ số thị trường
    low: int         # đầu khoảng giá (90%)
    high: int        # cuối khoảng giá (110%)
    floor: int       # giá sàn (60%)
    formula: str     # phép tính viết ra cho người đọc


def round_price(value: float, step: int = 10) -> int:
    """Làm tròn tới 10 đồng gần nhất, tối thiểu 10 đồng. [Ch.20 · O(1)]

    Không dùng round() của Python vì round(94.5) = 94, sẽ ra 940 thay vì 950.
    round(value, 4) khử sai số kiểu 944,9999999 trước khi làm tròn.
    """
    return max(step, int(math.floor(round(value, 4) / step + 0.5)) * step)


def suggest_price(buy_price: int, years: float, yearly_dep: float, condition_factor: float,
                  market_factor: float, cfg: Config) -> Suggestion:
    """Suy luận giá: P = B × (1 - d)^n × c × m. [Ch.20 · O(1)]"""
    base = buy_price * (1 - yearly_dep) ** years * condition_factor
    raw = base * market_factor
    step = cfg.price_step
    price = round_price(raw, step)
    formula = (f"{money(buy_price)} x {decimal(1 - yearly_dep)}^{decimal(years)} "
               f"x {decimal(condition_factor, 2)} x {decimal(market_factor, 2)} "
               f"= {money(raw)}, làm tròn {money(price)}")
    if raw < step / 2:
        formula += " (giá tối thiểu)"
    return Suggestion(price, round_price(base, step), round_price(price * cfg.range_low, step),
                      round_price(price * cfg.range_high, step),
                      round_price(price * cfg.floor_ratio, step), formula)


def markdown(price: int, floor: int, cfg: Config) -> int:
    """Giá sau một lần hạ: giảm 10%, ít nhất 10 đồng, không xuống dưới giá sàn. [Ch.20 · O(1)]"""
    lowered = round_price(price * (1 - cfg.markdown_rate), cfg.price_step)
    return max(floor, min(lowered, price - cfg.min_markdown))


def learn_factor(conn: sqlite3.Connection, category_id: int, cfg: Config) -> Factor:
    """Học hệ số thị trường từ giá bán thật của nhóm hàng. [Ch.20 · O(s log s), s là số món đã bán]

    m là trung bình của (giá bán thật / base_price) trên 3 đến 10 món bán gần nhất,
    giữ trong khoảng 0,7 đến 1,2. Dưới 3 món thì m = 1.
    """
    ratios = db.recent_sale_ratios(conn, category_id, cfg.factor_max_sales)
    average = sum(ratios) / len(ratios) if ratios else None
    if len(ratios) < cfg.factor_min_sales:
        return Factor(1.0, len(ratios), average)
    return Factor(min(cfg.factor_max, max(cfg.factor_min, average)), len(ratios), average)
