"""Kiểm thử từng mô đun: công thức, tách từ, sắp xếp, bản ghi, tệp băm và các trường hợp khó."""

import json
import random
import re
import sqlite3
from pathlib import Path

import pytest

from src import agent, db, indexer, planner, pricing, search, storage
from src.config import Config
from src.errors import AppError
from src.normalize import clip_utf8, index_terms, query_terms, strip_accents
from src.sorting import Steps, bubble_sort, merge_sort
from tests.conftest import DAY, ROOT, SAMPLE


# ---------- định giá ----------

@pytest.mark.parametrize("value, want", [(945, 950), (944.9999999999, 950), (94.4, 90), (4, 10), (0, 10), (1366.875, 1370)])
def test_lam_tron_nua_len(value, want):
    assert pricing.round_price(value) == want


def test_day_gia_laptop_qua_tung_tuan():
    price, seen = 9600, [9600]
    while price > 5760:
        price = pricing.markdown(price, 5760, Config())
        seen.append(price)
    assert seen == [9600, 8640, 7780, 7000, 6300, 5760]


def test_he_so_thi_truong_bi_chan_va_chi_nhin_10_mon(store):
    for i in range(12):
        code = store.add(f"Ghế {i}", "NT", 1000, 0, "tot", day=DAY).item["code"]
        store.sell(code, 10 if i < 2 else 3000, f"2027-01-{i + 1:02d}")
        factor = pricing.learn_factor(store.conn, 2, store.cfg)
        assert factor.sales == min(i + 1, 10)
        if i < 2:
            assert factor.value == 1.0
    assert factor.value == 1.2      # hai món bán rẻ nhất đã ra khỏi 10 món gần nhất
    assert factor.average > 1.2


def test_mau_in_dung_nhu_dac_ta(store):
    a = store.add("書桌 IKEA", "NT", 2500, 3, "tot", "bàn trắng 120 cm", day=DAY)
    assert a.item["reason"] == "còn dùng được; 2.500 x 0,9^3 x 0,75 x 1,00 = 1.367, làm tròn 1.370"
    assert (a.suggestion.low, a.suggestion.high, a.suggestion.floor) == (1230, 1510, 820)


# ---------- tách từ ----------

def test_tach_tu_theo_bang_8_5():
    assert index_terms("書桌椅") == ["書", "桌", "椅", "書桌", "桌椅"]
    assert index_terms("bàn học") == ["bàn", "học", "~ban", "~hoc"]
    assert query_terms("書桌椅") == ["書桌", "桌椅"]
    assert query_terms("桌") == ["桌"]
    assert strip_accents("Đèn đứng") == "Den dung"


def test_unicode_to_hop_san_va_tach_roi_nhu_nhau():
    import unicodedata
    assert index_terms(unicodedata.normalize("NFD", "Bàn học")) == index_terms("Bàn học")


def test_cat_ten_khong_cat_giua_chu():
    assert clip_utf8("書" * 20, 44).decode("utf-8") == "書" * 14
    assert clip_utf8("a" + "書" * 20, 44).decode("utf-8") == "a" + "書" * 14
    assert clip_utf8("ngắn", 44).decode("utf-8") == "ngắn"


# ---------- sắp xếp, đối chiếu với sorted() ----------

@pytest.mark.parametrize("size", [0, 1, 2, 3, 50, 257])
def test_sap_xep_khop_sorted_va_on_dinh(size):
    rng = random.Random(size)
    data = [(rng.randrange(10), i) for i in range(size)]
    want = sorted(data, key=lambda x: x[0])
    assert merge_sort(data, key=lambda x: x[0]) == want
    assert bubble_sort(data, key=lambda x: x[0]) == want


def test_so_buoc_tron_it_hon_noi_bot():
    data = list(range(300, 0, -1))
    a, b = Steps(), Steps()
    bubble_sort(data, steps=a)
    merge_sort(data, steps=b)
    assert a.count == 300 * 299 // 2 and b.count < 300 * 9


