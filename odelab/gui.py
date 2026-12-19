"""Графічний інтерфейс на matplotlib.

Можливості
----------
* перемикання кількості кроків n = 5 / 10 / 20 та методу (або «усі методи»);
* введення f(x, y), x0, y(x0), кінця інтервалу та (необов'язково) точного розв'язку;
* анімація побудови розв'язку крок за кроком; для РК4 (і інших методів)
  показуються проміжні точки k1…kS разом з відрізками нахилу;
* автомасштабування осей X та Y за min/max даних, які зараз видно на графіку;
* експорт поточних результатів у CSV.

Запуск:  python -m odelab.gui [--n 10] [--method rk4|euler|heun|all] [--preset 0|1]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.widgets import Button, RadioButtons, Slider, TextBox

from .animation import Frame, build_frames
from .autoscale import compute_limits
from .expression import ExpressionError
from .io_utils import export_csv
from .plotting import EXACT_COLOR, fine_grid, style_for
from .problem import PRESETS, CauchyProblem
from .solvers import Solution, available_solvers, get_solver

N_CHOICES = (5, 10, 20)
ALL_KEY = "all"
STAGE_COLOR = "#ff7f0e"
# зміщення підписів k_j (у пунктах), щоб k2 і k3 (однакове x) не накладались
LABEL_OFFSETS = {"k1": (6, 7), "k2": (-20, 6), "k3": (7, -13), "k4": (7, -13)}


class SolverApp:
    """Головне вікно застосунку (Controller + View; обчислення — у odelab.solvers)."""

    def __init__(
        self,
        preset: int = 0,
        n: int = 10,
        mode: str = "rk4",
        out_dir: str | Path = "output",
    ) -> None:
        self.preset_names = list(PRESETS)
        self.preset = preset
        self.problem = PRESETS[self.preset_names[preset]]()
        self.n = n
        self.mode = mode
        self.out_dir = Path(out_dir)
        self.solutions: dict[str, Solution] = {}
        self.frames: list[Frame] = []
        self.idx = 0
        self.playing = False
        self.last_export: Path | None = None
        self._build_ui()
        self.recompute(show_final=True)

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        self.fig = plt.figure(figsize=(14, 8))
        try:
            self.fig.canvas.manager.set_window_title("ЛР №3: методи Ейлера, Хойна, РК4")
        except AttributeError:
            pass
        self.ax = self.fig.add_axes([0.06, 0.31, 0.61, 0.62])
        self.info = self.fig.text(0.06, 0.225, "", fontsize=10, family="monospace", va="top")
        self.status = self.fig.text(0.06, 0.098, "", fontsize=10, color="#b00020", va="top")

        solvers = available_solvers()
        self.method_keys = [s.key for s in solvers] + [ALL_KEY]
        method_labels = [s.name for s in solvers] + ["Усі методи"]
        self._label_to_key = dict(zip(method_labels, self.method_keys))
        ax_m = self.fig.add_axes([0.72, 0.76, 0.25, 0.16])
        ax_m.set_title("Метод", loc="left", fontsize=10)
        self.radio_method = RadioButtons(ax_m, method_labels, active=self.method_keys.index(self.mode))
        self.radio_method.on_clicked(self._on_method)

        ax_n = self.fig.add_axes([0.72, 0.60, 0.25, 0.12])
        ax_n.set_title("Кількість кроків n", loc="left", fontsize=10)
        self.radio_n = RadioButtons(ax_n, [str(v) for v in N_CHOICES],
                                    active=N_CHOICES.index(self.n) if self.n in N_CHOICES else 1)
        self.radio_n.on_clicked(lambda label: self.set_n(int(label)))

        ax_p = self.fig.add_axes([0.72, 0.47, 0.25, 0.10])
        ax_p.set_title("Приклад", loc="left", fontsize=10)
        self.radio_preset = RadioButtons(ax_p, self.preset_names, active=self.preset)
        self.radio_preset.on_clicked(self._on_preset)

        # поля введення (мітка зліва від поля)
        self.boxes: dict[str, TextBox] = {}
        specs = [("f", "f(x, y) =", 0.365), ("x0", "x₀ =", 0.305), ("y0", "y(x₀) =", 0.245),
                 ("x_end", "x кінець =", 0.185), ("exact", "y точн. (x) =", 0.125)]
        for key, label, y in specs:
            axb = self.fig.add_axes([0.81, y, 0.16, 0.04])
            box = TextBox(axb, label + " ", initial="")
            box.on_submit(lambda _text: self.apply_inputs())
            self.boxes[key] = box
        self._fill_boxes()

        self.btn_apply = Button(self.fig.add_axes([0.81, 0.06, 0.16, 0.045]), "Застосувати")
        self.btn_apply.on_clicked(lambda _e: self.apply_inputs())

        self.btn_play = Button(self.fig.add_axes([0.06, 0.02, 0.10, 0.05]), "Старт")
        self.btn_play.on_clicked(lambda _e: self.toggle_play())
        self.btn_step = Button(self.fig.add_axes([0.17, 0.02, 0.10, 0.05]), "Крок ▶")
        self.btn_step.on_clicked(lambda _e: self.step_once())
        self.btn_reset = Button(self.fig.add_axes([0.28, 0.02, 0.10, 0.05]), "Скинути")
        self.btn_reset.on_clicked(lambda _e: self.reset())
        self.btn_csv = Button(self.fig.add_axes([0.39, 0.02, 0.13, 0.05]), "Експорт CSV")
        self.btn_csv.on_clicked(lambda _e: self.export())
        self.slider = Slider(self.fig.add_axes([0.60, 0.035, 0.12, 0.025]), "мс/кадр ", 50, 1500,
                             valinit=400, valstep=50)
        self.slider.on_changed(self._on_speed)

        self.timer = self.fig.canvas.new_timer(interval=int(self.slider.val))
        self.timer.add_callback(self._tick)
        self.fig.canvas.mpl_connect("close_event", lambda _e: self.timer.stop())

    def _fill_boxes(self) -> None:
        p = self.problem
        values = {"f": p.f_text, "x0": f"{p.x0:g}", "y0": f"{p.y0:g}",
                  "x_end": f"{p.x_end:g}", "exact": p.exact_text}
        for key, box in self.boxes.items():
            box.eventson = False          # не викликати on_submit під час програмного заповнення
            box.set_val(values[key])
            box.eventson = True

    # ------------------------------------------------------------------ керування станом
    def apply_inputs(self) -> bool:
        """Читає поля введення, перебудовує задачу. Повертає True, якщо успішно."""
        t = {k: b.text.strip() for k, b in self.boxes.items()}
        try:
            problem = CauchyProblem.from_strings(
                t["f"],
                float(t["x0"].replace(",", ".")),
                float(t["y0"].replace(",", ".")),
                float(t["x_end"].replace(",", ".")),
                t["exact"],
                title=f"y' = {t['f']}",
            )
        except (ExpressionError, ValueError) as exc:
            self._set_status(f"Помилка введення: {exc}")
            return False
        self.problem = problem
        self._set_status("")
        self.recompute(show_final=True)
        return True

    def _on_preset(self, label: str) -> None:
        self.preset = self.preset_names.index(label)
        self.problem = PRESETS[label]()
        self._fill_boxes()
        self._set_status("")
        self.recompute(show_final=True)

    def _on_method(self, label: str) -> None:
        self.set_mode(self._label_to_key[label])

    @staticmethod
    def _sync_radio(radio: RadioButtons, index: int) -> None:
        """Переставляє перемикач без виклику його обробника (щоб стан UI = стан моделі)."""
        if radio.index_selected != index:
            radio.eventson = False
            radio.set_active(index)
            radio.eventson = True

    def set_mode(self, key: str) -> None:
        if key not in self.method_keys:
            raise KeyError(key)
        self.mode = key
        self._sync_radio(self.radio_method, self.method_keys.index(key))
        self.recompute(show_final=True)

    def set_n(self, n: int) -> None:
        if int(n) not in N_CHOICES:
            raise ValueError(f"n має бути одним із {N_CHOICES}")
        self.n = int(n)
        self._sync_radio(self.radio_n, N_CHOICES.index(self.n))
        self.recompute(show_final=True)

    def recompute(self, show_final: bool) -> None:
        """Обчислює розв'язки всіма методами (дешево) і перебудовує послідовність кадрів."""
        self.stop()
        self.solutions = {
            s.key: self.problem.solve(s, self.n, trace=True) for s in available_solvers()
        }
        per_step = 0 if self.mode == ALL_KEY else get_solver(self.mode).stages
        self.frames = build_frames(self.n, per_step)
        self.idx = len(self.frames) - 1 if show_final else 0
        self.draw_frame(self.idx)

    # ------------------------------------------------------------------ анімація
    def toggle_play(self) -> None:
        if self.playing:
            self.stop()
        else:
            if self.idx >= len(self.frames) - 1:
                self.idx = 0
                self.draw_frame(0)
            self.playing = True
            self.btn_play.label.set_text("Пауза")
            self.timer.start()
            self.fig.canvas.draw_idle()

    def stop(self) -> None:
        self.playing = False
        self.timer.stop()
        self.btn_play.label.set_text("Старт")

    def step_once(self) -> None:
        self.stop()
        self.advance()

    def reset(self) -> None:
        self.stop()
        self.idx = 0
        self.draw_frame(0)

    def advance(self) -> bool:
        """Наступний кадр. Повертає False, якщо анімацію завершено."""
        if self.idx >= len(self.frames) - 1:
            return False
        self.idx += 1
        self.draw_frame(self.idx)
        return True

    def _tick(self) -> None:
        if not self.advance():
            self.stop()
            self.fig.canvas.draw_idle()

    def _on_speed(self, value: float) -> None:
        self.timer.interval = int(value)

    # ------------------------------------------------------------------ малювання
    def _shown(self) -> list[Solution]:
        if self.mode == ALL_KEY:
            return [self.solutions[s.key] for s in available_solvers()]
        return [self.solutions[self.mode]]

    def draw_frame(self, idx: int) -> None:
        ax, p = self.ax, self.problem
        frame = self.frames[idx]
        ax.clear()
        xs_all: list[np.ndarray] = []
        ys_all: list[np.ndarray] = []

        xf = fine_grid(p)
        yf, ref_label = p.reference_values(xf)
        ax.plot(xf, yf, color=EXACT_COLOR, lw=2.2, label=ref_label, zorder=2)
        xs_all.append(xf)
        ys_all.append(yf)

        shown = self._shown()
        for sol in shown:
            color, marker, ls = style_for(sol.method_key)
            d = frame.done
            ax.plot(sol.x[: d + 1], sol.y[: d + 1], color=color, marker=marker, ls=ls,
                    ms=6, lw=1.5, label=sol.method_name, zorder=3)
            xs_all.append(sol.x[: d + 1])
            ys_all.append(sol.y[: d + 1])

        stage_text = ""
        if len(shown) == 1 and frame.stage > 0 and frame.done < self.n:
            sol = shown[0]
            stages = sol.trace[frame.done][: frame.stage]
            half = 0.3 * sol.h                       # півдовжина відрізка нахилу по x
            n_st = len(sol.trace[0])
            stage_legend = ("Проміжна точка k₁" if n_st == 1 else f"Проміжні точки k₁…k{subscript(n_st)}") \
                + " (відрізки — нахили)"
            for k, st in enumerate(stages):
                xs = np.array([st.x - half, st.x + half])
                ys = st.y + st.k * (xs - st.x)
                ax.plot(xs, ys, color=STAGE_COLOR, lw=1.3, zorder=4)
                ax.scatter([st.x], [st.y], color=STAGE_COLOR, marker="D", s=38, zorder=5,
                           label=stage_legend if k == 0 else "_nolegend_")
                ax.annotate(st.label, (st.x, st.y), textcoords="offset points",
                            xytext=LABEL_OFFSETS.get(st.label, (6, 7)), fontsize=9,
                            color=STAGE_COLOR, zorder=6)
                xs_all.append(xs)
                ys_all.append(ys)
            stage_text = "  ".join(f"{st.label} = {st.k:.5g}" for st in stages)

        # --- автомасштабування по min/max того, що зараз видно
        ax.set_xlim(*compute_limits(xs_all, margin=0.04))
        ax.set_ylim(*compute_limits(ys_all, margin=0.08))

        h = (p.x_end - p.x0) / self.n
        title = p.title or f"y' = {p.f_text}"
        ax.set_title(f"{title}   |   n = {self.n}, h = {h:g}   |   "
                     f"{'усі методи' if self.mode == ALL_KEY else shown[0].method_name}")
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.grid(alpha=0.3)
        ax.legend(loc="best", fontsize=9)

        self._update_info(frame, shown, stage_text)
        self.fig.canvas.draw_idle()

    def _update_info(self, frame: Frame, shown: list[Solution], stage_text: str) -> None:
        total = len(self.frames)
        step_no = frame.done + 1 if stage_text else frame.done
        head = f"кадр {self.idx + 1}/{total}   крок {step_no}/{self.n}"
        if stage_text:
            self.info.set_text(f"{head}\nобчислення: {stage_text}")
            return
        d = frame.done
        lines = [head]
        for sol in shown:
            err = self.problem.errors(sol)
            e = f"  |похибка| = {err[d]:.3e}" if err is not None else ""
            lines.append(f"{sol.method_name:<6} x = {sol.x[d]:.4g}  y = {sol.y[d]:.6g}{e}")
        self.info.set_text("\n".join(lines))

    def _set_status(self, text: str) -> None:
        self.status.set_text(text)
        self.fig.canvas.draw_idle()

    # ------------------------------------------------------------------ CSV
    def export(self, path: str | Path | None = None) -> Path:
        """Зберігає таблицю для поточних задачі та n (усі методи) у CSV."""
        target = Path(path) if path else self.out_dir / f"result_n{self.n}.csv"
        solutions = [self.solutions[s.key] for s in available_solvers()]
        self.last_export = export_csv(target, self.problem, solutions)
        self._set_status(f"CSV збережено: {self.last_export}")
        self.status.set_color("#1b5e20")
        return self.last_export


def subscript(n: int) -> str:
    return str(n).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="GUI: Ейлер / Хойн / РК4")
    parser.add_argument("--n", type=int, choices=N_CHOICES, default=10)
    parser.add_argument("--method", default="rk4", choices=[s.key for s in available_solvers()] + [ALL_KEY])
    parser.add_argument("--preset", type=int, default=0, choices=range(len(PRESETS)),
                        help="0 — варіант 15, 1 — y'=−20y")
    parser.add_argument("--out-dir", default="output")
    args = parser.parse_args(argv)
    SolverApp(preset=args.preset, n=args.n, mode=args.method, out_dir=args.out_dir)
    plt.show()


if __name__ == "__main__":
    main()
