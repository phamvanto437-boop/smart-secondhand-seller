"""Đồ dùng chung cho kiểm thử: mỗi ca chạy trên một kho tạm riêng, không đụng tới data/app.db."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.service import Store  # noqa: E402

SAMPLE = ROOT / "data" / "seed" / "items.csv"
DAY = "2026-12-28"   # ngày nhập dữ liệu mẫu theo mục 10.2


def new_store(folder):
    """Thư mục kho mới với cấu hình mặc định, để kiểm thử không phụ thuộc config.json người dùng đã sửa."""
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "config.json").exists():
        (folder / "config.json").write_text("{}", encoding="utf-8")
    return str(folder)


@pytest.fixture
def store(tmp_path):
    """Kho trống trong thư mục tạm."""
    with Store(new_store(tmp_path / "kho")) as s:
        yield s


@pytest.fixture
def sample(store):
    """Kho đã nhập 12 món mẫu ngày 2026-12-28."""
    store.import_csv(SAMPLE.read_bytes(), DAY)
    return store