# ---------- bản ghi cố định và tệp băm ----------

def test_kich_thuoc_ban_ghi():
    assert (storage.CARD.size, indexer.VOCAB.size, indexer.POSTING.size, storage.SLOT.size) == (64, 80, 6, 16)


def test_fnv1a_theo_gia_tri_chuan():
    assert storage.fnv1a(b"") == 0x811C9DC5
    assert storage.fnv1a(b"a") == 0xE40C292C
    assert storage.fnv1a(b"foobar") == 0xBF9CF968


def test_so_o_la_so_nguyen_to_nho_nhat():
    assert [storage.slot_count(n) for n in (0, 7, 12, 1000)] == [2, 11, 19, 1429]


def test_tep_bam_khop_dict(tmp_path):
    codes = [f"{p}{i:04d}" for p in ("DT", "NT", "KH") for i in range(1, 401)]
    path = tmp_path / "hash"
    path.write_bytes(storage.build_hash(codes))
    truth, m = {c: k for k, c in enumerate(codes)}, storage.slot_count(len(codes))
    with open(path, "rb") as f:
        for code in codes + ["ZZ9999", "NT0000", "", "NT00000001", "書桌"]:
            assert storage.lookup_code(f, m, code)[0] == truth.get(code)


# ---------- tìm nhị phân và tệp đảo ngược ----------

def test_tim_nhi_phan_khop_tuan_tu(sample):
    sample.rebuild_index()
    with search.IndexFiles(sample.paths) as files:
        terms = [search.read_vocab(files.vocab, k).term.decode() for k in range(files.terms)]
        assert terms == sorted(terms, key=lambda t: t.encode("utf-8")) and len(set(terms)) == len(terms)
        for term in terms + ["không có", "~", "zzz", "龜"]:
            found, steps = search.binary_search(files.vocab, files.terms, term)
            assert found == search.linear_search(files.vocab, files.terms, term)[0]
            assert steps <= files.terms.bit_length()


def test_tim_kiem_khop_like_cua_sql(sample):
    """LIKE chỉ dùng ở đây để đối chiếu, đúng yêu cầu của mục 13."""
    for word in ("inch", "ikea", "cm", "bàn"):
        want = {r[0] for r in sample.conn.execute(
            "SELECT code FROM items i JOIN listings l ON l.item_id=i.id WHERE l.status=1 AND "
            "(LOWER(name) LIKE ? OR LOWER(description) LIKE ?)", (f"%{word}%", f"%{word}%"))}
        got = {h.card.code for h in search.search(sample.conn, sample.paths, word).hits}
        assert got == want or (word == "bàn" and got >= want)   # LOWER của SQLite không đổi chữ có dấu


def test_tim_kiem_chi_cham_sql_mot_lan(sample):
    sample.find("desk")
    seen = []
    sample.conn.set_trace_callback(seen.append)
    search.search(sample.conn, sample.paths, "desk")
    sample.conn.set_trace_callback(None)
    assert len(seen) == 1 and "aliases" in seen[0]


def test_khop_o_ten_xep_tren_khop_o_mo_ta(store):
    store.add("Giá treo", "KH", 9000, 0, "tot", "hợp với guitar")
    store.add("Guitar", "KH", 9000, 0, "tot")
    assert [h.card.code for h in store.find("guitar").hits] == ["KH0002", "KH0001"]


def test_ten_dai_va_tu_dai(store):
    long_word = "đ" * 100
    a = store.add("書" * 40, "KH", 100, 0, "tot", long_word)
    assert [h.card.code for h in store.find(long_word).hits] == [a.item["code"]]
    hit = store.find("書書").hits[0]
    assert hit.card.name == "書" * 14
    assert store.show(a.item["code"])[0]["name"] == "書" * 40


# ---------- chỉ mục luôn khớp với cơ sở dữ liệu ----------

