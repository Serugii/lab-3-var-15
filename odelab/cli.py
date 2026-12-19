"""Консольне введення задачі та експорт у CSV.

Приклади:
    python -m odelab.cli                                  # варіант 15, n=10, усі методи
    python -m odelab.cli --f "x*exp(-y)" --x0 0 --y0 0 --xend 2 --n 20 --method rk4 --csv out.csv
    python -m odelab.cli --interactive                    # введення з запитами
"""
from __future__ import annotations

import argparse
from typing import Callable, Sequence

from .expression import ExpressionError
from .io_utils import export_csv
from .problem import CauchyProblem
from .solvers import available_solvers, get_solver

DEFAULT_F = "x*exp(-y)"
DEFAULT_EXACT = "log(1 + x**2/2)"


def add_problem_args(parser: argparse.ArgumentParser) -> None:
    g = parser.add_argument_group("Задача Коші")
    g.add_argument("--f", default=DEFAULT_F, help="права частина f(x, y), за замовч. x*exp(-y)")
    g.add_argument("--x0", type=float, default=0.0, help="початкове x0")
    g.add_argument("--y0", type=float, default=0.0, help="початкове y(x0)")
    g.add_argument("--xend", type=float, default=2.0, help="кінець інтервалу")
    g.add_argument("--exact", default=None,
                   help="точний розв'язок y(x) (необов'язково); для варіанта 15 підставляється автоматично")


def problem_from_args(args: argparse.Namespace) -> CauchyProblem:
    exact = args.exact
    if exact is None:
        # точний розв'язок варіанта 15 підставляємо лише для його ж рівняння
        exact = DEFAULT_EXACT if (args.f.strip() == DEFAULT_F and args.x0 == 0 and args.y0 == 0) else ""
    return CauchyProblem.from_strings(args.f, args.x0, args.y0, args.xend, exact)


def build_parser() -> argparse.ArgumentParser:
    keys = [s.key for s in available_solvers()]
    p = argparse.ArgumentParser(description="Розв'язання задачі Коші: Ейлер, Хойн, РК4")
    add_problem_args(p)
    p.add_argument("--n", type=int, default=10, help="кількість кроків")
    p.add_argument("--method", default="all", choices=keys + ["all"], help="метод або all")
    p.add_argument("--csv", default=None, help="шлях для експорту CSV")
    p.add_argument("--delimiter", default=",", help="роздільник CSV (для українського Excel зручно ';')")
    p.add_argument("--interactive", action="store_true", help="ввести параметри з клавіатури")
    return p


def _ask(prompt: str, default: str, input_fn: Callable[[str], str]) -> str:
    answer = input_fn(f"{prompt} [{default}]: ").strip()
    return answer or default


def interactive_fill(args: argparse.Namespace, input_fn: Callable[[str], str] = input) -> argparse.Namespace:
    """Запитує параметри в користувача; Enter залишає значення за замовчуванням."""
    args.f = _ask("f(x, y)", args.f, input_fn)
    args.x0 = float(_ask("x0", str(args.x0), input_fn))
    args.y0 = float(_ask("y(x0)", str(args.y0), input_fn))
    args.xend = float(_ask("Кінець інтервалу", str(args.xend), input_fn))
    args.n = int(_ask("Кількість кроків n", str(args.n), input_fn))
    args.method = _ask("Метод (euler/heun/rk4/all)", args.method, input_fn)
    csv_path = _ask("Файл CSV (порожньо — не зберігати)", args.csv or "-", input_fn)
    args.csv = None if csv_path == "-" else csv_path
    return args


def main(argv: Sequence[str] | None = None, input_fn: Callable[[str], str] = input) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.interactive:
            args = interactive_fill(args, input_fn)
        problem = problem_from_args(args)
        solvers = available_solvers() if args.method == "all" else [get_solver(args.method)]
        solutions = [problem.solve(s, args.n) for s in solvers]
    except (ExpressionError, ValueError, KeyError) as exc:
        print(f"Помилка: {exc}")
        return 2

    print(f"y' = {problem.f_text},  y({problem.x0:g}) = {problem.y0:g},  "
          f"x ∈ [{problem.x0:g}; {problem.x_end:g}],  n = {args.n},  h = {solutions[0].h:g}")
    for s in solutions:
        err = problem.errors(s)
        tail = f"  max|похибка| = {err.max():.3e}, у кінці = {err[-1]:.3e}" if err is not None else ""
        print(f"  {s.method_name:<6} y(x_end) = {s.y[-1]:.10g}{tail}")
    if args.csv:
        path = export_csv(args.csv, problem, solutions, delimiter=args.delimiter)
        print(f"CSV збережено: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
