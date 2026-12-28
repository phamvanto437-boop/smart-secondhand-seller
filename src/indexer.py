"""Lập bốn tệp chỉ mục từ cơ sở dữ liệu (Ch.14, mục 7.2).

  items.dat      thẻ 64 byte của từng món, thẻ thứ k ở byte k * 64
  vocab.idx      từ vựng đã sắp xếp theo byte UTF-8, bản ghi 80 byte
  postings.dat   tệp đảo ngược: với mỗi từ là danh sách món chứa từ đó, 6 byte mỗi mục
  code_hash.dat  tệp băm từ mã nhãn tới số thứ tự thẻ
  meta.json      số bản ghi, dấu hiệu nhận biết chỉ mục đã cũ

Cơ sở dữ liệu là bản gốc. Tệp chỉ mục là bản dẫn xuất, xóa đi lúc nào cũng lập lại được.
"""

from __future__ import annotations

import json
import os
import sqlite3
import struct
import time
import zlib
from datetime import datetime
from pathlib import Path

from . import db, storage
from .config import Paths
from .normalize import index_terms
from .sorting import merge_sort

VOCAB = struct.Struct("<64sIQI")   # 80 byte: từ, số món chứa từ, vị trí khối, độ dài khối (byte)
POSTING = struct.Struct("<IBB")    # 6 byte: số thứ tự thẻ, số lần trong tên, số lần trong mô tả
FORMAT_VERSION = 1
FILES = ("items.dat", "vocab.idx", "postings.dat", "code_hash.dat")


def read_meta(paths: Paths) -> dict | None:
    """Đọc meta.json; thiếu hoặc hỏng thì coi như chưa có chỉ mục. [Ch.14 · O(1)]"""
    try:
        meta = json.loads((paths.index / "meta.json").read_text(encoding="utf-8"))
        return meta if isinstance(meta, dict) else None
    except (OSError, ValueError):
        return None


def _write_meta(paths: Paths, meta: dict) -> None:
    """Ghi meta.json qua tệp tạm rồi đổi tên. [Ch.14 · O(1)]"""
    tmp = paths.index / "meta.json.tmp"
    tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _replace(tmp, paths.index / "meta.json")


def _replace(source: Path, target: Path) -> None:
    """Đổi tên đè lên tệp cũ. [Ch.14 · O(1)]

    Trên Windows, đổi tên thất bại nếu tiến trình khác đang mở tệp đích, nên thử lại vài lần.
    """
    for attempt in range(20):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.05)


def why_stale(paths: Paths) -> str | None:
    """Lý do phải lập lại chỉ mục, hoặc None khi chỉ mục còn dùng được. [Ch.14 · O(1)]

    Chỉ xem meta.json, kích thước tệp và bộ đếm trong phần đầu app.db, không chạy SQL.
    """
    meta = read_meta(paths)
    if meta is None or meta.get("version") != FORMAT_VERSION:
        return "chưa có chỉ mục"
    if meta.get("stale"):
        return "dữ liệu đã thay đổi"
    signature = db.file_signature(paths.db)
    if signature is None or list(signature) != meta.get("db_signature"):
        return "cơ sở dữ liệu đã thay đổi"
    for name in FILES:
        try:
            if (paths.index / name).stat().st_size != meta["sizes"][name]:
                return f"{name} sai kích thước"
        except (OSError, KeyError, TypeError):
            return f"thiếu {name}"
    return None


def checksum(path: Path) -> int:
    """Mã kiểm tra CRC-32 của một tệp, đọc từng khối 64 KB. [Ch.14 · O(kích thước tệp)]"""
    value = 0
    with open(path, "rb") as f:
        while block := f.read(65536):
            value = zlib.crc32(block, value)
    return value


def damaged_file(paths: Paths) -> str | None:
    """Tên tệp có nội dung bị hỏng dù kích thước vẫn đúng, hoặc None. [Ch.14 · O(kích thước tệp)]

    Chỉ gọi khi tìm không ra kết quả, để chắc rằng "không tìm thấy" không phải do tệp hỏng.
    items.dat không kiểm ở đây vì giá trong đó được sửa tại chỗ.
    """
    meta = read_meta(paths) or {}
    for name, expected in (meta.get("crc32") or {}).items():
        if checksum(paths.index / name) != expected:
            return name
    return None


def mark_stale(paths: Paths) -> None:
    """Đánh dấu chỉ mục đã cũ; lần tìm kế tiếp sẽ tự lập lại. [Ch.14 · O(1)]"""
    meta = read_meta(paths)
    if meta is not None and not meta.get("stale"):
        meta["stale"] = True
        _write_meta(paths, meta)


def count_terms(name: str, description: str) -> dict[str, list[int]]:
    """Đếm mỗi từ xuất hiện mấy lần trong tên và trong mô tả. [Ch.14 · O(độ dài)]"""
    counts: dict[str, list[int]] = {}
    for column, text in enumerate((name, description)):
        for term in index_terms(text):
            counts.setdefault(term, [0, 0])[column] += 1
    return counts


