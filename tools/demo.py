"""Chạy lần lượt đủ 11 lệnh ở mục 9 trên một kho riêng, lưu đầu ra vào docs/demo_output.md (AC1)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "data" / "demo_run"
DAY = "2026-12-28"

COMMANDS = [
    ["import", "data/seed/items.csv", "--date", DAY],
    ["add", "書桌 IKEA", "--cat", "NT", "--price", "2500", "--years", "3", "--cond", "tot",
     "--desc", "bàn trắng 120 cm", "--date", DAY],
    ["find", "書桌"],
    ["find", "ban hoc"],
    ["find", "bàn học", "--max", "1000", "--sort", "price"],
    ["show", "NT0001"],
    ["plan", "--hours", "4", "--exact"],
    ["review", "--date", "2026-12-31"],
    ["review", "--date", "2027-01-04"],
    ["sold", "NT0001", "--price", "1200", "--date", "2027-01-05"],
    ["sold", "NT0002", "--price", "400", "--date", "2027-01-05"],
    ["sold", "NT0003", "--price", "600", "--date", "2027-01-05"],
    ["done", "QA0002", "--date", "2027-01-05"],
    ["report"],
    ["config", "--move-out", "2027-01-20"],
    ["review", "--date", "2027-01-08"],
    ["index"],
    ["bench", "--quick", "--output", "data/demo_run/benchmark.md"],
]


def main() -> int:
    """Chạy từng lệnh, dừng ngay khi có lệnh lỗi. [Phụ trợ · O(số lệnh)]"""
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    shutil.rmtree(STORE, ignore_errors=True)
    log = ["# Kết quả chạy các lệnh ở mục 9", "", "Tạo bằng `python tools/demo.py`, trên kho riêng `data/demo_run`.", ""]
    for args in COMMANDS:
        shown = " ".join(f'"{a}"' if " " in a else a for a in args)
        print(f"\n> python main.py {shown}", flush=True)
        r = subprocess.run([sys.executable, "main.py", "--data", str(STORE), *args], cwd=ROOT, capture_output=True)
        out = (r.stdout + r.stderr).decode("utf-8").replace("\r\n", "\n").replace(str(ROOT), ".").rstrip()
        print(out)
        log += ["```", f"> python main.py {shown}", out, "```", ""]
        if r.returncode:
            print(f"\nLệnh trên trả về mã lỗi {r.returncode}, dừng lại.")
            return 1
    target = ROOT / "docs" / "demo_output.md"
    target.write_text("\n".join(log), encoding="utf-8")
    print(f"\nĐủ {len(COMMANDS)} lệnh chạy không lỗi. Đã lưu {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
