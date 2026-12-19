"""Генерує зображення та числа для звіту (docs/report/img, data.json). Запуск: python docs/report/make_assets.py"""
import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
IMG = Path(__file__).resolve().parent / "img"
IMG.mkdir(exist_ok=True)

from odelab.analysis import compute_error_table, compute_order_ratios, euler_amplification
from odelab.plotting import plot_errors, plot_solutions, plot_stability
from odelab.problem import stability_problem, variant15
from odelab.solvers import EulerSolver, HeunSolver, RK4Solver, available_solvers
from matplotlib.figure import Figure

FONT = "DejaVu Sans"

# ------------------------------------------------------------------ блок-схеми (matplotlib, ортогональні стрілки)
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

FS = 8.0            # розмір шрифту, pt
LH = 0.150          # висота рядка, дюйми
GAP = 0.22          # проміжок між блоками


def flow(name, step_lines):
    elems = [
        ("term", ["Початок"], None),
        ("io", ["Ввід: f(x, y), x₀, y₀, xₖ, n"], None),
        ("proc", ["h = (xₖ − x₀)/n", "x = x₀,  y = y₀,  i = 0", "записати (x₀, y₀)"], None),
        ("dec", ["i < n ?"], None),
        ("proc", step_lines, "#eaf1fb"),
        ("proc", ["y = y_new;  i = i + 1", "x = x₀ + i·h", "записати (x, y)"], None),
        ("io", ["Вивід: x₀…xₙ, y₀…yₙ"], None),
        ("term", ["Кінець"], None),
    ]
    meas = Figure(dpi=200)
    rend = FigureCanvasAgg(meas).get_renderer()

    def text_w(lines):
        w = 0
        for l in lines:
            t = meas.text(0, 0, l, fontsize=FS, family=FONT)
            w = max(w, t.get_window_extent(rend).width / 200)
        return w

    sizes = []
    for kind, lines, _ in elems:
        tw = text_w(lines)
        h = len(lines) * LH + 0.14
        if kind == "term":
            sizes.append((tw + 0.35, h))
        elif kind == "io":
            sizes.append((tw + 0.55, h))
        elif kind == "dec":
            sizes.append((tw * 1.7 + 0.25, 0.52))
        else:
            sizes.append((tw + 0.22, h))
    maxw = max(w for w, _ in sizes)
    margin = 0.32
    W = maxw + 2 * margin
    total_h = sum(h for _, h in sizes) + GAP * (len(elems) - 1) + 0.2
    fig = Figure(figsize=(W, total_h), dpi=220)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, total_h); ax.axis("off")
    cx = W / 2
    y = total_h - 0.1
    pos = []                                    # (центр y, w, h)
    for (kind, lines, fill), (w, h) in zip(elems, sizes):
        yc = y - h / 2
        pos.append((yc, w, h))
        fc = fill or "white"
        if kind == "term":
            ax.add_patch(FancyBboxPatch((cx - w / 2, yc - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={h/2}",
                                        fc=fc, ec="black", lw=1))
        elif kind == "io":
            sk = 0.11
            ax.add_patch(Polygon([(cx - w / 2 + sk, yc + h / 2), (cx + w / 2, yc + h / 2),
                                  (cx + w / 2 - sk, yc - h / 2), (cx - w / 2, yc - h / 2)], closed=True,
                                 fc=fc, ec="black", lw=1))
        elif kind == "dec":
            ax.add_patch(Polygon([(cx, yc + h / 2), (cx + w / 2, yc), (cx, yc - h / 2), (cx - w / 2, yc)],
                                 closed=True, fc=fc, ec="black", lw=1))
        else:
            ax.add_patch(Rectangle((cx - w / 2, yc - h / 2), w, h, fc=fc, ec="black", lw=1))
        ax.text(cx, yc, "\n".join(lines), ha="center", va="center", fontsize=FS, family=FONT,
                linespacing=1.25)
        y -= h + GAP

    def arrow(p0, p1):
        ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>", lw=1, color="black",
                                                         shrinkA=0, shrinkB=0, mutation_scale=8))

    def line(pts):
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color="black", lw=1, solid_capstyle="butt")

    # вертикальні стрілки
    for i in range(len(elems) - 1):
        arrow((cx, pos[i][0] - pos[i][2] / 2), (cx, pos[i + 1][0] + pos[i + 1][2] / 2))
    # у стрілці cond → step додаємо підпис «так», а cond → вивід (ні) йде вправо й вниз
    yc_c, wc, hc = pos[3]
    ax.text(cx + 0.06, yc_c - hc / 2 - GAP / 2 - 0.01, "так", fontsize=FS - 0.5, family=FONT, va="center")
    xr = cx + maxw / 2 + 0.2
    xl = cx - maxw / 2 - 0.2
    # ні: вправо від умови, вниз до блоку виведення
    yo, wo, ho = pos[6]
    line([(cx + wc / 2, yc_c), (xr, yc_c), (xr, yo)])
    arrow((xr, yo), (cx + wo / 2 - 0.055, yo))
    ax.text(cx + wc / 2 + 0.05, yc_c + 0.06, "ні", fontsize=FS - 0.5, family=FONT, va="bottom")
    # зворотний зв'язок циклу: з блоку оновлення вліво, вгору до умови
    yu, wu, hu = pos[5]
    line([(cx - wu / 2, yu), (xl, yu), (xl, yc_c)])
    arrow((xl, yc_c), (cx - wc / 2, yc_c))
    fig.savefig(IMG / f"{name}.png")


