"""Đường dẫn dữ liệu và các ngưỡng trong config.json."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields
from datetime import date
from pathlib import Path

from .errors import AppError

ROOT = Path(__file__).resolve().parent.parent
LANGUAGES = ("zh-Hant", "en", "vi")


@dataclass(frozen=True)
class Paths:
    """Vị trí các tệp của một kho đồ."""

    data: Path
    config: Path
    seed: Path

    @property
    def db(self) -> Path:
        """Tệp SQLite, nơi giữ bản gốc của mọi dữ liệu. [Phụ trợ · O(1)]"""
        return self.data / "app.db"

    @property
    def index(self) -> Path:
        """Thư mục bốn tệp chỉ mục và meta.json. [Phụ trợ · O(1)]"""
        return self.data / "index"


def make_paths(data_dir: str | None = None) -> Paths:
    """Kho mặc định nằm ở data/; kho riêng (--data) có config.json của riêng nó. [Phụ trợ · O(1)]"""
    seed = ROOT / "data" / "seed"
    if data_dir is None:
        return Paths(ROOT / "data", ROOT / "config.json", seed)
    folder = Path(data_dir).resolve()
    return Paths(folder, folder / "config.json", seed)


@dataclass
class Config:
    """Các ngưỡng của hệ thống; giá trị mặc định đúng theo đặc tả."""

    move_out_date: str | None = None   # hạn dọn nhà, dạng YYYY-MM-DD (FR14)
    review_days: int = 7               # chu kỳ rà soát bình thường
    rush_review_days: int = 3          # chu kỳ rà soát khi sắp dọn nhà
    rush_window_days: int = 14         # còn dưới ngần này ngày thì coi là sắp dọn nhà
    price_step: int = 10               # làm tròn giá tới bội số này, cũng là giá tối thiểu
    range_low: float = 0.90            # khoảng giá: từ 90%
    range_high: float = 1.10           # đến 110% của giá gợi ý
    floor_ratio: float = 0.60          # giá sàn: 60% của giá gợi ý
    markdown_rate: float = 0.10        # mỗi lần hạ 10%
    min_markdown: int = 10             # và ít nhất 10 đồng
    donate_below: int = 100            # dưới mức này thì có thể chuyển sang tặng (L2, L5)
    factor_min: float = 0.70           # chặn dưới của hệ số thị trường
    factor_max: float = 1.20           # chặn trên của hệ số thị trường
    factor_min_sales: int = 3          # cần ít nhất 3 món đã bán mới học
    factor_max_sales: int = 10         # chỉ nhìn 10 món bán gần nhất
    exact_max_items: int = 20          # vét cạn chỉ chạy tới 20 món
    language: str = "zh-Hant"          # tiếng của giao diện: zh-Hant, en hoặc vi


def _check(cfg: Config) -> None:
    """Báo lỗi khi một ngưỡng trong config.json có giá trị vô lý. [Phụ trợ · O(1)]"""
    for f in fields(Config):
        value, default = getattr(cfg, f.name), f.default
        if f.name == "move_out_date":
            if value is not None:
                try:
                    cfg.move_out_date = date.fromisoformat(str(value)).isoformat()
                except ValueError:
                    raise AppError(f"config.json: move_out_date '{value}' phải có dạng 2027-01-20") from None
            continue
        if f.name == "language":
            if value not in LANGUAGES:
                raise AppError(f"config.json: language phải là một trong: {', '.join(LANGUAGES)}")
            continue
        ok = isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0
        if ok and isinstance(default, int):
            ok = isinstance(value, int)
        if not ok:
            raise AppError(f"config.json: {f.name} = {value!r} không hợp lệ (mặc định là {default})")
    if not (cfg.range_low <= 1 <= cfg.range_high and cfg.floor_ratio <= 1 and cfg.markdown_rate < 1):
        raise AppError("config.json: khoảng giá phải chứa 100%, giá sàn tối đa 100%, mức hạ giá dưới 100%")
    if cfg.factor_min > cfg.factor_max or cfg.factor_min_sales > cfg.factor_max_sales:
        raise AppError("config.json: giá trị min của hệ số thị trường đang lớn hơn max")
    if cfg.exact_max_items > 25:
        raise AppError("config.json: exact_max_items tối đa là 25, vì vét cạn tốn O(2^n)")


def load_config(paths: Paths) -> Config:
    """Đọc config.json; thiếu tệp hoặc thiếu mục nào thì dùng mặc định. [Phụ trợ · O(1)]"""
    source = paths.config if paths.config.exists() else ROOT / "config.json"
    raw: dict = {}
    if source.exists():
        try:
            raw = json.loads(source.read_text(encoding="utf-8-sig"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise AppError(f"Không đọc được {source.name}: {exc}") from None
        if not isinstance(raw, dict):
            raise AppError(f"{source.name} phải là một đối tượng JSON, dạng {{...}}")
    known = {f.name for f in fields(Config)}
    if source != paths.config:
        for own in ("move_out_date", "language"):   # của riêng từng kho, không mượn của kho chính
            raw.pop(own, None)
    cfg = Config(**{k: v for k, v in raw.items() if k in known})
    _check(cfg)
    return cfg


def save_config(paths: Paths, cfg: Config) -> None:
    """Ghi config.json qua tệp tạm để mất điện giữa chừng không làm hỏng tệp. [Phụ trợ · O(1)]"""
    _check(cfg)
    paths.config.parent.mkdir(parents=True, exist_ok=True)
    tmp = paths.config.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(asdict(cfg), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, paths.config)
