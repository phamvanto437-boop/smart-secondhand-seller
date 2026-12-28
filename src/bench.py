"""Đo và so sánh hiệu năng các cặp thuật toán (Ch.9, mục 8.7).

Dữ liệu sinh ngẫu nhiên với hạt giống cố định, nằm trong thư mục tạm nên không đụng tới kho thật.
Mỗi phép tìm lấy trung bình trên 100 từ (hoặc mã) chọn ngẫu nhiên, và đếm cả số bước.
"""

from __future__ import annotations

import os
import platform
import random
import sqlite3
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

from . import db, indexer, planner, search, storage
from .config import ROOT, Paths
from .fmt import decimal, money
from .normalize import FOLD_MARK, index_terms, lower_nfc
from .sorting import Steps, bubble_sort, merge_sort

DEFAULT_SIZES = [1000, 10000, 100000]
DEFAULT_OUTPUT = ROOT / "docs" / "benchmark.md"
QUICK_OUTPUT = ROOT / "docs" / "benchmark_quick.md"   # đo nhanh ghi riêng, để không đè lên bản đầy đủ
SEED = 2026
SAMPLES = 100
BUBBLE_LIMIT = 10000   # nổi bọt ở 100.000 phần tử lâu gấp khoảng 100 lần nên không đo


@dataclass
class Pair:
    """Kết quả đo một cặp: cách đối chứng và cách dùng trong project."""

    task: str
    size: int
    slow_name: str
    fast_name: str
    slow_ms: float | None
    fast_ms: float
    slow_steps: float | None
    fast_steps: float
    same: bool | None       # hai cách có ra cùng kết quả không; None khi không so được
    note: str = ""


@dataclass
class BenchReport:
    """Toàn bộ số đo của một lần chạy."""

    machine: dict[str, str]
    started_at: str
    pairs: list[Pair] = field(default_factory=list)
    index: list[dict] = field(default_factory=list)      # thời gian lập chỉ mục và tìm trọn vẹn
    hashing: list[dict] = field(default_factory=list)    # số lần dò của hai hàm băm
    seconds: float = 0.0


# ---------- sinh dữ liệu ----------

def make_items(count: int, words: list[str]) -> list[tuple]:
    """Sinh `count` món ngẫu nhiên, cùng hạt giống thì luôn ra cùng dữ liệu. [Ch.9 · O(N)]"""
    rng = random.Random(SEED + count)
    prefixes = ["DT", "NT", "QA", "GD", "SA", "KH"]
    letters = "abcdefghijklmnopqrstuvwxyz"
    numbers = [0] * 6
    rows = []
    for i in range(1, count + 1):
        cat = rng.randrange(6)
        numbers[cat] += 1
        model = "".join(rng.choice(letters) for _ in range(3)) + str(rng.randrange(10, 100))
        name = f"{rng.choice(words)} {model}"
        desc = " ".join(rng.choice(words) for _ in range(rng.randrange(0, 4)))
        price = rng.randrange(2, 2000) * 10
        rows.append((i, f"{prefixes[cat]}{numbers[cat]:04d}", name, desc, cat + 1,
                     rng.randrange(1, 5), price * 2, rng.randrange(0, 8), price))
    return rows


