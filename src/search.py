"""Tìm kiếm trên tệp chỉ mục: tìm nhị phân, giao danh sách, độ khớp, lọc và sắp xếp (Ch.8, mục 8.5)."""

from __future__ import annotations

import math
import sqlite3
import struct
import time
from dataclasses import dataclass, field
from typing import BinaryIO, NamedTuple

from . import db, storage
from .config import Paths
from .errors import AppError, IndexCorrupt
from .indexer import POSTING, VOCAB, build_index, damaged_file, ensure_index, read_meta
from .normalize import MAX_TERM_BYTES, clean, fold, lower_nfc, query_terms
from .sorting import merge_sort


# các lỗi có thể gặp khi đọc một tệp chỉ mục bị hỏng
READ_ERRORS = (IndexCorrupt, struct.error, KeyError, OSError, ArithmeticError, ValueError)


class VocabEntry(NamedTuple):
    """Một bản ghi của vocab.idx."""

    term: bytes
    df: int        # số món chứa từ
    offset: int    # vị trí khối trong postings.dat
    length: int    # độ dài khối, tính bằng byte


class Hit(NamedTuple):
    """Một kết quả tìm: thẻ món đồ và độ khớp."""

    card: storage.Card
    score: float


@dataclass
class SearchResult:
    """Kết quả của một lần tìm, kèm số liệu để giải thích."""

    keyword: str
    expansions: list[str] = field(default_factory=list)  # tên gọi khác lấy từ bảng aliases
    folded: bool = False       # True khi phải dùng dạng bỏ dấu
    rebuilt: str | None = None # lý do lập lại chỉ mục, nếu có
    hits: list[Hit] = field(default_factory=list)
    vocab_steps: int = 0       # số lần đọc vocab.idx
    millis: float = 0.0


class IndexFiles:
    """Mở bốn tệp chỉ mục để đọc; luôn đóng lại sau khi tìm xong."""

    def __init__(self, paths: Paths) -> None:
        """Mở tệp, chưa đọc nội dung vào bộ nhớ. [Ch.14 · O(1)]"""
        meta = read_meta(paths)
        if meta is None:
            raise IndexCorrupt("thiếu meta.json")
        self.items_count, self.terms, self.slots = meta["items"], meta["terms"], meta["slots"]
        self.handles: list[BinaryIO] = []
        try:
            for name in ("items.dat", "vocab.idx", "postings.dat", "code_hash.dat"):
                self.handles.append(open(paths.index / name, "rb"))
        except OSError as exc:
            self.close()
            raise IndexCorrupt(str(exc)) from None
        self.items, self.vocab, self.postings, self.code_hash = self.handles

    def close(self) -> None:
        """Đóng các tệp; trên Windows tệp còn mở thì không lập lại được. [Ch.14 · O(1)]"""
        for handle in self.handles:
            handle.close()

    def __enter__(self) -> "IndexFiles":
        """Dùng với câu lệnh with. [Phụ trợ · O(1)]"""
        return self

    def __exit__(self, *_exc) -> None:
        """Đóng tệp khi ra khỏi with. [Phụ trợ · O(1)]"""
        self.close()


# ---------- tìm từ trong vocab.idx ----------

def read_vocab(f: BinaryIO, k: int) -> VocabEntry:
    """Đọc bản ghi từ vựng thứ k. [Ch.14 · O(1)]"""
    f.seek(k * VOCAB.size)
    raw = f.read(VOCAB.size)
    if len(raw) != VOCAB.size:
        raise IndexCorrupt("vocab.idx bị thiếu dữ liệu")
    term, df, offset, length = VOCAB.unpack(raw)
    return VocabEntry(term.rstrip(b"\0"), df, offset, length)


def binary_search(f: BinaryIO, count: int, term: str) -> tuple[VocabEntry | None, int]:
    """Tìm nhị phân ngay trên tệp, trả về (bản ghi, số bước). [Ch.8 · O(log V)]

    Mỗi bước nhảy tới bản ghi giữa, đọc 80 byte, so sánh theo byte UTF-8 rồi bỏ đi một nửa.
    Không nạp cả tệp vào bộ nhớ.
    """
    target = term.encode("utf-8")[:MAX_TERM_BYTES]
    low, high, steps = 0, count - 1, 0
    while low <= high:
        mid = (low + high) // 2
        entry = read_vocab(f, mid)
        steps += 1
        if entry.term == target:
            return entry, steps
        if entry.term < target:
            low = mid + 1
        else:
            high = mid - 1
    return None, steps


