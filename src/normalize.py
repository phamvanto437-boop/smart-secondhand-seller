"""Tách từ tiếng Trung phồn thể, tiếng Anh và tiếng Việt (mục 8.5).

Ch.8: bước chuẩn bị cho tìm kiếm. Ch.20: xử lý ngôn ngữ ở mức đơn giản, không cần thư viện ngoài.
"""

from __future__ import annotations

import re
import unicodedata

HAN = "\u4e00-\u9fff"
FOLD_MARK = "~"        # đứng trước dạng bỏ dấu, để 'ban' gõ thật không lẫn với 'bàn' đã bỏ dấu
MAX_TERM_BYTES = 64    # bằng độ dài trường từ trong vocab.idx

_CHUNK = re.compile(rf"[{HAN}]+|[^\W_{HAN}]+")
_IS_HAN = re.compile(rf"[{HAN}]")


def clean(text: str) -> str:
    """Chuẩn hóa NFC, bỏ ký tự điều khiển và gộp khoảng trắng thừa. [Ch.8 · O(độ dài)]"""
    text = str(text).encode("utf-8", "replace").decode("utf-8")
    text = "".join(" " if unicodedata.category(ch) == "Cc" else ch for ch in text)
    return " ".join(unicodedata.normalize("NFC", text).split())


def lower_nfc(text: str) -> str:
    """Đưa về chữ thường và dạng Unicode NFC. [Ch.8 · O(độ dài)]"""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", text).lower())


def strip_accents(text: str) -> str:
    """Bỏ dấu tiếng Việt: 'Quạt đứng' thành 'Quat dung'. [Ch.8 · O(độ dài)]

    NFD tách chữ có dấu thành chữ gốc và dấu rồi bỏ dấu. Chữ đ không tách được nên đổi bằng tay.
    """
    decomposed = unicodedata.normalize("NFD", text)
    kept = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return unicodedata.normalize("NFC", kept.replace("đ", "d").replace("Đ", "D"))


def fold(text: str) -> str:
    """Dạng dùng để so tên gọi: chữ thường, bỏ dấu, gọn khoảng trắng. [Ch.8 · O(độ dài)]"""
    return " ".join(strip_accents(lower_nfc(text)).split())


def clip_utf8(text: str, limit: int) -> bytes:
    """Cắt chuỗi còn tối đa `limit` byte mà không cắt giữa một chữ. [Ch.14 · O(1)]

    Trong UTF-8, byte nối tiếp luôn có dạng 10xxxxxx, nên lùi tới khi gặp byte mở đầu.
    """
    raw = text.encode("utf-8")
    if len(raw) <= limit:
        return raw
    end = limit
    while end > 0 and raw[end] & 0xC0 == 0x80:
        end -= 1
    return raw[:end]


def _clip_term(term: str) -> str:
    """Giữ mỗi từ trong 64 byte để vừa bản ghi của vocab.idx. [Ch.14 · O(1)]"""
    return clip_utf8(term, MAX_TERM_BYTES).decode("utf-8")


def index_terms(text: str) -> list[str]:
    """Các từ để lập chỉ mục, giữ cả từ lặp lại để đếm tf. [Ch.14 · O(độ dài)]

    '書桌椅'  thành 書, 桌, 椅, 書桌, 桌椅.
    'bàn học' thành bàn, học, ~ban, ~hoc.
    """
    terms: list[str] = []
    folded: list[str] = []
    for chunk in _CHUNK.findall(lower_nfc(text)):
        if _IS_HAN.match(chunk):
            terms.extend(chunk)
            terms.extend(chunk[i:i + 2] for i in range(len(chunk) - 1))
        else:
            terms.append(_clip_term(chunk))
            folded.append(_clip_term(FOLD_MARK + strip_accents(chunk)))
    return terms + folded


def query_terms(text: str, folded: bool = False) -> list[str]:
    """Các từ khác nhau trong câu tìm. [Ch.8 · O(độ dài)]

    Chuỗi từ hai chữ Hán trở lên chỉ dùng các cặp; một chữ Hán thì dùng chữ đơn.
    `folded=True` dùng dạng bỏ dấu cho chữ Latin.
    """
    terms: list[str] = []
    for chunk in _CHUNK.findall(lower_nfc(text)):
        if _IS_HAN.match(chunk):
            terms.extend([chunk] if len(chunk) == 1 else
                         [chunk[i:i + 2] for i in range(len(chunk) - 1)])
        elif folded:
            terms.append(_clip_term(FOLD_MARK + strip_accents(chunk)))
        else:
            terms.append(_clip_term(chunk))
    return list(dict.fromkeys(terms))