flow("flow_euler", ["k₁ = f(x, y)", "y_new = y + h·k₁"])
flow("flow_heun", ["k₁ = f(x, y)", "y* = y + h·k₁", "k₂ = f(x + h, y*)", "y_new = y + h·(k₁ + k₂)/2"])
flow("flow_rk4", ["k₁ = f(x, y)", "k₂ = f(x + h/2, y + h/2·k₁)", "k₃ = f(x + h/2, y + h/2·k₂)",
                  "k₄ = f(x + h, y + h·k₃)", "y_new = y + h/6·(k₁ + 2k₂ + 2k₃ + k₄)"])

# ------------------------------------------------------------------ UML діаграма класів
uml = f'''digraph U {{
  graph [rankdir=BT, nodesep=0.45, ranksep=0.55, dpi=200, pad=0.15];
  node  [shape=record, fontname="{FONT}", fontsize=10, style=filled, fillcolor="white"];
  edge  [fontname="{FONT}", fontsize=9];
  Solver [fillcolor="#eaf1fb", label="{{«abstract»\\nSolver|+ key: str\\l+ name: str\\l+ order: int\\l+ stages: int\\l|+ step(f, x, y, h, trace): float  \\{{abstract\\}}\\l+ solve(f, x0, y0, x_end, n, trace): Solution\\l}}"];
  Euler [label="{{EulerSolver|order = 1, stages = 1|+ step(...)\\l}}"];
  Heun  [label="{{HeunSolver|order = 2, stages = 2|+ step(...)\\l}}"];
  RK4   [label="{{RK4Solver|order = 4, stages = 4|+ step(...)\\l}}"];
  Reg   [fillcolor="#f6f6f6", label="{{«registry»\\nSolverRegistry|− _REGISTRY: dict[str, type]\\l|+ register_solver(cls)\\l+ get_solver(key): Solver\\l+ available_solvers(): list\\l}}"];
  Prob  [fillcolor="#fff6dc", label="{{CauchyProblem  «Context»|+ f, x0, y0, x_end\\l+ exact: callable\\l|+ solve(solver, n, trace): Solution\\l+ errors(solution): ndarray\\l+ exact_values(xs): ndarray\\l}}"];
  Sol   [label="{{Solution|+ x, y: ndarray\\l+ n, h, elapsed\\l+ trace: list[list[Stage]]\\l}}"];
  Stage [label="{{Stage|+ label: str\\l+ x, y, k: float\\l}}"];
  App   [fillcolor="#e9f6e9", label="{{SolverApp  «GUI»|+ problem, n, mode\\l+ solutions, frames\\l|+ set_n(n), set_mode(key)\\l+ draw_frame(i), advance()\\l+ apply_inputs(), export()\\l}}"];
  Euler -> Solver [arrowhead=empty];
  Heun  -> Solver [arrowhead=empty];
  RK4   -> Solver [arrowhead=empty];
  Reg   -> Solver [dir=both, arrowtail=odiamond, arrowhead=none, headlabel="  *", labeldistance=1.6, label=" реєструє"];
  Prob  -> Solver [arrowhead=vee, style=dashed, label=" використовує\\n (Strategy)"];
  Solver -> Sol  [arrowhead=vee, style=dashed, label=" створює"];
  Sol   -> Stage [dir=both, arrowtail=diamond, arrowhead=none, headlabel=" *", labeldistance=1.6];
  App   -> Prob  [arrowhead=vee, label=" 1"];
  App   -> Reg   [arrowhead=vee, style=dashed, label=" вибір методу"];
}}'''
(IMG / "u.dot").write_text(uml, encoding="utf-8")
subprocess.run(["dot", "-Tpng", str(IMG / "u.dot"), "-o", str(IMG / "uml_class.png")], check=True)
(IMG / "u.dot").unlink()

