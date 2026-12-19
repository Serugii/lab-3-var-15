"""Аналітичне тестування: таблиця похибок, порядок точності, стійкість."""
from __future__ import annotations

import statistics
import time
from dataclasses import dataclass
from typing import Sequence

import numpy as np

from .problem import CauchyProblem
from .solvers import Solver, available_solvers

DEFAULT_NS = (5, 10, 20)


@dataclass
class ErrorRow:
    method_key: str
    method_name: str
    n: int
    h: float
    max_error: float
    end_error: float
    time_us: float      # медіана часу одного розв'язання, мкс


@dataclass
class OrderRow:
    method_key: str
    method_name: str
    n_from: int
    n_to: int
    ratio_max: float    # e_max(h) / e_max(h/2)
    ratio_end: float    # e_end(h) / e_end(h/2)
    expected: float     # 2^p


def measure_time(problem: CauchyProblem, solver: Solver, n: int, repeats: int = 300) -> float:
    """Медіана часу (секунди) одного розв'язання; один прогрів не враховується."""
    problem.solve(solver, n)
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        problem.solve(solver, n)
        samples.append(time.perf_counter() - t0)
    return statistics.median(samples)


def compute_error_table(
    problem: CauchyProblem,
    ns: Sequence[int] = DEFAULT_NS,
    solvers: Sequence[Solver] | None = None,
    repeats: int = 300,
) -> list[ErrorRow]:
    if problem.exact is None:
        raise ValueError("Для таблиці похибок потрібен точний розв'язок")
    solvers = list(solvers) if solvers is not None else available_solvers()
    rows: list[ErrorRow] = []
    for solver in solvers:
        for n in ns:
            sol = problem.solve(solver, n)
            err = problem.errors(sol)
            rows.append(ErrorRow(
                solver.key, solver.name, n, sol.h,
                float(np.max(err)), float(err[-1]),
                measure_time(problem, solver, n, repeats) * 1e6,
            ))
    return rows


def compute_order_ratios(rows: Sequence[ErrorRow]) -> list[OrderRow]:
    """Відношення e(h)/e(h/2) для послідовних n у ``rows`` (кожне наступне n — удвічі більше)."""
    by_method: dict[str, list[ErrorRow]] = {}
    for r in rows:
        by_method.setdefault(r.method_key, []).append(r)
    solvers = {s.key: s for s in available_solvers()}
    result: list[OrderRow] = []
    for key, items in by_method.items():
        items = sorted(items, key=lambda r: r.n)
        for a, b in zip(items, items[1:]):
            if b.n != 2 * a.n:
                continue
            order = solvers[key].order if key in solvers else float("nan")
            result.append(OrderRow(
                key, a.method_name, a.n, b.n,
                a.max_error / b.max_error, a.end_error / b.end_error, 2.0 ** order,
            ))
    return result


def observed_order(problem: CauchyProblem, solver: Solver, n: int) -> float:
    """Експериментальний порядок p = log2(e(h)/e(h/2)) за максимальною похибкою."""
    e1 = float(np.max(problem.errors(problem.solve(solver, n))))
    e2 = float(np.max(problem.errors(problem.solve(solver, 2 * n))))
    return float(np.log2(e1 / e2))


def format_error_table(rows: Sequence[ErrorRow]) -> str:
    lines = [
        "| Метод | n | h | Макс. похибка | Похибка в кінці | Час, мкс |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r.method_name} | {r.n} | {r.h:.4g} | {r.max_error:.3e} | "
            f"{r.end_error:.3e} | {r.time_us:.1f} |"
        )
    return "\n".join(lines)


def format_order_table(rows: Sequence[OrderRow]) -> str:
    lines = [
        "| Метод | n | e_max(h)/e_max(h/2) | e_кін(h)/e_кін(h/2) | Теорія (2^p) |",
        "|---|---|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r.method_name} | {r.n_from}→{r.n_to} | {r.ratio_max:.2f} | "
            f"{r.ratio_end:.2f} | {r.expected:.0f} |"
        )
    return "\n".join(lines)


def euler_amplification(lam: float, h: float) -> float:
    """Множник підсилення методу Ейлера для y' = λy: y_{i+1} = (1 + λh)·y_i."""
    return 1.0 + lam * h