def linear_search(f: BinaryIO, count: int, term: str) -> tuple[VocabEntry | None, int]:
    """Tìm tuần tự từ đầu tệp, chỉ dùng để đối chứng với tìm nhị phân. [Ch.9 · O(V)]"""
    target = term.encode("utf-8")[:MAX_TERM_BYTES]
    f.seek(0)
    for k in range(count):
        term_raw, df, offset, length = VOCAB.unpack(f.read(VOCAB.size))
        found = term_raw.rstrip(b"\0")
        if found == target:
            return VocabEntry(found, df, offset, length), k + 1
    return None, count


# ---------- mở rộng từ khóa ----------

def expand_keyword(aliases: list, keyword: str) -> list[str]:
    """Các tên gọi khác của từ khóa ở cả ba thứ tiếng. [Ch.20 · O(số tên gọi)]

    So đúng dấu trước; không có mới so sau khi bỏ dấu, để 'chảo' không kéo theo 'chào'.
    """
    exact, folded = lower_nfc(keyword), fold(keyword)
    groups = {r["group_id"] for r in aliases if lower_nfc(r["term"]) == exact}
    if not groups:
        groups = {r["group_id"] for r in aliases if fold(r["term"]) == folded}
    return [r["term"] for r in aliases if r["group_id"] in groups and lower_nfc(r["term"]) != exact]


# ---------- danh sách món và độ khớp ----------

def read_postings(f: BinaryIO, entry: VocabEntry) -> list[tuple[int, int]]:
    """Đọc khối của một từ: các cặp (số thứ tự thẻ, tf), tf = 2 × trong tên + trong mô tả. [Ch.14 · O(df)]"""
    f.seek(entry.offset)
    block = f.read(entry.length)
    if len(block) != entry.length or entry.length != entry.df * POSTING.size:
        raise IndexCorrupt("postings.dat không khớp với vocab.idx")
    return [(k, 2 * in_name + in_desc) for k, in_name, in_desc in POSTING.iter_unpack(block)]


def intersect(left: list[tuple[int, float]], right: list[tuple[int, float]]) -> list[tuple[int, float]]:
    """Giao hai danh sách đã sắp theo số thẻ và cộng điểm, bằng hai con trỏ. [Ch.8 · O(a + b)]"""
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        a, b = left[i], right[j]
        if a[0] == b[0]:
            out.append((a[0], a[1] + b[1]))
            i += 1
            j += 1
        elif a[0] < b[0]:
            i += 1
        else:
            j += 1
    return out


def match_terms(files: IndexFiles, terms: list[str], result: SearchResult) -> list[tuple[int, float]]:
    """Các món chứa mọi từ trong `terms`, kèm độ khớp theo mục 8.5. [Ch.8 · O(q log V + tổng df)]

    score = tổng idf(t) × (1 + ln tf) chia cho tổng idf(t), với idf(t) = ln(1 + N / df).
    """
    entries = []
    for term in terms:
        entry, steps = binary_search(files.vocab, files.terms, term)
        result.vocab_steps += steps
        if entry is None:
            return []
        entries.append(entry)
    matched: list[tuple[int, float]] | None = None
    total_idf = 0.0
    for entry in entries:
        idf = math.log(1 + files.items_count / entry.df)
        total_idf += idf
        weighted = [(k, idf * (1 + math.log(tf))) for k, tf in read_postings(files.postings, entry)]
        matched = weighted if matched is None else intersect(matched, weighted)
    # làm tròn để sai số số thực không phá vỡ luật "bằng điểm thì món rẻ hơn đứng trước"
    return [(k, round(score / total_idf, 6)) for k, score in matched or []]