def fill_store(paths: Paths, count: int) -> sqlite3.Connection:
    """Tạo kho tạm có `count` món. [Ch.15 · O(N log N)]"""
    conn = db.connect(paths)
    words = [r["term"] for r in db.load_aliases(conn)]
    rows = make_items(count, words)
    with db.transaction(conn):
        conn.executemany("INSERT INTO items VALUES (?,?,?,?,?,?,?,?,1,'2026-12-28')", [r[:8] for r in rows])
        conn.executemany("INSERT INTO listings VALUES (?,1,?,?,?,'2027-01-04','sinh ngẫu nhiên')",
                         [(r[0], r[8], r[8], max(10, r[8] * 6 // 10)) for r in rows])
    return conn


# ---------- công cụ đo ----------

def average(func: Callable, inputs: list) -> tuple[float, list]:
    """Chạy func với từng đầu vào, trả về (mili giây trung bình, các kết quả). [Ch.9 · O(số lần đo)]"""
    results = []
    started = time.perf_counter()
    for value in inputs:
        results.append(func(value))
    return (time.perf_counter() - started) * 1000 / len(inputs), results


def mean(values: list[float]) -> float:
    """Trung bình cộng. [Ch.9 · O(n)]"""
    return sum(values) / len(values)


def scan_items(conn: sqlite3.Connection, word: str) -> tuple[list[int], int]:
    """Tìm món bằng cách đọc tên và mô tả của mọi món, để đối chứng với tệp đảo ngược. [Ch.9 · O(N)]"""
    found, steps = [], 0
    for name, desc in conn.execute("SELECT name, description FROM items ORDER BY id"):
        text = lower_nfc(f"{name}\n{desc}")
        if word in text and word in index_terms(text):
            found.append(steps)
        steps += 1
    return found, steps


# ---------- từng cặp thuật toán ----------

def bench_size(paths: Paths, count: int, report: BenchReport, progress: Callable[[str], None]) -> None:
    """Đo bốn cặp đầu ở một cỡ dữ liệu. [Ch.9 · O(100 × N + k²)]"""
    progress(f"{money(count)} món: sinh dữ liệu và lập chỉ mục")
    conn = fill_store(paths, count)
    try:
        meta = indexer.build_index(conn, paths)
        rng = random.Random(SEED)
        with search.IndexFiles(paths) as files:
            words: list[str] = []
            while len(words) < SAMPLES:
                term = search.read_vocab(files.vocab, rng.randrange(files.terms)).term.decode("utf-8")
                if not term.startswith(FOLD_MARK):
                    words.append(term)
            codes = [storage.read_card(files.items, rng.randrange(count)).code for _ in range(SAMPLES)]

            progress(f"{money(count)} món: tìm từ trong {money(files.terms)} từ vựng")
            slow, a = average(lambda w: search.linear_search(files.vocab, files.terms, w), words)
            fast, b = average(lambda w: search.binary_search(files.vocab, files.terms, w), words)
            report.pairs.append(Pair(
                "Tìm một từ trong từ vựng", count, "Tuần tự", "Nhị phân", slow, fast,
                mean([s for _, s in a]), mean([s for _, s in b]), [x for x, _ in a] == [x for x, _ in b],
                f"{money(files.terms)} từ, nhị phân tốn nhiều nhất {max(s for _, s in b)} bước"))

            progress(f"{money(count)} món: tra mã nhãn")
            slow, a = average(lambda c: storage.scan_code(files.items, count, c), codes)
            fast, b = average(lambda c: storage.lookup_code(files.code_hash, files.slots, c), codes)
            report.pairs.append(Pair(
                "Tra mã nhãn", count, "Quét items.dat", "Tệp băm", slow, fast,
                mean([s for _, s in a]), mean([s for _, s in b]), [x for x, _ in a] == [x for x, _ in b]))

            progress(f"{money(count)} món: tìm món theo từ khóa")
            slow, a = average(lambda w: scan_items(conn, w), words)
            fast, b = average(lambda w: _by_index(files, w), words)
            report.pairs.append(Pair(
                "Tìm món theo từ khóa", count, "Quét mọi món", "Tệp đảo ngược", slow, fast,
                mean([s for _, s in a]), mean([s for _, s in b]), [x for x, _ in a] == [x for x, _ in b],
                "số bước của tệp đảo ngược = bước tìm nhị phân + số món chứa từ"))

        progress(f"{money(count)} món: tìm trọn vẹn như lệnh find")
        find_ms, found = average(lambda w: search.search(conn, paths, w), words)
        report.index.append({"items": count, "terms": meta["terms"], "build_ms": meta["build_ms"],
                             "find_ms": find_ms, "find_max_ms": max(r.millis for r in found),
                             "bytes": sum(meta["sizes"].values())})
        report.hashing.append({"items": count, **_probe_counts(count)})
    finally:
        conn.close()
    _bench_sorting(count, report, progress)


def _by_index(files: search.IndexFiles, word: str) -> tuple[list[int], int]:
    """Tìm món bằng tệp đảo ngược: tìm nhị phân rồi đọc một khối. [Ch.14 · O(log V + df)]"""
    entry, steps = search.binary_search(files.vocab, files.terms, word)
    found = [k for k, _ in search.read_postings(files.postings, entry)] if entry else []
    return found, steps + len(found)


def _probe_counts(count: int) -> dict:
    """Số lần dò trung bình của FNV-1a và hàm nhân 31 trên cùng bộ mã. [Ch.14 · O(N)]"""
    prefixes = ["DT", "NT", "QA", "GD", "SA", "KH"]
    codes = [f"{prefixes[i % 6]}{i // 6 + 1:04d}" for i in range(count)]
    m = storage.slot_count(count)
    out = {}
    for label, func in (("fnv1a", storage.fnv1a), ("times31", storage.times31)):
        used = bytearray(m)
        total = 0
        for code in codes:
            slot = func(code.encode("ascii")) % m
            total += 1
            while used[slot]:
                slot = (slot + 1) % m
                total += 1
            used[slot] = 1
        out[label] = total / count
    return out


def _bench_sorting(count: int, report: BenchReport, progress: Callable[[str], None]) -> None:
    """So sánh nổi bọt với trộn trên cùng một danh sách kết quả tìm. [Ch.9 · O(k²)]"""
    progress(f"{money(count)} phần tử: sắp xếp")
    rng = random.Random(SEED)
    hits = [(-round(rng.random() * 3, 3), rng.randrange(1, 2000) * 10, i) for i in range(count)]
    steps = Steps()
    started = time.perf_counter()
    merged = merge_sort(hits, steps=steps)
    fast = (time.perf_counter() - started) * 1000
    slow = slow_steps = same = None
    note = "nổi bọt không đo ở cỡ này vì sẽ lâu gấp khoảng 100 lần"
    if count <= BUBBLE_LIMIT:
        bubble_steps = Steps()
        started = time.perf_counter()
        bubbled = bubble_sort(hits, steps=bubble_steps)
        slow, slow_steps = (time.perf_counter() - started) * 1000, bubble_steps.count
        same, note = bubbled == merged, ""
    report.pairs.append(Pair("Sắp xếp kết quả", count, "Nổi bọt", "Trộn", slow, fast,
                             slow_steps, steps.count, same, note))


def _bench_planner(report: BenchReport, progress: Callable[[str], None]) -> None:
    """So sánh vét cạn với tham lam ở 10, 15 và 20 món. [Ch.9 · O(2^n)]"""
    rng = random.Random(SEED)
    minutes = [45, 60, 20, 30, 15, 30]
    for n in (10, 15, 20):
        progress(f"Kế hoạch với {n} món")
        jobs = [planner.Job(f"M{i:04d}", "", rng.randrange(5, 1000) * 10, rng.choice(minutes)) for i in range(n)]
        limit = sum(j.minutes for j in jobs) // 2
        slow, (best,) = average(lambda x: planner.exhaustive(*x), [(jobs, limit)])
        fast, fair = average(lambda x: planner.greedy(*x), [(jobs, limit)] * SAMPLES)
        got = fair[0].money / best.money * 100
        report.pairs.append(Pair(
            "Chọn món để bán", n, "Vét cạn có cắt nhánh", "Tham lam", slow, fast, best.steps, fair[0].steps,
            None, f"tham lam đạt {decimal(got, 1, 1)}% phương án tốt nhất; cây đầy đủ có "
                  f"{money(planner.full_tree(n))} trạng thái"))


# ---------- cấu hình máy ----------

def machine_info() -> dict[str, str]:
    """Cấu hình máy đang đo, để ghi vào docs/benchmark.md (AC4). [Phụ trợ · O(1)]"""
    return {"Hệ điều hành": platform.platform(), "Bộ xử lý": _cpu_name(),
            "Số luồng": str(os.cpu_count() or "không rõ"), "Bộ nhớ": _memory(),
            "Python": platform.python_version(), "SQLite": sqlite3.sqlite_version}


def _cpu_name() -> str:
    """Tên bộ xử lý, đọc từ registry trên Windows hoặc /proc trên Linux. [Phụ trợ · O(1)]"""
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine() or "không rõ"


def _memory() -> str:
    """Dung lượng RAM. [Phụ trợ · O(1)]"""
    try:
        if sys.platform == "win32":
            import ctypes

            class Status(ctypes.Structure):
                """Cấu trúc MEMORYSTATUSEX của Windows."""

                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                    (name, ctypes.c_ulonglong) for name in
                    ("total", "avail", "page", "page_avail", "virtual", "virtual_avail", "extended")]

            status = Status(length=ctypes.sizeof(Status))
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return "không rõ"
            total = status.total
        else:
            total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        return f"{decimal(total / 2**30, 1, 1)} GB"
    except (AttributeError, OSError, ValueError):
        return "không rõ"


# ---------- chạy và ghi kết quả ----------

def run(sizes: list[int] | None = None, progress: Callable[[str], None] = lambda text: None) -> BenchReport:
    """Chạy toàn bộ phép đo trong thư mục tạm. [Ch.9 · O(100 × N + k²)]"""
    started = time.perf_counter()
    report = BenchReport(machine_info(), datetime.now().strftime("%Y-%m-%d %H:%M"))
    for count in sizes or DEFAULT_SIZES:
        with tempfile.TemporaryDirectory(prefix="thanhly_", ignore_cleanup_errors=True) as folder:
            data = Path(folder)
            bench_size(Paths(data, data / "config.json", ROOT / "data" / "seed"), count, report, progress)
    _bench_planner(report, progress)
    order = {task: i for i, task in enumerate(dict.fromkeys(p.task for p in report.pairs))}
    report.pairs = merge_sort(report.pairs, key=lambda p: (order[p.task], p.size))
    report.seconds = time.perf_counter() - started
    return report


def format_ms(value: float | None) -> str:
    """Viết thời gian với số chữ số vừa đủ. [Phụ trợ · O(1)]"""
    if value is None:
        return "không đo"
    digits = 4 if value < 0.1 else 3 if value < 1 else 2 if value < 10 else 1
    return money(value) if value >= 1000 else decimal(value, digits, digits)


def format_steps(value: float | None) -> str:
    """Viết số bước, giữ một số lẻ khi nhỏ. [Phụ trợ · O(1)]"""
    if value is None:
        return "không đo"
    return decimal(value, 1, 1) if value < 100 and value != int(value) else money(value)


def to_markdown(report: BenchReport) -> str:
    """Viết báo cáo dạng Markdown. [Phụ trợ · O(số dòng)]"""
    lines = ["# Kết quả đo hiệu năng", "",
             f"Đo lúc {report.started_at}, tổng cộng {decimal(report.seconds, 0, 1)} giây. "
             f"Dữ liệu sinh ngẫu nhiên, hạt giống {SEED}; mỗi phép tìm lấy trung bình trên {SAMPLES} "
             "từ hoặc mã chọn ngẫu nhiên.", "", "## Cấu hình máy", "", "| Mục | Giá trị |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in report.machine.items()]
    for task in dict.fromkeys(p.task for p in report.pairs):
        group = [p for p in report.pairs if p.task == task]
        a, b = group[0].slow_name, group[0].fast_name
        lines += ["", f"## {task}: {a.lower()} và {b.lower()}", "",
                  f"| Cỡ dữ liệu | {a} (ms) | {b} (ms) | Nhanh hơn | {a} (bước) | {b} (bước) | Cùng kết quả |",
                  "| ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
        for p in group:
            ratio = f"{format_steps(p.slow_ms / p.fast_ms)} lần" if p.slow_ms is not None and p.fast_ms else "không đo"
            same = {True: "Có", False: "KHÔNG", None: "không so" if p.slow_ms is not None else "không đo"}[p.same]
            lines.append(f"| {money(p.size)} | {format_ms(p.slow_ms)} | {format_ms(p.fast_ms)} | {ratio} | "
                         f"{format_steps(p.slow_steps)} | {format_steps(p.fast_steps)} | {same} |")
        if len({p.note for p in group}) == 1:   # cùng một ghi chú cho mọi cỡ thì chỉ viết một lần
            notes = [f"Ghi chú: {group[0].note}."] if group[0].note else []
        else:
            notes = [f"- {money(p.size)}: {p.note}." for p in group if p.note]
        lines += ([""] + notes) if notes else []
    lines += ["", "## Lập chỉ mục và tìm trọn vẹn", "",
              "Mức cần đạt theo đặc tả, với 10.000 món: tìm dưới 100 ms, lập lại chỉ mục dưới 5 giây.", "",
              "| Số món | Số từ vựng | Lập chỉ mục (ms) | Tìm trung bình (ms) | Tìm lâu nhất (ms) | Dung lượng (KB) |",
              "| ---: | ---: | ---: | ---: | ---: | ---: |"]
    lines += [f"| {money(r['items'])} | {money(r['terms'])} | {format_ms(r['build_ms'])} | {format_ms(r['find_ms'])} "
              f"| {format_ms(r['find_max_ms'])} | {money(r['bytes'] / 1024)} |" for r in report.index]
    lines += ["", "## Hàm băm: số lần dò trung bình", "", "| Số mã | FNV-1a | Nhân 31 |", "| ---: | ---: | ---: |"]
    lines += [f"| {money(r['items'])} | {decimal(r['fnv1a'], 1, 1)} | {decimal(r['times31'], 1, 1)} |"
              for r in report.hashing]
    return "\n".join(lines) + "\n"


def draw_chart(report: BenchReport, target: Path) -> str:
    """Vẽ biểu đồ so sánh bằng matplotlib nếu máy có cài. [Phụ trợ · O(số cặp)]"""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return "Chưa vẽ biểu đồ vì chưa cài matplotlib. Cài bằng: python -m pip install matplotlib"
    tasks = [t for t in dict.fromkeys(p.task for p in report.pairs)]
    fig, axes = plt.subplots(1, len(tasks), figsize=(4 * len(tasks), 3.8), constrained_layout=True)
    for ax, task in zip(axes, tasks, strict=True):
        group = [p for p in report.pairs if p.task == task]
        slow = [p for p in group if p.slow_ms is not None]
        ax.plot([p.size for p in slow], [p.slow_ms for p in slow], "o-", color="#E0701F", lw=2, label=group[0].slow_name)
        ax.plot([p.size for p in group], [p.fast_ms for p in group], "o-", color="#1B64BE", lw=2, label=group[0].fast_name)
        ax.set(yscale="log", title=task, xlabel="Số món", ylabel="mili giây")
        if group[0].size >= 1000:
            ax.set_xscale("log")
        ax.grid(alpha=0.25)
        ax.legend(frameon=False)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, dpi=140)
    plt.close(fig)
    return f"Đã vẽ {target}"
