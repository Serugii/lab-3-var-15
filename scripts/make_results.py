"""Формує папку results/: фінальні PNG графіків і таблиць + текстовий звіт про порядок точності.

Запуск: python scripts/make_results.py [--outdir results]
"""
import _bootstrap  # noqa: F401

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure

from odelab.analysis import compute_error_table, euler_amplification, format_error_table
from odelab.problem import stability_problem, variant15
from odelab.solvers import EulerSolver, Solver, available_solvers

ROOT = Path(__file__).resolve().parent.parent


class BrokenRK4(Solver):
    """Контроль: РК4 з h замість h/2 у k2, k3."""
    key, name, order, stages = "rk4_h", "РК4 (h замість h/2 у k₂,k₃)", 4, 4

    def step(self, f, x, y, h, trace=None):
        k1 = f(x, y); k2 = f(x + h / 2, y + h * k1); k3 = f(x + h / 2, y + h * k2)
        k4 = f(x + h, y + h * k3)
        return y + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6


class WeightsRK4(Solver):
    """Контроль: РК4 з вагами (1,1,1,1)/4."""
    key, name, order, stages = "rk4_w", "РК4 (ваги 1,1,1,1 /4)", 4, 4

    def step(self, f, x, y, h, trace=None):
        k1 = f(x, y); k2 = f(x + h / 2, y + h / 2 * k1); k3 = f(x + h / 2, y + h / 2 * k2)
        k4 = f(x + h, y + h * k3)
        return y + h * (k1 + k2 + k3 + k4) / 4


def table_png(path: Path, title: str, header, rows, widths=None, highlight=None):
    fig = Figure(figsize=(max(9, 1.55 * len(header)), 0.38 * (len(rows) + 1) + 0.6), dpi=130)
    ax = fig.add_subplot(111)
    ax.axis("off")
    ax.set_title(title, fontsize=12, pad=2)
    tbl = ax.table(cellText=rows, colLabels=header, loc="center", cellLoc="center", colWidths=widths)
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(9.5)
    tbl.scale(1, 1.35)
    for (r, c), cell in tbl.get_celld().items():
        if r == 0:
            cell.set_facecolor("#d9e2f3"); cell.set_text_props(weight="bold")
        elif highlight and highlight(r - 1):
            cell.set_facecolor("#fff2cc")
    fig.savefig(path, bbox_inches="tight")


def order_rows(problem, solver, pairs):
    out = []
    for a, b in pairs:
        ea = float(problem.errors(problem.solve(solver, a)).max())
        eb = float(problem.errors(problem.solve(solver, b)).max())
        out.append((solver, a, b, ea, eb, ea / eb))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--outdir", default="results")
    args = ap.parse_args()
    out = ROOT / args.outdir
    out.mkdir(parents=True, exist_ok=True)

    problem = variant15()
    pairs = [(5, 10), (10, 20)]
    lines = ["Порядок точності: e(h) = max|y(x_i) − y_i|, відношення e(h)/e(h/2), варіант 15", ""]
    header = ["Метод", "n → 2n", "h → h/2", "e(h)", "e(h/2)", "e(h)/e(h/2)", "Теорія 2^p", "Відхилення"]
    rows = []
    for s in available_solvers():
        for _, a, b, ea, eb, r in order_rows(problem, s, pairs):
            th = 2.0 ** s.order
            rows.append([s.name, f"{a}→{b}", f"{2/a:g}→{2/b:g}", f"{ea:.4e}", f"{eb:.4e}",
                         f"{r:.2f}", f"{th:.0f}", f"{(r / th - 1) * 100:+.0f}%"])
            lines.append(f"{s.name:<6} n={a:>2}→{b:>2}  e(h)={ea:.6e}  e(h/2)={eb:.6e}  ratio={r:.4f}  (теорія {th:.0f})")
    table_png(out / "table_order_ratios.png",
              "Відношення похибок e(h)/e(h/2) на сітках лабораторної (n = 5 → 10 → 20)", header, rows)

    # асимптотика на дрібніших сітках
    fine = [(20, 40), (40, 80), (80, 160), (160, 320)]
    frows = []
    lines += ["", "Дрібніші сітки (максимальна похибка):"]
    for s in available_solvers():
        rr = [order_rows(problem, s, [p])[0][5] for p in fine]
        frows.append([s.name] + [f"{v:.2f}" for v in rr] + [f"{2 ** s.order:.0f}"])
        lines.append(f"{s.name:<6} " + "  ".join(f"{a}→{b}: {v:.3f}" for (a, b), v in zip(fine, rr)))
    table_png(out / "table_order_ratios_fine.png", "Збіжність відношення e(h)/e(h/2) до 2^p на дрібніших сітках",
              ["Метод"] + [f"{a}→{b}" for a, b in fine] + ["Теорія 2^p"], frows)

    # контроль: зламані РК4
    crows = []
    lines += ["", "Контроль (зламаний РК4 має давати відношення, далеке від 16):"]
    for s in (BrokenRK4(), WeightsRK4()):
        rr = [order_rows(problem, s, [p])[0][5] for p in pairs]
        crows.append([s.name] + [f"{v:.2f}" for v in rr] + ["16"])
        lines.append(f"{s.name:<30} 5→10: {rr[0]:.3f}  10→20: {rr[1]:.3f}")
    table_png(out / "table_rk4_control.png", "Контроль чутливості тесту порядку: РК4 з навмисними помилками",
              ["Варіант реалізації", "5→10", "10→20", "Теорія"], crows)

    # таблиця похибок і часу
    rows_e = compute_error_table(problem, (5, 10, 20), repeats=300)
    table_png(out / "table_errors_time.png", "Похибки та час виконання (варіант 15)",
              ["Метод", "n", "h", "Макс. похибка", "Похибка в кінці", "Час, мкс"],
              [[r.method_name, r.n, f"{r.h:g}", f"{r.max_error:.3e}", f"{r.end_error:.3e}", f"{r.time_us:.1f}"]
               for r in rows_e])

    # таблиця стійкості
    sp = stability_problem()
    srows = []
    for n in (5, 10, 20):
        sol = sp.solve(EulerSolver(), n)
        q = euler_amplification(-20.0, sol.h)
        beh = "|q|>1: зростання зі зміною знака" if abs(q) > 1 else (
            "|q|=1: коливання без загасання" if abs(q) == 1 else "|q|<1: загасання, без коливань")
        srows.append([n, f"{sol.h:g}", f"{-20 * sol.h:g}", f"{q:g}", beh,
                      ", ".join(f"{v:.4g}" for v in sol.y[:6])])
    table_png(out / "table_stability.png", "Стійкість методу Ейлера: y' = −20y, y(0)=1, [0; 1]",
              ["n", "h", "hλ", "q = 1+hλ", "Поведінка", "y₀ … y₅"], srows)
    lines += ["", "Стійкість (Ейлер, λ = −20): " + "; ".join(f"n={r[0]}: q={r[3]}" for r in srows)]
    (out / "order_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # графіки: беремо свіжозгенеровані
    with tempfile.TemporaryDirectory() as tmp:
        for script, extra in (("make_plots.py", []), ("stability_test.py", [])):
            subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--outdir", tmp, *extra],
                           check=True, capture_output=True, cwd=ROOT)
        for png in sorted(Path(tmp).glob("*.png")):
            shutil.copy(png, out / png.name)
    print("\n".join(lines))
    print(f"\nФайли у {out}: " + ", ".join(sorted(p.name for p in out.iterdir())))


if __name__ == "__main__":
    main()
