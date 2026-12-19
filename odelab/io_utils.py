"""Експорт результатів у CSV."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Sequence

from .problem import CauchyProblem
from .solvers import Solution

HEADER_BASE = ["i", "x"]


def export_csv(
    path: str | Path,
    problem: CauchyProblem,
    solutions: Sequence[Solution],
    delimiter: str = ",",
) -> Path:
    """Записує таблицю: i, x, [y_exact], і для кожного методу y та |похибка|.

    Усі розв'язки мають бути на одній сітці (однакові n).
    """
    if not solutions:
        raise ValueError("Немає розв'язків для експорту")
    n = solutions[0].n
    if any(s.n != n for s in solutions):
        raise ValueError("Усі розв'язки мають мати однакову кількість кроків n")

    xs = solutions[0].x
    exact = problem.exact_values(xs)
    header = list(HEADER_BASE)
    if exact is not None:
        header.append("y_exact")
    for s in solutions:
        header.append(f"y_{s.method_key}")
        if exact is not None:
            header.append(f"abs_err_{s.method_key}")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, delimiter=delimiter, lineterminator="\n")
        writer.writerow(header)
        for i in range(n + 1):
            row: list[object] = [i, repr(float(xs[i]))]
            if exact is not None:
                row.append(repr(float(exact[i])))
            for s in solutions:
                row.append(repr(float(s.y[i])))
                if exact is not None:
                    row.append(repr(abs(float(exact[i]) - float(s.y[i]))))
            writer.writerow(row)
    return path