# ------------------------------------------------------------------ діаграма послідовності (matplotlib)
def sequence():
    parts = ["Користувач", "SolverApp\n(GUI)", "CauchyProblem", "RK4Solver\n(Solver)", "f(x, y)"]
    xs = [0.9, 3.1, 5.5, 8.1, 10.9]
    msgs = [  # (від, до, текст, пунктир)
        (0, 1, "обрати метод / n", False),
        (1, 1, "recompute(): для кожного зареєстрованого методу", False),
        (1, 2, "solve(solver, n, trace=True)", False),
        (2, 3, "solve(f, x₀, y₀, xₖ, n, trace)", False),
        ("loop", "loop  [i = 0 … n − 1]"),
        (3, 4, "k₁ = f(xᵢ, yᵢ)", False),
        (3, 4, "k₂, k₃ = f(xᵢ + h/2, …)", False),
        (3, 4, "k₄ = f(xᵢ + h, …)", False),
        (3, 3, "yᵢ₊₁ = yᵢ + h·(k₁+2k₂+2k₃+k₄)/6", False),
        ("end",),
        (3, 2, "Solution(x, y, trace, elapsed)", True),
        (2, 1, "Solution", True),
        (1, 1, "build_frames(); draw_frame(i): автомасштаб осей", False),
        (1, 0, "анімація k₁…k₄ → yᵢ₊₁", True),
    ]
    H = 0.62
    total = len(msgs) * H + 1.5
    fig = Figure(figsize=(11.6, total * 0.78), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 11.9); ax.set_ylim(0, total); ax.axis("off")
    top = total - 0.5
    for x, t in zip(xs, parts):
        ax.text(x, top, t, ha="center", va="center", fontsize=10, family=FONT,
                bbox=dict(boxstyle="round,pad=0.35", fc="#eaf1fb", ec="black"))
        ax.plot([x, x], [top - 0.5, 0.25], color="gray", lw=1, ls=(0, (4, 3)), zorder=0)
    y = top - 1.0
    loop_top = None
    for m in msgs:
        if m[0] == "loop":
            loop_top = y + 0.25
            ax.text(xs[2] + 0.75, loop_top - 0.08, m[1], fontsize=9, family=FONT, va="top", ha="left",
                    fontweight="bold", color="#7a5c00")
            y -= 0.5
            continue
        if m[0] == "end":
            ax.add_patch(plt.Rectangle((xs[2] + 0.65, y + 0.38), 11.75 - xs[2] - 0.65, loop_top - y - 0.38,
                                       fill=False, ec="#b58900", lw=1.3, zorder=1))
            y -= 0.1
            continue
        a, b, text, dashed = m
        xa, xb = xs[a], xs[b]
        if a == b:
            ax.annotate("", xy=(xa, y - 0.2), xytext=(xa, y + 0.1),
                        arrowprops=dict(arrowstyle="-|>", connectionstyle="arc3,rad=-1.6", lw=1))
            ax.text(xa + 0.45, y - 0.05, text, fontsize=9, family=FONT, va="center")
        else:
            ax.annotate("", xy=(xb, y), xytext=(xa, y),
                        arrowprops=dict(arrowstyle="-|>" if not dashed else "->", lw=1.1,
                                        ls="--" if dashed else "-"))
            ax.text((xa + xb) / 2, y + 0.1, text, fontsize=9, family=FONT, ha="center", va="bottom",
                    bbox=dict(fc="white", ec="none", pad=0.6))
        y -= H
    fig.savefig(IMG / "uml_sequence.png")
