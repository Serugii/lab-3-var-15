"""Постановка задачі Коші та готові приклади (варіант 15, тест стійкості)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np

from .expression import parse_expression
from .solvers import RK4Solver, RightHandSide, Solution, Solver


@dataclass
class CauchyProblem:
    """y' = f(x, y), y(x0) = y0 на відрізку [x0, x_end].

    ``exact`` (необов'язково) — точний розв'язок y(x) для оцінки похибки.
    """

    f: RightHandSide
    x0: float
    y0: float
    x_end: float
    exact: Callable[[float], float] | None = None
    f_text: str = ""
    exact_text: str = ""
    title: str = ""

    def __post_init__(self) -> None:
        for name in ("x0", "y0", "x_end"):
            if not math.isfinite(getattr(self, name)):
                raise ValueError(f"{name} має бути скінченним числом")
        if not self.x_end > self.x0:
            raise ValueError("Потрібно x_end > x0")

    # --- Context патерну Strategy: задача не знає, яким методом її розв'язують
    def solve(self, solver: Solver, n: int, trace: bool = False) -> Solution:
        return solver.solve(self.f, self.x0, self.y0, self.x_end, n, trace=trace)

    def exact_values(self, xs) -> np.ndarray | None:
        if self.exact is None:
            return None
        return np.array([self.exact(float(x)) for x in xs])

    def errors(self, solution: Solution) -> np.ndarray | None:
        """|y(x_i) − y_i| у вузлах сітки (None, якщо точного розв'язку немає)."""
        ex = self.exact_values(solution.x)
        return None if ex is None else np.abs(ex - solution.y)

    def reference_values(self, xs, n_ref: int = 2000) -> tuple[np.ndarray, str]:
        """Еталон для графіка: точний розв'язок або (за його відсутності) РК4 на дрібній сітці."""
        ex = self.exact_values(xs)
        if ex is not None:
            return ex, "Точний розв'язок"
        ref = self.solve(RK4Solver(), n_ref)
        return np.interp(xs, ref.x, ref.y), f"Еталон (РК4, n={n_ref})"

    @classmethod
    def from_strings(
        cls,
        f_text: str,
        x0: float,
        y0: float,
        x_end: float,
        exact_text: str = "",
        title: str = "",
    ) -> "CauchyProblem":
        f = parse_expression(f_text, ("x", "y"))
        exact = parse_expression(exact_text, ("x",)) if exact_text.strip() else None
        return cls(f, float(x0), float(y0), float(x_end), exact, f_text.strip(),
                   exact_text.strip(), title)


def variant15() -> CauchyProblem:
    """Варіант 15: y' = x·e^(−y), y(0)=0, [0; 2], y = ln(1 + x²/2)."""
    return CauchyProblem.from_strings(
        "x*exp(-y)", 0, 0, 2, "log(1 + x**2/2)", "Варіант 15: y' = x·e^(−y)"
    )


def stability_problem() -> CauchyProblem:
    """Тест стійкості: y' = −20y, y(0)=1, [0; 1]; точний розв'язок e^(−20x)."""
    return CauchyProblem.from_strings(
        "-20*y", 0, 1, 1, "exp(-20*x)", "Тест стійкості: y' = −20y"
    )


PRESETS: dict[str, Callable[[], CauchyProblem]] = {
    "Варіант 15": variant15,
    "y' = −20y": stability_problem,
}
