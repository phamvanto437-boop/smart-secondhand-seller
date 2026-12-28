"""AC1: chạy đủ các lệnh ở mục 9 bằng tiến trình thật, đọc đầu ra UTF-8."""

import os
import subprocess
import sys

import pytest

from tests.conftest import DAY, ROOT, new_store

COMMANDS = ["import", "add", "find", "show", "review", "plan", "sold", "done", "report", "index", "bench",
            "edit", "list", "config", "gui"]


def call(kho, *args, code=0):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    r = subprocess.run([sys.executable, str(ROOT / "main.py"), "--data", new_store(kho), *args], capture_output=True, env=env)
    out, err = r.stdout.decode("utf-8").replace("\r\n", "\n"), r.stderr.decode("utf-8").replace("\r\n", "\n")
    assert r.returncode == code, out + err
    assert "Traceback" not in err
    return out if code == 0 else err


def test_cac_lenh_muc_9_chay_lien_tuc(tmp_path):
    kho = tmp_path / "kho có dấu 桌"      # thư mục có dấu, chữ Hán và khoảng trắng
    out = call(kho, "import", str(ROOT / "data" / "seed" / "items.csv"), "--date", DAY)
    assert "Đã nhập 12 món: 10 bán, 1 tặng, 1 tái chế" in out
    out = call(kho, "add", "書桌 IKEA", "--cat", "NT", "--price", "2500", "--years", "3", "--cond", "tot",
               "--desc", "bàn trắng 120 cm", "--date", DAY)
    assert out.splitlines() == [
        "Đã thêm NT0004: 書桌 IKEA",
        "Giá gợi ý : 1.370 NT$ (khoảng 1.230 đến 1.510, giá sàn 820)",
        "Xử lý     : BÁN",
        "Lý do     : còn dùng được; 2.500 x 0,9^3 x 0,75 x 1,00 = 1.367, làm tròn 1.370"]
    out = call(kho, "find", "bàn học", "--max", "1000", "--sort", "price")
    assert out.splitlines()[-4:] == [
        'Từ khóa: "bàn học" (mở rộng: 書桌, desk), giá tối đa 1.000 NT$',
        "1. NT0002  Bàn học gấp gọn  450 NT$   tạm được",
        "2. NT0003  Desk 100 cm      730 NT$   tốt",
        "Tìm thấy 2 món"]
    assert "書桌 IKEA" in call(kho, "show", "NT0001")
    assert "hạ giá 11" in call(kho, "review", "--date", "2027-01-04")
    assert "Vét cạn" in call(kho, "plan", "--hours", "4", "--exact")
    assert "thu 1.200 NT$" in call(kho, "sold", "NT0001", "--price", "1200")
    assert "Đã tặng" in call(kho, "done", "QA0002")
    assert "1.200" in call(kho, "report")
    assert "vocab.idx" in call(kho, "index")
    target = tmp_path / "benchmark.md"
    out = call(kho, "bench", "--quick", "--output", str(target))
    assert "Cấu hình máy" in out and "KHÔNG" not in out
    assert "Cùng kết quả" in target.read_text(encoding="utf-8")


def test_ke_hoach_in_dung_mau(tmp_path):
    call(tmp_path, "import", str(ROOT / "data" / "seed" / "items.csv"), "--date", DAY)
    assert call(tmp_path, "plan", "--hours", "4", "--exact").splitlines()[:5] == [
        "Tham lam: 15.560 NT$, 215/240 phút",
        "  DT0001, KH0001, QA0001, DT0003, GD0001, SA0001, GD0002",
        "Vét cạn : 16.080 NT$, 230/240 phút",
        "  DT0001, KH0001, QA0001, DT0003, GD0001, NT0001",
        "Chênh lệch 520 NT$"]


@pytest.mark.parametrize("args", [
    ["add", "x", "--cat", "NT", "--price", "0", "--years", "1", "--cond", "tot"],
    ["add", "x", "--cat", "XX", "--price", "5", "--years", "1", "--cond", "tot"],
    ["show", "ZZ9999"], ["sold", "ZZ9999", "--price", "5"], ["import", "khong_co.csv"], ["plan", "--hours", "0"],
    ["review", "--date", "4/1/2027"], ["find", "!!!"], ["edit", "NT0001"], ["find", "a", "--min", "5", "--max", "1"]])
def test_loi_thi_bao_ro_va_tra_ma_1(tmp_path, args):
    assert call(tmp_path, *args, code=1).startswith("Lỗi: ")


def test_tim_khong_thay_van_la_thanh_cong(tmp_path):
    assert "Không tìm thấy món nào" in call(tmp_path, "find", "tủ lạnh")


@pytest.mark.parametrize("name", COMMANDS)
def test_moi_lenh_co_tro_giup(tmp_path, name):
    assert "--help" in call(tmp_path, name, "--help")


def test_config_han_don_nha(tmp_path):
    assert "2027-01-20" in call(tmp_path, "config", "--move-out", "2027-01-20")
    assert "2027-01-20" in call(tmp_path, "config")
    assert "Chưa đặt" in call(tmp_path, "config", "--no-move-out")
