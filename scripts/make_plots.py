"""Будує 6 графіків: 3 розв'язки (n = 5, 10, 20) і 3 графіки похибки |y(xi) − yi|.

Результат: output/solutions_n5.png ... errors_n20.png та зведений output/overview.png.
Запуск: python scripts/make_plots.py [--outdir output] [--error-scale log|linear]
"""
import _bootstrap  # noqa: F401  (додає корінь проєкту до sys.path)

import argparse
from pathlib import Path

from matplotlib.figure import Figure

from odelab.cli import add_problem_args, problem_from_args
from odelab.plotting import new_figure, plot_errors, plot_solutions
from odelab.solvers import available_solvers


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    add_problem_args(parser)
    parser.add_argument("--ns", type=int, nargs="+", default=[5, 10, 20])
    parser.add_argument("--outdir", default="output")
    parser.add_argument("--error-scale", choices=["log", "linear"], default="log")
    args = parser.parse_args()

    problem = problem_from_args(args)
    if problem.exact is None:
        raise SystemExit("Для графіків похибки потрібен точний розв'язок (--exact)")
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    solvers = available_solvers()
    log = args.error_scale == "log"

    overview = Figure(figsize=(6.2 * len(args.ns), 9.5), dpi=100, layout="constrained")
    axes = overview.subplots(2, len(args.ns), squeeze=False)

    for col, n in enumerate(args.ns):
        solutions = [problem.solve(s, n) for s in solvers]

        fig, ax = new_figure()
        plot_solutions(ax, problem, n, solutions)
        fig.savefig(outdir / f"solutions_n{n}.png")

        fig, ax = new_figure()
        plot_errors(ax, problem, n, solutions, log=log)
        fig.savefig(outdir / f"errors_n{n}.png")

        plot_solutions(axes[0][col], problem, n, solutions)
        plot_errors(axes[1][col], problem, n, solutions, log=log)

    overview.savefig(outdir / "overview.png")
    print(f"Збережено {2 * len(args.ns)} графіків + overview.png у {outdir.resolve()}")


if __name__ == "__main__":
    main()