def same_as_db(store):
    """Mọi thẻ trong items.dat phải trùng với SQL."""
    with search.IndexFiles(store.paths) as files:
        cards = [storage.read_card(files.items, k) for k in range(files.items_count)]
    return [(c.code, c.price, c.floor, c.status) for c in cards] == [
        (r["code"], r["current_price"], r["floor_price"], r["status"]) for r in db.list_items(store.conn)]


def test_sua_gia_tai_cho_khong_phai_lap_lai(sample):
    sample.find("laptop")
    built = indexer.read_meta(sample.paths)["built_at"], indexer.read_meta(sample.paths)["build_ms"]
    sample.review("2027-01-04")
    sample.sell("SA0001", 300, "2027-01-05")
    sample.finish("QA0002", "2027-01-05")
    sample.edit("GD0001", ask=500)
    assert indexer.why_stale(sample.paths) is None
    meta = indexer.read_meta(sample.paths)
    assert (meta["built_at"], meta["build_ms"]) == built
    assert same_as_db(sample)
    assert sample.find("laptop").hits[0].card.price == 8640
    assert sample.find("laptop").rebuilt is None


def test_chuong_trinh_khac_ghi_vao_db_thi_chi_muc_tu_cu(sample):
    sample.find("laptop")
    other = sqlite3.connect(sample.paths.db)
    other.execute("UPDATE items SET name='Máy giặt lạ' WHERE code='DT0001'")
    other.commit()
    other.close()
    assert indexer.why_stale(sample.paths)
    assert [h.card.code for h in sample.find("máy giặt").hits] == ["DT0001"]


def test_ghi_xen_giua_hai_buoc_thi_khong_sua_tai_cho(sample):
    sample.find("laptop")
    before = indexer.before_write(sample.paths)
    for _ in range(2):
        with db.transaction(sample.conn):
            sample.conn.execute("UPDATE listings SET current_price = current_price + 10 WHERE item_id = 1")
    assert indexer.patch_cards(sample.paths, before, [("DT0001", 1, 1, 1)]) is False
    sample.find("laptop")
    assert same_as_db(sample)


