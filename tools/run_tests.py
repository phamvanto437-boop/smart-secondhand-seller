"""Chạy toàn bộ kiểm thử và lưu kết quả vào docs/test_results.md (AC3)."""

from __future__ import annotations

import platform
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    """Chạy pytest, tách kết quả của TC1 đến TC13 thành bảng. [Phụ trợ · O(số ca kiểm thử)]"""
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-v", "-p", "no:cacheprovider", "tests"],
                       cwd=ROOT, capture_output=True)
    out = (r.stdout + r.stderr).decode("utf-8", "replace").replace("\r\n", "\n")
    print(out)
    cases: dict[int, list[bool]] = {}
    for number, state in re.findall(r"::test_tc(\d\d)\S*.*? (PASSED|FAILED|ERROR)", out):
        cases.setdefault(int(number), []).append(state == "PASSED")
    if not cases:
        print("Chưa chạy được pytest. Cài bằng: python -m pip install pytest")
        return 1
    summary = out.strip().splitlines()[-1].strip("= ")
    lines = ["# Kết quả kiểm thử", "",
             f"Chạy lúc {datetime.now():%Y-%m-%d %H:%M} trên {platform.platform()}, Python {platform.python_version()}.",
             "", f"Tổng kết của pytest: {summary}.", "", "| Mã | Số lần kiểm | Kết quả |", "| --- | ---: | --- |"]
    lines += [f"| TC{n} | {len(cases.get(n, []))} | {'Đạt' if cases.get(n) and all(cases[n]) else 'KHÔNG ĐẠT'} |"
              for n in range(1, 14)]
    lines += ["", "TC13 trong bộ kiểm thử chạy ở cỡ nhỏ cho nhanh. Số đo ở 1.000, 10.000 và 100.000 món nằm trong "
              "`docs/benchmark.md`.", "", "## Đầu ra đầy đủ", "", "```", out.strip().replace(str(ROOT), "."), "```", ""]
    target = ROOT / "docs" / "test_results.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nĐã lưu {target}")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
