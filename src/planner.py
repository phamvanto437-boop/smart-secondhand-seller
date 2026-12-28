"""Kế hoạch thanh lý trong thời gian có hạn: tham lam và vét cạn có cắt nhánh (Ch.20, Ch.9, mục 8.6).

Đây là bài toán cái túi 0/1, viết theo mô hình không gian trạng thái:
  trạng thái  đang xét món thứ i, số phút đã dùng, tổng tiền, các món đã chọn
  thao tác    chọn hoặc bỏ món thứ i
  đích        xét hết các món, không vượt T phút, tổng tiền lớn nhất
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple

from .sorting import Steps, merge_sort


class Job(NamedTuple):
    """Một món có thể đem bán: mã, tên, số tiền thu về, số phút phải bỏ ra."""

    code: str
    name: str
    money: int
    minutes: int


@dataclass
class Plan:
    """Phương án bán: các món được chọn và số bước đã tốn."""

    jobs: list[Job] = field(default_factory=list)
    money: int = 0
    minutes: int = 0
    steps: int = 0   # số lần so sánh (tham lam) hoặc số trạng thái đã xét (vét cạn)


def by_rate(jobs: list[Job], steps: Steps | None = None) -> list[Job]:
    """Sắp các món theo tiền trên mỗi phút, giảm dần. [Ch.8 · O(n log n)]"""
    return merge_sort(jobs, key=lambda j: (-j.money / j.minutes, j.minutes, j.code), steps=steps)


def greedy(jobs: list[Job], limit: int) -> Plan:
    """Tham lam: lấy lần lượt món nhiều tiền trên mỗi phút nhất mà còn vừa thời gian. [Ch.20 · O(n log n)]"""
    steps = Steps()
    plan = Plan()
    for job in by_rate(jobs, steps):
        steps.count += 1
        if plan.minutes + job.minutes <= limit:
            plan.jobs.append(job)
            plan.minutes += job.minutes
            plan.money += job.money
    plan.steps = steps.count
    return plan


def exhaustive(jobs: list[Job], limit: int) -> Plan:
    """Vét cạn có cắt nhánh, luôn ra phương án tốt nhất. [Ch.20 · O(2^n) khi xấu nhất]

    Bỏ nhánh khi vượt thời gian, hoặc khi lấy hết các món còn lại cũng không hơn phương án
    tốt nhất đang có. Xét món nhiều tiền trên mỗi phút trước để sớm có phương án tốt.
    """
    order = by_rate(jobs)
    rest = [0] * (len(order) + 1)              # rest[i]: tổng tiền của các món từ i trở đi
    for i in range(len(order) - 1, -1, -1):
        rest[i] = rest[i + 1] + order[i].money
    best = Plan()
    chosen: list[Job] = []

    def visit(i: int, minutes: int, money: int) -> None:
        """Xét một trạng thái rồi thử chọn và bỏ món thứ i. [Ch.20 · O(2^(n - i))]"""
        best.steps += 1
        if money > best.money:
            best.jobs, best.money, best.minutes = list(chosen), money, minutes
        if i == len(order) or money + rest[i] <= best.money:
            return
        job = order[i]
        if minutes + job.minutes <= limit:
            chosen.append(job)
            visit(i + 1, minutes + job.minutes, money + job.money)
            chosen.pop()
        visit(i + 1, minutes, money)

    visit(0, 0, 0)
    return best


def full_tree(n: int) -> int:
    """Số trạng thái của cây đầy đủ khi không cắt nhánh: 2^(n+1) - 1. [Ch.9 · O(1)]"""
    return 2 ** (n + 1) - 1
