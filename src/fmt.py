"""Định dạng số, ngày và bảng chữ kiểu Việt Nam (1.370 và 0,75)."""

from __future__ import annotations

import unicodedata
from datetime import date

from .errors import AppError

STATUS_NAMES = {1: "đang bán", 2: "chờ tặng", 3: "chờ tái chế", 4: "đã xong"}


def money(value: float) -> str:
    """Viết số nguyên có dấu chấm ngăn hàng nghìn: 1370 thành 1.370. [Phụ trợ · O(1)]"""
    return f"{value:,.0f}".replace(",", ".")


def decimal(value: float, min_digits: int = 0, max_digits: int = 4) -> str:
    """Viết số thập phân dùng dấu phẩy: 0.75 thành 0,75. [Phụ trợ · O(1)]"""
    text = f"{value:.{max_digits}f}"
    whole, _, frac = text.partition(".")
    frac = frac.rstrip("0").ljust(min_digits, "0")
    return f"{whole},{frac}" if frac else whole


def parse_date(text: str | None) -> str:
    """Kiểm tra ngày dạng YYYY-MM-DD; bỏ trống thì lấy hôm nay. [Phụ trợ · O(1)]"""
    if not text:
        return date.today().isoformat()
    try:
        return date.fromisoformat(str(text).strip()).isoformat()
    except ValueError:
        raise AppError(f"Ngày '{text}' không hợp lệ, hãy viết dạng 2027-01-04") from None


def width(text: str) -> int:
    """Số cột trên màn hình của chuỗi; một chữ Hán chiếm hai cột. [Phụ trợ · O(độ dài)]"""
    total = 0
    for ch in text:
        if unicodedata.combining(ch):
            continue
        total += 2 if unicodedata.east_asian_width(ch) in "WF" else 1
    return total


def pad(text: str, columns: int, right: bool = False) -> str:
    """Thêm khoảng trắng cho đủ số cột, căn trái hoặc căn phải. [Phụ trợ · O(độ dài)]"""
    gap = " " * max(0, columns - width(text))
    return gap + text if right else text + gap


def table(headers: list[str], rows: list[list[str]], right: set[int] = frozenset()) -> str:
    """Dựng bảng chữ có cột thẳng hàng, kể cả khi có chữ Hán. [Phụ trợ · O(số ô)]"""
    cols = [max([width(h)] + [width(r[i]) for r in rows]) for i, h in enumerate(headers)]
    lines = ["  ".join(pad(h, cols[i], i in right) for i, h in enumerate(headers)).rstrip()]
    lines.append("  ".join("-" * c for c in cols))
    for row in rows:
        lines.append("  ".join(pad(c, cols[i], i in right) for i, c in enumerate(row)).rstrip())
    return "\n".join(lines)
