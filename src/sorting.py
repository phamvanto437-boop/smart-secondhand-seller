"""Sắp xếp nổi bọt và sắp xếp trộn, tự cài đặt (Ch.8, so sánh hiệu quả ở Ch.9)."""

from __future__ import annotations

from typing import Any, Callable, Sequence


class Steps:
    """Bộ đếm số bước; số bước không phụ thuộc máy nên dùng để so sánh thuật toán (Ch.9)."""

    def __init__(self) -> None:
        """Bắt đầu đếm từ 0. [Ch.9 · O(1)]"""
        self.count = 0


def _same(value: Any) -> Any:
    """Khóa mặc định: so sánh chính phần tử đó. [Ch.8 · O(1)]"""
    return value


def bubble_sort(items: Sequence, key: Callable = _same, steps: Steps | None = None) -> list:
    """Sắp xếp nổi bọt tăng dần, trả về danh sách mới. [Ch.8 · O(k²)]

    Mỗi lượt đẩy phần tử lớn nhất còn lại về cuối; lượt nào không đổi chỗ thì dừng sớm.
    """
    out = list(items)
    keys = [key(x) for x in out]
    for end in range(len(out) - 1, 0, -1):
        swapped = False
        for i in range(end):
            if keys[i + 1] < keys[i]:
                keys[i], keys[i + 1] = keys[i + 1], keys[i]
                out[i], out[i + 1] = out[i + 1], out[i]
                swapped = True
        if steps is not None:
            steps.count += end
        if not swapped:
            break
    return out


def merge_sort(items: Sequence, key: Callable = _same, steps: Steps | None = None) -> list:
    """Sắp xếp trộn tăng dần, ổn định, trả về danh sách mới. [Ch.8 · O(k log k)]

    Chia đôi tới khi còn một phần tử, rồi trộn từng cặp nửa đã sắp xếp.
    """
    pairs = [(key(x), x) for x in items]
    return [x for _, x in _merge_sort_pairs(pairs, steps)]


def _merge_sort_pairs(pairs: list, steps: Steps | None) -> list:
    """Phần đệ quy của sắp xếp trộn, làm việc trên cặp (khóa, phần tử). [Ch.8 · O(k log k)]"""
    if len(pairs) <= 1:
        return pairs
    mid = len(pairs) // 2
    left = _merge_sort_pairs(pairs[:mid], steps)
    right = _merge_sort_pairs(pairs[mid:], steps)
    return _merge(left, right, steps)


def _merge(left: list, right: list, steps: Steps | None) -> list:
    """Trộn hai nửa đã sắp xếp; bằng khóa thì lấy bên trái trước để giữ ổn định. [Ch.8 · O(k)]"""
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        if right[j][0] < left[i][0]:
            out.append(right[j])
            j += 1
        else:
            out.append(left[i])
            i += 1
    if steps is not None:
        steps.count += i + j
    out.extend(left[i:])
    out.extend(right[j:])
    return out
