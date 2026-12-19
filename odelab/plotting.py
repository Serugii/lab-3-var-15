"""Побудова графіків розв'язків, похибок і тесту стійкості.

Функції приймають готові ``Axes`` і не використовують pyplot, тому працюють
однаково в скриптах, тестах та CI без дисплея.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from .autoscale import compute_limits
from .problem import CauchyProblem
from .solvers import Solution

# колір, маркер, стиль лінії
_STYLES = {
    "euler": ("#d62728", "o", "--"),
    "heun": ("#2ca02c", "s", "-."),
    "rk4": ("#1f77b4", "^", "-"),
}
_FALLBACK_COLORS = ["#9467bd", "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"]
EXACT_COLOR = "black"


def style_for(key: str) -> tuple[str, str, str]:
    """Стиль методу; для нових (доданих користувачем) методів — детермінований запасний."""
    if key in _STYLES:
        return _STYLES[key]
    color = _FALLBACK_COLORS[sum(map(ord, key)) % len(_FALLBACK_COLORS)]
    return color, "D", ":"


def fine_grid(problem: CauchyProblem, points: int = 400) -> np.ndarray:
    return np.linspace(problem.x0, problem.x_end, points)


def plot_solutions(ax: Axes, problem: CauchyProblem, n: int, solutions: Sequence[Solution]) -> None:
    """Точний розв'язок і чисельні розв'язки на одних осях (з автомасштабом)."""
    xf = fine_grid(problem)
    yf, ref_label = problem.reference_values(xf)
    ax.plot(xf, yf, color=EXACT_COLOR, lw=2.2, label=ref_label, zorder=2)
    for s in solutions:
        color, marker, ls = style_for(s.method_key)
        ax.plot(s.x, s.y, color=color, marker=marker, ls=ls, ms=5, lw=1.4,
                label=s.method_name, zorder=3)
    ax.set_xlim(*compute_limits([xf] + [s.x for s in solutions], margin=0.03))
    ax.set_ylim(*compute_limits([yf] + [s.y for s in solutions]))
    ax.set_title(f"{problem.title or 'Розв’язки'}\nn = {n}, h = {(problem.x_end - problem.x0) / n:g}")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.grid(alpha=0.3)
    ax.legend(loc="best")


def plot_errors(
    ax: Axes,
    problem: CauchyProblem,
    n: int,
    solutions: Sequence[Solution],
    log: bool = True,
) -> None:
    """Графіки |y(x_i) − y_i|; за замовчуванням логарифмічна шкала по y."""
    arrays = []
    for s in solutions:
        err = problem.errors(s)
        if err is None:
            raise ValueError("Для графіка похибок потрібен точний розв'язок")
        color, marker, ls = style_for(s.method_key)
        shown = np.where(err > 0, err, np.nan) if log else err
        ax.plot(s.x, shown, color=color, marker=marker, ls=ls, ms=5, lw=1.4, label=s.method_name)
        arrays.append(shown)
    if log:
        ax.set_yscale("log")
    ax.set_ylim(*compute_limits(arrays, log=log))
    ax.set_xlim(*compute_limits([s.x for s in solutions], margin=0.03))
    ax.set_title(f"Похибка |y(xᵢ) − yᵢ|, n = {n}")
    ax.set_xlabel("x")
    ax.set_ylabel("|y(xᵢ) − yᵢ|" + (" (лог. шкала)" if log else ""))
    ax.grid(alpha=0.3, which="major")
    ax.grid(alpha=0.12, which="minor")
    ax.legend(loc="best")


def plot_stability(ax: Axes, problem: CauchyProblem, solutions: Sequence[Solution], lam: float) -> None:
    """Метод Ейлера для y' = λy при різних n; підписи містять множник підсилення 1+λh."""
    xf = fine_grid(problem)
    yf = problem.exact_values(xf)
    ax.plot(xf, yf, color=EXACT_COLOR, lw=2.2, label="Точний: e^(−20x)", zorder=2)
    by_n = {5: "#d62728", 10: "#ff7f0e", 20: "#1f77b4"}   # колір прив'язано до n
    extra = ["#2ca02c", "#9467bd", "#8c564b", "#e377c2"]
    for s in solutions:
        q = 1.0 + lam * s.h
        color = by_n.get(s.n, extra[s.n % len(extra)])
        ax.plot(s.x, s.y, marker="o", ls="-", ms=5, lw=1.4, color=color,
                label=f"Ейлер, n = {s.n} (h = {s.h:g}, 1+λh = {q:g})", zorder=3)
    ax.axhline(0, color="gray", lw=0.8)
    ax.set_xlim(*compute_limits([xf] + [s.x for s in solutions], margin=0.03))
    ax.set_ylim(*compute_limits([yf] + [s.y for s in solutions]))
    ax.set_title("Стійкість методу Ейлера: y' = −20y, y(0) = 1")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=8)


def new_figure(width: float = 8.0, height: float = 5.0) -> tuple[Figure, Axes]:
    fig = Figure(figsize=(width, height), dpi=110, layout="constrained")
    return fig, fig.add_subplot(111)
