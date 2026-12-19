"""Таблиця похибок/часу для n = 5, 10, 20 та відношення e(h)/e(h/2).

Запуск: python scripts/run_tables.py [--outdir output]
Створює output/error_table.csv, output/tables.md і друкує таблиці в консоль.
"""
import _bootstrap  # noqa: F401

import argparse
import csv
from pathlib import Path

from odelab.analysis import (compute_error_table, compute_order_ratios, format_error_table,
                             format_order_table)
from odelab.cli import add_problem_args, problem_from_args


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    add_problem_args(parser)
    parser.add_argument("--ns", type=int, nargs="+", default=[5, 10, 20])
    parser.add_argument("--repeats", type=int, default=300, help="кількість повторів для виміру часу")
    parser.add_argument("--outdir", default="output")
    args = parser.parse_args()

    problem = problem_from_args(args)
    rows = compute_error_table(problem, args.ns, repeats=args.repeats)
    orders = compute_order_ratios(rows)

    table = format_error_table(rows)
    order_table = format_order_table(orders)
    text = (f"## Похибки та час ({problem.f_text}, x ∈ [{problem.x0:g}; {problem.x_end:g}])\n\n{table}\n\n"
            f"## Порядок точності\n\n{order_table}\n\n"
            "Час — медіана за повторами одного розв'язання, мкс.\n")
    print(text)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "tables.md").write_text(text, encoding="utf-8")
    with (outdir / "error_table.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["method", "n", "h", "max_error", "end_error", "time_us"])
        for r in rows:
            w.writerow([r.method_key, r.n, r.h, r.max_error, r.end_error, r.time_us])
    print(f"Збережено: {outdir / 'tables.md'}, {outdir / 'error_table.csv'}")


if __name__ == "__main__":
    main()
