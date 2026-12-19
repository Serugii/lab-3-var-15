"""Тест стійкості: y' = −20y, y(0) = 1 на [0; 1] методом Ейлера для n = 5, 10, 20.

Запуск: python scripts/stability_test.py [--ns 5 10 20] [--outdir output]
Створює output/stability.png і друкує значення та множник підсилення 1 + λh.
"""
import _bootstrap  # noqa: F401

import argparse
from pathlib import Path

from odelab.analysis import euler_amplification
from matplotlib.figure import Figure

from odelab.plotting import plot_stability
from odelab.problem import stability_problem
from odelab.solvers import EulerSolver

LAMBDA = -20.0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ns", type=int, nargs="+", default=[5, 10, 20])
    parser.add_argument("--outdir", default="output")
    args = parser.parse_args()

    problem = stability_problem()
    solutions = [problem.solve(EulerSolver(), n) for n in args.ns]

    for s in solutions:
        q = euler_amplification(LAMBDA, s.h)
        verdict = ("розв'язок зростає за модулем (нестійко)" if abs(q) > 1 else
                   "межа стійкості: коливання без загасання" if abs(q) == 1 else
                   "стійко: розв'язок загасає")
        print(f"n = {s.n:>3}, h = {s.h:<6g} 1+λh = {q:g}  → {verdict}")
        print("   y_i =", ", ".join(f"{v:.4g}" for v in s.y))

    # Ліва панель — усі n (видно «вибух»); права — лише ті n, де |1+λh| ≤ 1,
    # з власним автомасштабом, щоб було видно коливання та загасання.
    bounded = [s for s in solutions if abs(euler_amplification(LAMBDA, s.h)) <= 1]
    two_panels = 0 < len(bounded) < len(solutions)
    fig = Figure(figsize=(15 if two_panels else 9, 5.8), dpi=110, layout="constrained")
    axes = fig.subplots(1, 2 if two_panels else 1, squeeze=False)[0]
    plot_stability(axes[0], problem, solutions, LAMBDA)
    if two_panels:
        plot_stability(axes[1], problem, bounded, LAMBDA)
        axes[1].set_title("Збільшено: лише n, для яких |1 + λh| ≤ 1")
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    fig.savefig(outdir / "stability.png")
    print(f"Збережено: {outdir / 'stability.png'}")


if __name__ == "__main__":
    main()