@pytest.mark.parametrize("name", ["vocab.idx", "postings.dat", "items.dat", "code_hash.dat", "meta.json"])
@pytest.mark.parametrize("damage", ["cut", "noise", "gone"])
def test_tep_chi_muc_hong_thi_tu_lap_lai(sample, name, damage):
    sample.find("laptop")
    path = sample.paths.index / name
    data = path.read_bytes()
    if damage == "cut":
        path.write_bytes(data[: len(data) // 2])
    elif damage == "noise":
        path.write_bytes(bytes(b ^ 0xA5 for b in data))
    else:
        path.unlink()
    assert [h.card.code for h in sample.find("laptop").hits] == ["DT0001"]
    assert sample.show("KH0001")[0]["name"] == "Xe đạp"


def test_thay_app_db_khac_thi_khong_dung_chi_muc_cu(tmp_path):
    from src.service import Store
    folder = tmp_path / "kho"
    with Store(str(folder)) as s:
        s.add("Laptop", "DT", 1000, 0, "tot")
        s.find("laptop")
    (folder / "app.db").unlink()
    with Store(str(folder)) as s:
        s.add("Ghế", "NT", 1000, 0, "tot")
        assert s.find("laptop").hits == []
        assert len(s.find("ghế").hits) == 1


# ---------- tác tử ----------

def test_luat_theo_thu_tu():
    cfg = Config()
    s = pricing.suggest_price(300, 3, 0.3, 0.35, 1.0, cfg)
    broken = agent.decide(agent.Situation(agent.INTAKE, usable=False, worst_condition=True, suggestion=s), cfg)
    assert broken.rule == "L1"
    assert agent.decide(agent.Situation(agent.INTAKE, worst_condition=True, suggestion=s), cfg).rule == "L2"
    assert agent.decide(agent.Situation(agent.INTAKE, suggestion=s), cfg).rule == "L3"
    for price, floor, rule in ((200, 100, "L4"), (90, 90, "L5"), (100, 100, "L6")):
        assert agent.decide(agent.Situation(agent.REVIEW, price=price, floor=floor), cfg).rule == rule


def test_quen_nhieu_tuan_van_chi_giam_mot_bac(sample):
    sample.review("2027-06-01")
    item = sample.show("DT0001")[0]
    assert (item["current_price"], item["next_review"]) == (8640, "2027-06-08")


def test_giu_gia_o_gia_san_tu_100(store):
    code = store.add("Đèn", "NT", 1000, 0, "tot", ask=450, day=DAY).item["code"]
    result = store.review("2027-01-04")
    assert [d.rule for _, d in result.changes] == ["L6"]
    assert store.show(code)[0]["status"] == db.SELLING


def test_han_don_nha_rut_chu_ky(sample):
    sample.set_move_out("2027-01-15")
    assert agent.review_schedule(sample.cfg, "2027-01-01") == (14, False, 7)    # còn đúng 14 ngày: chưa gấp
    assert agent.review_schedule(sample.cfg, "2027-01-02") == (13, True, 3)
    assert agent.review_schedule(sample.cfg, "2027-01-16")[1] is False
    # món nhập 28/12 hẹn 04/01, nhưng từ 02/01 đã gấp nên quá 3 ngày là đến hạn
    assert sample.review("2027-01-01").changes == []
    result = sample.review("2027-01-02")
    assert len(result.changes) == 10
    assert sample.show("DT0001")[0]["next_review"] == "2027-01-05"
    assert sample.review("2027-01-04").changes == []
    assert len(sample.review("2027-01-05").changes) == 10


def test_xem_truoc_khong_ghi_gi(sample):
    before = [tuple(r) for r in db.list_items(sample.conn)]
    assert len(sample.review("2027-01-04", dry_run=True).changes) == 10
    assert [tuple(r) for r in db.list_items(sample.conn)] == before


# ---------- kế hoạch, đối chiếu với thử mọi tập con ----------

def test_vet_can_dung_la_tot_nhat():
    from itertools import combinations
    rng = random.Random(7)
    for _ in range(60):
        jobs = [planner.Job(f"M{i}", "", rng.randrange(1, 60) * 10, rng.choice([15, 20, 30, 45, 60]))
                for i in range(rng.randrange(1, 10))]
        limit = rng.randrange(10, 240)
        want = max(sum(j.money for j in c) for r in range(len(jobs) + 1) for c in combinations(jobs, r)
                   if sum(j.minutes for j in c) <= limit)
        best, fair = planner.exhaustive(jobs, limit), planner.greedy(jobs, limit)
        assert best.money == want == sum(j.money for j in best.jobs)
        assert fair.money <= want and fair.minutes <= limit and best.minutes <= limit


def test_vet_can_chi_chay_toi_20_mon(store):
    for i in range(21):
        store.add(f"Ghế {i}", "NT", 1000 + i, 0, "tot")
    r = store.plan(4, exact=True)
    assert r.exact is None and "21 món" in r.exact_skipped and r.greedy.jobs


# ---------- sửa, ghi nhận, nhập CSV ----------

def test_sua_mon(sample):
    a = sample.edit("NT0001", condition="kem", day=DAY)
    assert (a.item["current_price"], a.item["base_price"]) == (640, 640)
    assert sample.edit("NT0001", ask=500).item["current_price"] == 500
    assert sample.edit("NT0001", ask=100).item["floor_price"] == 100          # giá tự đặt thấp hơn giá sàn cũ
    assert sample.edit("NT0001", status=db.TO_DONATE).item["next_review"] is None
    moved = sample.edit("NT0001", category="KH")
    assert moved.item["code"] == "KH0002"
    with pytest.raises(AppError):
        sample.show("NT0001")
    assert [h["new_price"] for h in sample.show("KH0002")[1]][:4] == [1370, 640, 500, 100]


def test_khong_ghi_nhan_hai_lan(sample):
    sample.sell("NT0001", 0, DAY)
    for action in (lambda: sample.sell("NT0001", 5), lambda: sample.finish("NT0001"),
                   lambda: sample.edit("NT0001", ask=5), lambda: sample.finish("NT0002"),
                   lambda: sample.sell("NT0002", -1), lambda: sample.sell("NT0002", 10, "2026-01-01")):
        with pytest.raises(AppError):
            action()
    r = sample.report()
    assert (r.sold, r.given, r.recycled) == (1, 0, 0)
    sample.finish("QA0002")
    sample.finish("DT0002")
    r = sample.report()
    assert (r.sold, r.given, r.recycled, r.counts[4]) == (1, 1, 1, 3)


def test_mon_nhap_ngay_tuong_lai_van_ban_duoc(store):
    code = store.add("Ghế", "NT", 1000, 0, "tot", day="2099-01-01").item["code"]
    with pytest.raises(AppError, match="sớm hơn"):
        store.sell(code, 100, "2098-12-31")
    assert store.sell(code, 100)[0]["sold_at"] == "2099-01-01"


def test_csv_mot_dong_sai_thi_khong_nhap_dong_nao(store):
    text = "name,category,buy_price,years_used,condition\nGhế,NT,100,1,tot\nBàn,XX,100,1,tot\n,NT,100,1,tot\n"
    with pytest.raises(AppError) as error:
        store.import_csv(text.encode("utf-8"))
    assert "dòng 3" in str(error.value) and "dòng 4" in str(error.value)
    assert db.list_items(store.conn) == []


def test_csv_tu_excel(store):
    """BOM, dấu chấm phẩy, tiêu đề tiếng Việt, số có dấu phẩy, tình trạng viết đầy đủ."""
    text = "\ufeffTên;Nhóm hàng;Giá mua;Số năm;Tình trạng;Dùng được\r\nGhế xoay;Nội thất;2.500;0,5;Như mới;có\r\n\r\n"
    a, = store.import_csv(text.encode("utf-8"))
    assert (a.item["buy_price"], a.item["years_used"], a.item["condition"]) == (2500, 0.5, "Như mới")
    for bad in (b"", b"a,b\n1,2\n", "tên,giá mua\n".encode("cp1258", "replace"), "書桌".encode("big5")):
        with pytest.raises(AppError):
            store.import_csv(bad)


def test_ten_co_ky_tu_la(store):
    a = store.add("Bàn'; DROP TABLE items;--\x00\n<b>x</b>", "NT", 100, 1, "tot")
    assert a.item["name"] == "Bàn'; DROP TABLE items;-- <b>x</b>"
    assert len(store.find("DROP TABLE").hits) == 1


# ---------- cơ sở dữ liệu ----------

def test_luoc_do_dung_7_bang_1_view(store):
    kinds = dict(store.conn.execute("SELECT type, COUNT(*) FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' GROUP BY type"))
    assert kinds == {"table": 7, "view": 1, "index": 2}
    assert store.conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    with pytest.raises(sqlite3.IntegrityError):
        store.conn.execute("INSERT INTO sales VALUES (999, 1, '2027-01-01')")
    spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8").split("```sql")[1].split("```")[0]
    assert re.sub(r"\s+", " ", spec).strip() == re.sub(r"\s+", " ", db.SCHEMA).strip()


def test_loi_giua_chung_thi_hoan_lai_ca_giao_dich(sample):
    before = [tuple(r) for r in db.list_items(sample.conn)]
    with pytest.raises(RuntimeError):
        with db.transaction(sample.conn):
            sample.conn.execute("DELETE FROM price_history")
            sample.conn.execute("UPDATE listings SET current_price = 1")
            raise RuntimeError("mất điện")
    assert [tuple(r) for r in db.list_items(sample.conn)] == before
    assert sample.show("DT0001")[1]


def test_sua_csv_tri_thuc_co_tac_dung_ngay(tmp_path):
    import shutil

    from src.config import Paths
    seed = tmp_path / "seed"
    shutil.copytree(ROOT / "data" / "seed", seed, copy_function=shutil.copyfile)
    paths = Paths(tmp_path, tmp_path / "config.json", seed)
    db.connect(paths).close()
    changed = db.file_signature(paths.db)
    db.connect(paths).close()
    assert db.file_signature(paths.db) == changed          # CSV không đổi thì không ghi gì
    file = seed / "categories.csv"
    file.write_text(file.read_text(encoding="utf-8").replace("0.10,60", "0.50,90"), encoding="utf-8")
    conn = db.connect(paths)
    assert tuple(conn.execute("SELECT yearly_dep, sell_minutes FROM categories WHERE prefix='NT'").fetchone()) == (0.5, 90)
    conn.close()
    file.write_text("id,prefix\n1,DT\n", encoding="utf-8")
    with pytest.raises(AppError, match="thiếu cột"):
        db.connect(paths)


def test_config_sai_thi_bao_ro(tmp_path):
    from src.config import load_config, make_paths
    paths = make_paths(str(tmp_path))
    for text in ("{", "[]", json.dumps({"review_days": 0}), json.dumps({"markdown_rate": "x"}),
                 json.dumps({"move_out_date": "20/1/2027"})):
        paths.config.write_text(text, encoding="utf-8")
        with pytest.raises(AppError):
            load_config(paths)
    paths.config.write_text('{"review_days": 5}', encoding="utf-8")
    assert load_config(paths).review_days == 5


# ---------- dữ liệu demo và quy ước mã nguồn ----------

def test_kho_demo_du_100_mon_ba_thu_tieng_sau_nhom(store):
    added = store.import_csv((ROOT / "data" / "seed" / "demo_items.csv").read_bytes())
    names = [a.item["name"] for a in added]
    assert len(added) >= 100 and len({a.item["prefix"] for a in added}) == 6
    assert sum(bool(re.search(r"[\u4e00-\u9fff]", n)) for n in names) >= 25
    assert sum(strip_accents(n) != n for n in names) >= 25
    assert sum(n.isascii() for n in names) >= 25
    assert all(a.item["reason"] for a in added)


def test_bang_ten_goi_du_ba_thu_tieng(store):
    groups = {}
    for row in db.load_aliases(store.conn):
        groups.setdefault(row["group_id"], set()).add(row["lang"])
    assert 40 <= len(groups) <= 60
    assert all(langs == {"zh", "en", "vi"} for langs in groups.values())


SOURCES = [ROOT / "main.py", *sorted((ROOT / "src").glob("*.py"))]


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.name)
def test_moi_ham_ghi_chuong_va_do_phuc_tap(path):
    import ast
    for node in ast.walk(ast.parse(Path(path).read_text(encoding="utf-8"))):
        if isinstance(node, ast.FunctionDef):
            doc = ast.get_docstring(node) or ""
            assert re.search(r"\[(Ch\.|Phụ trợ|Giao diện)[^\]]* · ", doc), f"{path.name}: {node.name} thiếu chú thích"


def test_khong_dung_ham_co_san_cho_phan_can_chung_minh():
    for path in SOURCES:
        code = re.sub(r'""".*?"""|#.*', "", path.read_text(encoding="utf-8"), flags=re.S)
        assert not re.search(r"\bbisect\b|\bsorted\(|\.sort\(|\bLIKE\b", code), path.name


def test_loi_nhap_khong_lam_hong_chi_muc(sample):
    sample.find("laptop")
    with pytest.raises(AppError):
        sample.add("x", "NT", 0, 1, "tot")
    assert SAMPLE.exists() and indexer.why_stale(sample.paths) is None
