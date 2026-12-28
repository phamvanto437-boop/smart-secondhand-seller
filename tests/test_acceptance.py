"""TC1 đến TC13 ở mục 10.2 của đặc tả; tên hàm ghi rõ mã ca kiểm thử."""

import csv
import shutil

import pytest

from src import bench, db, planner
from src.errors import AppError
from tests.conftest import DAY, SAMPLE

TABLES = ["items", "listings", "price_history", "sales"]
ACTION = {1: "Bán", 2: "Tặng", 3: "Tái chế"}


def codes(result):
    return [h.card.code for h in result.hits]


def row_counts(store):
    return [store.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES]


def test_tc01_nhap_12_mon_mau(store):
    added = store.import_csv(SAMPLE.read_bytes(), DAY)
    with open(SAMPLE, encoding="utf-8-sig", newline="") as f:
        expected = list(csv.DictReader(f))
    assert len(added) == len(expected) == 12
    for a, want in zip(added, expected, strict=True):
        got = (a.item["code"], a.item["name"], a.suggestion.price, ACTION[a.item["status"]])
        assert got == (want["expected_code"], want["name"], int(want["expected_price"]), want["expected_action"])
        assert a.item["reason"]
    laptop = added[0].suggestion
    assert (laptop.low, laptop.high, laptop.floor) == (8640, 10560, 5760)


@pytest.mark.parametrize("bad", [{"price": 0}, {"category": "XX"}, {"price": -5}, {"price": "abc"},
                                 {"condition": "moi"}, {"years": -1}, {"years": "nan"}, {"name": "  "}])
def test_tc02_du_lieu_sai_khong_ghi_gi(sample, bad):
    before = row_counts(sample)
    values = {"name": "Thử", "category": "NT", "price": 100, "years": 1, "condition": "tot", **bad}
    with pytest.raises(AppError) as error:
        sample.add(**values)
    assert str(error.value)
    assert row_counts(sample) == before


@pytest.mark.parametrize("keyword", ["書桌", "desk", "bàn học", "ban hoc"])
def test_tc03_ba_thu_tieng_cung_ket_qua(sample, keyword):
    assert codes(sample.find(keyword)) == ["NT0002", "NT0003", "NT0001"]


def test_tc04_mot_chu_han_va_khong_dau(sample):
    assert codes(sample.find("桌")) == ["NT0001"]
    assert codes(sample.find("quat dung")) == ["GD0002"]


def test_tc05_khong_tim_thay_thi_khong_loi(sample):
    assert codes(sample.find("tủ lạnh")) == []


def test_tc06_loc_theo_gia(sample):
    assert codes(sample.find("bàn học", max_price=1000)) == ["NT0002", "NT0003"]


def test_tc07_tra_ma_nhan(sample):
    rows = db.list_items(sample.conn)
    assert len(rows) == 12
    for row in rows:
        item, history, probes = sample.show(row["code"])
        assert tuple(item) == tuple(row)
        assert history and probes >= 1
    with pytest.raises(AppError, match="ZZ9999"):
        sample.show("ZZ9999")


def test_tc08_xoa_chi_muc_tu_lap_lai(sample):
    sample.find("laptop")
    shutil.rmtree(sample.paths.index)
    assert codes(sample.find("laptop")) == ["DT0001"]
    assert {p.name for p in sample.paths.index.iterdir()} == {
        "vocab.idx", "postings.dat", "items.dat", "code_hash.dat", "meta.json"}


def test_tc09_ra_soat_ba_lan(sample):
    assert sample.review("2026-12-31").changes == []
    second = sample.review("2027-01-04")
    assert len(second.changes) == 10
    assert {d.rule for _, d in second.changes} == {"L4"}
    assert sample.show("DT0001")[0]["current_price"] == 8640
    assert sample.review("2027-01-04").changes == []
    assert sample.show("DT0001")[0]["current_price"] == 8640


def test_tc10_ha_den_gia_san_roi_tang(store):
    # 50 x 0,75 = 37,5 làm tròn 40, giá sàn 20; tình trạng tốt nên không bị luật L2 đưa sang tặng
    added = store.add("Cốc sứ", "NT", 50, 0, "tot", day=DAY)
    assert (added.suggestion.price, added.suggestion.floor, added.item["status"]) == (40, 20, db.SELLING)
    prices, states = [], []
    for day in ("2027-01-04", "2027-01-11", "2027-01-18"):
        store.review(day)
        item = store.show(added.item["code"])[0]
        prices.append(item["current_price"])
        states.append(item["status"])
    assert prices == [30, 20, 20]
    assert states == [db.SELLING, db.SELLING, db.TO_DONATE]


def test_tc11_ke_hoach_4_gio(sample):
    r = sample.plan(4, exact=True)
    assert (r.greedy.money, r.greedy.minutes) == (15560, 215)
    assert [j.code for j in r.greedy.jobs] == ["DT0001", "KH0001", "QA0001", "DT0003", "GD0001", "SA0001", "GD0002"]
    assert (r.exact.money, r.exact.minutes) == (16080, 230)
    assert [j.code for j in r.exact.jobs] == ["DT0001", "KH0001", "QA0001", "DT0003", "GD0001", "NT0001"]
    assert (r.exact.steps, planner.full_tree(10)) == (89, 2047)


def test_tc11_ke_hoach_2_gio(sample):
    r = sample.plan(2, exact=True)
    assert (r.greedy.money, len(r.greedy.jobs), r.greedy.minutes) == (12680, 4, 110)
    assert (r.exact.money, len(r.exact.jobs), r.exact.minutes) == (12820, 3, 120)


def test_tc12_hoc_tu_gia_ban_that(sample):
    for code, price in (("NT0001", 1200), ("NT0002", 400), ("NT0003", 600)):
        sample.sell(code, price, DAY)
    row = next(r for r in sample.report().rows if r["category"] == "Nội thất")
    assert (row["income"], row["sold_ratio"], row["sold_items"]) == (2200, 0.86, 3)
    again = sample.add("書桌 IKEA", "NT", 2500, 3, "tot", "bàn trắng 120 cm", day=DAY)
    assert again.suggestion.price == 1180
    assert again.suggestion.base_price == again.item["base_price"] == 1370


def test_tc13_do_hieu_nang_ba_muc():
    report = bench.run([200, 500, 1000])     # cỡ nhỏ để kiểm thử nhanh; cỡ thật chạy bằng lệnh bench
    assert len(report.pairs) == 4 * 3 + 3
    for pair in report.pairs:
        assert pair.fast_steps > 0 and pair.slow_steps > 0
        assert pair.same is (None if pair.task == "Chọn món để bán" else True), pair
    text = bench.to_markdown(report)
    assert "Cấu hình máy" in text and "KHÔNG" not in text