def build_index(conn: sqlite3.Connection, paths: Paths) -> dict:
    """Lập lại cả bốn tệp chỉ mục. [Ch.14 · O(L + V log V), L là tổng số từ, V là số từ khác nhau]

    Ghi ra tệp tạm trước rồi mới đổi tên, meta.json ghi sau cùng; mất điện giữa chừng thì
    meta.json vẫn báo chỉ mục cũ và lần sau tự lập lại.
    """
    started = time.perf_counter()
    paths.index.mkdir(parents=True, exist_ok=True)
    signature = db.file_signature(paths.db)

    cards: list[storage.Card] = []
    inverted: dict[bytes, list[tuple[int, int, int]]] = {}
    for k, row in enumerate(db.cards_source(conn)):
        cards.append(storage.Card(row["code"], row["current_price"], row["floor_price"],
                                  row["category_id"], row["condition_id"], row["status"], row["name"]))
        for term, (in_name, in_desc) in count_terms(row["name"], row["description"] or "").items():
            inverted.setdefault(term.encode("utf-8"), []).append(
                (k, min(in_name, 255), min(in_desc, 255)))
    vocabulary = merge_sort(list(inverted))

    mark_stale(paths)
    storage.write_cards(paths.index / "items.dat.tmp", cards)
    _write_inverted(paths, vocabulary, inverted)
    (paths.index / "code_hash.dat.tmp").write_bytes(storage.build_hash([c.code for c in cards]))
    sizes = {}
    for name in FILES:
        _replace(paths.index / f"{name}.tmp", paths.index / name)
        sizes[name] = (paths.index / name).stat().st_size
    meta = {
        "version": FORMAT_VERSION, "stale": False,
        "items": len(cards), "terms": len(vocabulary),
        "postings": sizes["postings.dat"] // POSTING.size,
        "slots": sizes["code_hash.dat"] // storage.SLOT.size,
        "sizes": sizes, "crc32": {n: checksum(paths.index / n) for n in FILES if n != "items.dat"},
        "db_signature": list(signature) if signature else None,
        "built_at": datetime.now().isoformat(timespec="seconds"),
        "build_ms": round((time.perf_counter() - started) * 1000, 1),
    }
    _write_meta(paths, meta)
    return meta


def _write_inverted(paths: Paths, vocabulary: list[bytes], inverted: dict) -> None:
    """Ghi vocab.idx và postings.dat; mỗi từ trỏ tới một khối liền nhau. [Ch.14 · O(V + số mục)]"""
    offset = 0
    with open(paths.index / "vocab.idx.tmp", "wb") as vocab, \
            open(paths.index / "postings.dat.tmp", "wb") as postings:
        for term in vocabulary:
            entries = inverted[term]
            block = b"".join(POSTING.pack(*entry) for entry in entries)
            vocab.write(VOCAB.pack(term, len(entries), offset, len(block)))
            postings.write(block)
            offset += len(block)


def ensure_index(conn: sqlite3.Connection, paths: Paths) -> str | None:
    """Lập lại chỉ mục khi đã cũ, trả về lý do nếu có lập lại. [Ch.14 · O(1) khi chỉ mục còn mới]"""
    reason = why_stale(paths)
    if reason:
        build_index(conn, paths)
    return reason


def before_write(paths: Paths) -> tuple[int, int] | None:
    """Gọi trước giao dịch: trả về dấu hiệu của app.db nếu chỉ mục đang mới. [Ch.14 · O(1)]"""
    return None if why_stale(paths) else db.file_signature(paths.db)


def patch_cards(paths: Paths, before: tuple[int, int] | None,
                changes: list[tuple[str, int, int, int]]) -> bool:
    """Sửa giá và trạng thái tại chỗ trong items.dat sau một giao dịch. [Ch.14 · O(số món đổi)]

    `changes` gồm (mã, giá, giá sàn, trạng thái). Chỉ sửa khi chỉ mục còn mới ngay trước giao
    dịch và bộ đếm của app.db tăng đúng 1, tức là không có chương trình khác ghi xen vào.
    Không đủ điều kiện thì đánh dấu cũ để lần tìm sau lập lại.
    """
    after = db.file_signature(paths.db)
    meta = read_meta(paths)
    if after == before:
        return True
    if not before or not after or not meta or after != (before[0], before[1] + 1):
        mark_stale(paths)
        return False
    mark_stale(paths)
    with open(paths.index / "code_hash.dat", "rb") as hash_file, \
            open(paths.index / "items.dat", "r+b") as items:
        for code, price, floor, status in changes:
            k, _ = storage.lookup_code(hash_file, meta["slots"], code)
            if k is None:
                return False
            storage.update_card(items, k, price, floor, status)
    meta["db_signature"] = list(after)
    _write_meta(paths, meta)
    return True