def _match_names(files: IndexFiles, names: list[str], folded: bool, result: SearchResult) -> dict[int, float]:
    """Gộp kết quả của các tên gọi; món khớp nhiều tên thì lấy điểm cao nhất. [Ch.8 · O(tổng df)]"""
    best: dict[int, float] = {}
    seen: set[tuple[str, ...]] = set()
    for name in names:
        terms = query_terms(name, folded)
        if not terms or tuple(terms) in seen:
            continue
        seen.add(tuple(terms))
        for k, score in match_terms(files, terms, result):
            best[k] = max(score, best.get(k, 0.0))
    return best


# ---------- tìm món ----------

def search(conn: sqlite3.Connection, paths: Paths, keyword: str, *, min_price: int | None = None,
           max_price: int | None = None, category_id: int | None = None,
           status: int | None = db.SELLING, sort: str = "score") -> SearchResult:
    """Tìm món theo từ khóa, đủ sáu bước của luồng B. [Ch.8 · O(log V + df + k log k)]

    `status=None` tìm trong mọi trạng thái. Tệp chỉ mục hỏng thì lập lại rồi tìm lại một lần.
    """
    keyword = clean(keyword)
    if not query_terms(keyword):
        raise AppError("Hãy gõ ít nhất một chữ hoặc một số để tìm")
    if sort not in ("score", "price"):
        raise AppError("Cách sắp xếp phải là score (độ khớp) hoặc price (giá)")
    started = time.perf_counter()
    rebuilt = ensure_index(conn, paths)
    aliases = db.load_aliases(conn)
    try:
        result = _run_search(aliases, paths, keyword, min_price, max_price, category_id, status, sort)
    except READ_ERRORS as exc:
        build_index(conn, paths)
        rebuilt = f"tệp chỉ mục hỏng ({exc})"
        result = _run_search(aliases, paths, keyword, min_price, max_price, category_id, status, sort)
    result.rebuilt = rebuilt
    result.millis = (time.perf_counter() - started) * 1000
    return result


def _run_search(aliases: list, paths: Paths, keyword: str, min_price: int | None, max_price: int | None,
                category_id: int | None, status: int | None, sort: str) -> SearchResult:
    """Bước 2 đến bước 6 của luồng B trên chỉ mục đang có. [Ch.8 · O(log V + df + k log k)]"""
    result = SearchResult(keyword, expand_keyword(aliases, keyword))
    names = [keyword] + result.expansions
    with IndexFiles(paths) as files:
        best = _match_names(files, names, False, result)
        if not best:
            best = _match_names(files, names, True, result)
            result.folded = bool(best)
        if not best and (name := damaged_file(paths)):
            raise IndexCorrupt(f"{name} sai mã kiểm tra")
        hits = []
        for k, score in best.items():
            card = storage.read_card(files.items, k)
            if ((status is None or card.status == status)
                    and (category_id is None or card.category_id == category_id)
                    and (min_price is None or card.price >= min_price)
                    and (max_price is None or card.price <= max_price)):
                hits.append(Hit(card, score))
    if sort == "price":
        result.hits = merge_sort(hits, key=lambda h: (h.card.price, -h.score, h.card.code))
    else:
        result.hits = merge_sort(hits, key=lambda h: (-h.score, h.card.price, h.card.code))
    return result


def find_card(conn: sqlite3.Connection, paths: Paths, code: str) -> tuple[storage.Card | None, int]:
    """Tra mã nhãn bằng tệp băm rồi đọc thẻ, trả về (thẻ, số lần dò). [Ch.14 · trung bình O(1)]"""
    ensure_index(conn, paths)
    for attempt in (1, 2):
        try:
            with IndexFiles(paths) as files:
                k, probes = storage.lookup_code(files.code_hash, files.slots, code)
                if k is None:
                    if damaged_file(paths):
                        raise IndexCorrupt("code_hash.dat sai mã kiểm tra")
                    return None, probes
                card = storage.read_card(files.items, k)
                if card.code != code:
                    raise IndexCorrupt("code_hash.dat trỏ sai thẻ")
                return card, probes
        except READ_ERRORS:
            if attempt == 2:
                raise
            build_index(conn, paths)
    return None, 0
