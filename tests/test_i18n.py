"""Kiểm thử bản dịch: không câu nào hiện trên giao diện mà thiếu tiếng Trung hoặc tiếng Anh."""

import ast
import json
import re

import pytest

from src import bench, db
from src.webui import WEB_DIR
from tests.conftest import DAY, ROOT

CODES = ["zh-Hant", "en"]
VIETNAMESE = re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.I)
NUMBER = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?"
WORDS = {code: json.loads((WEB_DIR / "i18n" / f"{code}.json").read_text(encoding="utf-8")) for code in CODES}


def compile_template(source):
    """Đổi mẫu câu thành biểu thức chính quy, cùng luật với js/i18n.js."""
    out = ""
    for piece in re.split(r"(\{\w+\})", source):
        name = piece[1:-1] if re.fullmatch(r"\{\w+\}", piece) else None
        out += re.escape(piece) if name is None else f"({NUMBER})" if name[0] == "n" else "(.*?)" if name[0] == "x" else "(.+?)"
    return re.compile(out)


def translate(text, code):
    """Bản Python của hàm tr() trong js/i18n.js, dùng để kiểm tra độ phủ."""
    server = WORDS[code]["server"]
    lowered = {k.lower(): v for k, v in server.items()}
    if text.lower() in lowered:
        return lowered[text.lower()]
    if re.fullmatch(NUMBER, text):
        return text.translate(str.maketrans(".,", ",."))
    for source, target in server.items():
        if "{" in source and (m := compile_template(source).fullmatch(text)):
            names = re.findall(r"\{(\w+)\}", source)
            for name, value in zip(names, m.groups(), strict=True):
                target = target.replace("{" + name + "}", value if name[0] in "xl" else translate(value, code))
            return target
    if "; " in text:
        return "; ".join(translate(part, code) for part in text.split("; "))
    return text


@pytest.mark.parametrize("code", CODES)
def test_tham_so_cua_ban_dich_khop_ban_goc(code):
    for section in ("ui", "server"):
        for source, target in WORDS[code][section].items():
            wanted, got = (set(re.findall(r"\{(\w+)[|}]", s)) for s in (source, target))
            # n được phép thừa hoặc thiếu: "món chờ tặng" cần biết n để chọn item hay items
            assert got ^ wanted <= {"n"}, (code, source, target)
            if code == "zh-Hant" or section == "ui":
                assert not VIETNAMESE.search(target.replace("bàn học", "")), (code, target)
    assert WORDS["en"]["ui"].keys() == WORDS["zh-Hant"]["ui"].keys()
    assert WORDS["en"]["server"].keys() == WORDS["zh-Hant"]["server"].keys()


def test_moi_cau_trong_js_deu_co_ban_dich():
    known = WORDS["en"]["ui"].keys()
    for path in (WEB_DIR / "js").rglob("*.js"):
        code = re.sub(r"^\s*//.*$|\s//\s.*$|/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.M | re.S)
        for text in re.findall(r'"((?:[^"\\\n]|\\.)*)"', code):
            if VIETNAMESE.search(text) and "\\r\\n" not in text and text != "Tiếng Việt":
                assert text in known, f"{path.name}: {text}"
        assert not [t for t in re.findall(r"`([^`]*)`", code) if VIETNAMESE.search(t)], path.name


def templates(node):
    """Các dạng có thể có của một biểu thức chuỗi, chỗ chèn giá trị được thay bằng số 7."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.JoinedStr):
        return ["".join(v.value if isinstance(v, ast.Constant) else "7" for v in node.values)]
    if isinstance(node, ast.BinOp):
        return [a + b for a in templates(node.left) for b in templates(node.right)]
    if isinstance(node, ast.IfExp):
        return templates(node.body) + templates(node.orelse)
    return ["7"]


@pytest.mark.parametrize("code", CODES)
def test_moi_thong_bao_loi_deu_co_ban_dich(code):
    checked = 0
    for path in (ROOT / "src").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            texts = []
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("AppError", "IndexCorrupt") and node.args:
                texts = templates(node.args[0])
            elif isinstance(node, ast.Dict) and path.name in ("webui.py", "api.py"):
                texts = [t for k, v in zip(node.keys, node.values, strict=True)
                         if isinstance(k, ast.Constant) and k.value == "error" for t in templates(v)]
            for line in "\n".join(texts).split("\n"):
                checked += 1
                assert not VIETNAMESE.search(translate(line.strip(), code)), f"{path.name}: {line}"
    assert checked > 50


@pytest.mark.parametrize("code", CODES)
def test_moi_ly_do_da_luu_deu_dich_duoc(sample, code):
    """Đi qua mọi luật L1 đến L6 và mọi thao tác, rồi dịch từng lý do trong cơ sở dữ liệu."""
    sample.add("Cốc", "NT", 50, 0, "tot", ask=300, day=DAY)
    sample.add("Đồ rẻ", "KH", 5, 9, "kem", day=DAY)
    sample.edit("KH0001", price=5, years=20, day=DAY)
    for status in (db.TO_DONATE, db.TO_RECYCLE, db.SELLING):
        sample.edit("GD0001", status=status, ask=900, day=DAY)
    for week in range(1, 9):
        sample.review(f"2027-{(week - 1) // 4 + 1:02d}-{(week - 1) % 4 * 7 + 4:02d}")
    for item, price in (("NT0001", 1200), ("NT0002", 400), ("NT0003", 600)):
        sample.sell(item, price)
    sample.add("Bàn", "NT", 2500, 3, "tot", day=DAY)
    sample.finish("QA0002")
    sample.finish("DT0002")
    reasons = {r[0] for r in sample.conn.execute("SELECT reason FROM listings UNION SELECT reason FROM price_history")}
    text = "\n".join(reasons)
    for mark in ("(L1)", "(L2)", "(L4)", "(L5)", "(L6)", "chạm giá sàn", "tự đặt", "chọn tái chế", "Đã bán", "tối thiểu"):
        assert mark in text, mark
    for reason in reasons:
        assert not VIETNAMESE.search(translate(reason, code)), reason


@pytest.mark.parametrize("code", CODES)
def test_tri_thuc_va_bao_cao_toc_do(store, code):
    for row in [*db.categories(store.conn), *db.conditions(store.conn)]:
        assert not VIETNAMESE.search(translate(row["name"], code))
    log = []
    text = bench.to_markdown(bench.run([100, 200], log.append))
    for line in log + [line for line in text.splitlines() if line and not line.startswith("|")]:
        heading, line = line.startswith("## "), line.strip("#- ")
        if heading and (m := re.fullmatch(r"(.+): (.+) và (.+)", line)):
            assert not any(VIETNAMESE.search(translate(part, code)) for part in m.groups()), line
        else:
            assert not VIETNAMESE.search(translate(line, code)), line


def test_viet_so_theo_tung_tieng():
    reason = "còn dùng được; 2.500 x 0,9^3 x 0,75 x 0,8622 = 1.179, làm tròn 1.180"
    assert translate(reason, "en") == "still usable; 2,500 × 0.9^3 × 0.75 × 0.8622 = 1,179, rounded to 1,180"
    assert translate(reason, "zh-Hant") == "仍可使用; 2,500 × 0.9^3 × 0.75 × 0.8622 = 1,179，四捨五入為 1,180"