sequence()

# ------------------------------------------------------------------ графіки для друку (великі шрифти)
problem = variant15()
solvers = available_solvers()
with plt.rc_context({"font.size": 10, "axes.titlesize": 10, "legend.fontsize": 8}):
    for n in (5, 10, 20):
        sols = [problem.solve(s, n) for s in solvers]
        for kind, fn in (("solutions", plot_solutions), ("errors", plot_errors)):
            fig = Figure(figsize=(5.6, 3.9), dpi=200, layout="constrained")
            ax = fig.add_subplot(111)
            fn(ax, problem, n, sols)
            fig.savefig(IMG / f"{kind}_n{n}.png")

    sp = stability_problem()
    sols = [sp.solve(EulerSolver(), n) for n in (5, 10, 20)]
    bounded = [s for s in sols if abs(euler_amplification(-20, s.h)) <= 1]
    fig = Figure(figsize=(11.2, 4.6), dpi=200, layout="constrained")
    a1, a2 = fig.subplots(1, 2)
    plot_stability(a1, sp, sols, -20.0)
    plot_stability(a2, sp, bounded, -20.0)
    a2.set_title("Збільшено: n = 10 та 20 (|1 + hλ| ≤ 1)")
    for a in (a1, a2):
        a.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16))
    fig.savefig(IMG / "stability.png")

# ------------------------------------------------------------------ скріншот GUI
from odelab.gui import SolverApp
app = SolverApp(preset=0, n=5, mode="rk4")
app.reset()
for _ in range(8):
    app.advance()
app.fig.set_dpi(130)
app.fig.savefig(IMG / "gui_rk4.png")
plt.close(app.fig)

# ------------------------------------------------------------------ числа
rows = compute_error_table(problem, (5, 10, 20), repeats=300)
orders = compute_order_ratios(rows)
fine = {}
for s in solvers:
    fine[s.key] = []
    for a in (20, 40, 80, 160):
        ea = problem.errors(problem.solve(s, a)).max(); eb = problem.errors(problem.solve(s, 2 * a)).max()
        fine[s.key].append(float(ea / eb))
ord_detail = []
for s in solvers:
    for a, b in ((5, 10), (10, 20)):
        ea = float(problem.errors(problem.solve(s, a)).max()); eb = float(problem.errors(problem.solve(s, b)).max())
        ord_detail.append(dict(key=s.key, name=s.name, a=a, b=b, ea=ea, eb=eb, r=ea / eb, th=2 ** s.order))
stab = []
for n in (5, 10, 20):
    sol = sp.solve(EulerSolver(), n)
    stab.append(dict(n=n, h=sol.h, q=euler_amplification(-20, sol.h), y=[float(v) for v in sol.y[:6]]))
sys.path.insert(0, str(ROOT / "scripts"))
from make_results import BrokenRK4, WeightsRK4  # noqa: E402

control = []
for sv in (BrokenRK4(), WeightsRK4()):
    r = []
    for a, b in ((5, 10), (10, 20)):
        ea = problem.errors(problem.solve(sv, a)).max(); eb = problem.errors(problem.solve(sv, b)).max()
        r.append(float(ea / eb))
    control.append(dict(name=sv.name, r=r))
json.dump(dict(control=control,
    errors=[r.__dict__ for r in rows], orders=ord_detail, fine=fine, stab=stab,
    exact_end=float(problem.exact(2.0)),
    ends={s.key: float(problem.solve(s, 20).y[-1]) for s in solvers},
), open(Path(__file__).parent / "data.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("assets ok:", sorted(p.name for p in IMG.iterdir()))
