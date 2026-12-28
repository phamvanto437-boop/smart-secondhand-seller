"""Bản ghi cố định items.dat và tệp băm code_hash.dat (Ch.14, mục 7.2).

Mọi bản ghi dài bằng nhau nên bản ghi thứ k nằm ở byte k * kích_thước: nhảy thẳng tới bằng seek.
"""

from __future__ import annotations

import struct
from pathlib import Path
from typing import BinaryIO, NamedTuple

from .errors import IndexCorrupt
from .normalize import clip_utf8

CARD = struct.Struct("<8sIIHBB44s")   # 64 byte: mã, giá bán, giá sàn, nhóm, tình trạng, trạng thái, tên
SLOT = struct.Struct("<8sII")         # 16 byte: mã, số thứ tự thẻ, cờ
CODE_BYTES = 8
NAME_BYTES = 44
PRICE_OFFSET = 8                      # vị trí giá đang bán trong thẻ
FLOOR_OFFSET = 12                     # vị trí giá sàn
STATUS_OFFSET = 19                    # vị trí trạng thái
SLOT_EMPTY, SLOT_USED = 0, 1
LOAD_FACTOR = 0.7


class Card(NamedTuple):
    """Thẻ tóm tắt một món đồ, đúng các trường của items.dat."""

    code: str
    price: int
    floor: int
    category_id: int
    condition_id: int
    status: int
    name: str


# ---------- items.dat ----------

def pack_card(card: Card) -> bytes:
    """Đóng thẻ thành đúng 64 byte; tên dài thì cắt ở cuối một chữ. [Ch.14 · O(1)]"""
    return CARD.pack(card.code.encode("ascii"), card.price, card.floor, card.category_id,
                     card.condition_id, card.status, clip_utf8(card.name, NAME_BYTES))


def unpack_card(raw: bytes) -> Card:
    """Mở 64 byte thành thẻ. [Ch.14 · O(1)]"""
    if len(raw) != CARD.size:
        raise IndexCorrupt("items.dat bị thiếu dữ liệu")
    code, price, floor, category_id, condition_id, status, name = CARD.unpack(raw)
    try:
        return Card(code.rstrip(b"\0").decode("ascii"), price, floor, category_id,
                    condition_id, status, name.rstrip(b"\0").decode("utf-8"))
    except UnicodeDecodeError:
        raise IndexCorrupt("items.dat có tên không đọc được") from None


def read_card(f: BinaryIO, k: int) -> Card:
    """Đọc thẻ thứ k: nhảy tới byte k * 64 rồi đọc 64 byte. [Ch.14 · O(1)]"""
    f.seek(k * CARD.size)
    return unpack_card(f.read(CARD.size))


def write_cards(path: Path, cards: list[Card]) -> None:
    """Ghi toàn bộ items.dat, thẻ thứ k ở vị trí k. [Ch.14 · O(N)]"""
    with open(path, "wb") as f:
        for card in cards:
            f.write(pack_card(card))


def update_card(f: BinaryIO, k: int, price: int, floor: int, status: int) -> None:
    """Sửa giá, giá sàn và trạng thái ngay tại chỗ, không ghi lại cả tệp. [Ch.14 · O(1)]"""
    base = k * CARD.size
    f.seek(base + PRICE_OFFSET)
    f.write(struct.pack("<II", price, floor))
    f.seek(base + STATUS_OFFSET)
    f.write(struct.pack("<B", status))


def scan_code(f: BinaryIO, count: int, code: str) -> tuple[int | None, int]:
    """Tìm mã bằng cách đọc lần lượt từng thẻ, chỉ dùng để đối chứng. [Ch.9 · O(N)]"""
    target = code.encode("ascii").ljust(CODE_BYTES, b"\0")
    f.seek(0)
    for k in range(count):
        if f.read(CARD.size)[:CODE_BYTES] == target:
            return k, k + 1
    return None, count


# ---------- code_hash.dat ----------

def fnv1a(data: bytes) -> int:
    """Hàm băm FNV-1a 32 bit. [Ch.14 · O(độ dài mã)]"""
    h = 2166136261
    for byte in data:
        h = ((h ^ byte) * 16777619) & 0xFFFFFFFF
    return h


def times31(data: bytes) -> int:
    """Hàm băm nhân 31, chỉ dùng để đối chứng số lần dò với FNV-1a. [Ch.14 · O(độ dài mã)]"""
    h = 0
    for byte in data:
        h = (h * 31 + byte) & 0xFFFFFFFF
    return h


def is_prime(n: int) -> bool:
    """Kiểm tra số nguyên tố bằng cách thử chia tới căn bậc hai. [Ch.8 · O(√n)]"""
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True


def slot_count(n: int) -> int:
    """Số ô M: số nguyên tố nhỏ nhất lớn hơn n / 0,7, để tệp đầy khoảng 70%. [Ch.14 · O(√n)]"""
    m = int(n / LOAD_FACTOR) + 1
    while not is_prime(m):
        m += 1
    return m


def build_hash(codes: list[str], hash_func=fnv1a) -> bytes:
    """Dựng nội dung tệp băm; đụng độ thì dò tuyến tính sang ô kế tiếp. [Ch.14 · O(N) trung bình]"""
    m = slot_count(len(codes))
    used = bytearray(m)
    data = bytearray(m * SLOT.size)
    for k, code in enumerate(codes):
        raw = code.encode("ascii")
        slot = hash_func(raw) % m
        while used[slot]:
            slot = (slot + 1) % m
        used[slot] = 1
        SLOT.pack_into(data, slot * SLOT.size, raw, k, SLOT_USED)
    return bytes(data)


def lookup_code(f: BinaryIO, m: int, code: str, hash_func=fnv1a) -> tuple[int | None, int]:
    """Tra mã nhãn trong tệp băm, trả về (số thứ tự thẻ, số lần dò). [Ch.14 · trung bình O(1)]

    Dừng khi gặp đúng mã hoặc gặp ô trống; ô trống nghĩa là mã không tồn tại.
    """
    try:
        raw = code.encode("ascii")
    except UnicodeEncodeError:
        return None, 0
    if not 0 < len(raw) <= CODE_BYTES:
        return None, 0
    target = raw.ljust(CODE_BYTES, b"\0")
    slot = hash_func(raw) % m
    for probes in range(1, m + 1):
        f.seek(slot * SLOT.size)
        record = f.read(SLOT.size)
        if len(record) != SLOT.size:
            raise IndexCorrupt("code_hash.dat bị thiếu dữ liệu")
        found, k, flag = SLOT.unpack(record)
        if flag == SLOT_EMPTY:
            return None, probes
        if found == target:
            return k, probes
        slot = (slot + 1) % m
    return None, m
