"""Smoke-тести GUI на неінтерактивному бекенді Agg."""
import matplotlib.pyplot as plt
import numpy as np
import pytest

from odelab.gui import ALL_KEY, SolverApp


@pytest.fixture
def app():
    a = SolverApp(preset=0, n=5, mode="rk4")
    yield a
    plt.close(a.fig)


def run_to_end(a):
    while a.advance():
        pass


def test_initial_state_and_frame_count(app):
    assert app.n == 5 and app.mode == "rk4"
    assert len(app.frames) == 1 + 5 * 5          # РК4: 4 проміжні точки + крок
    assert app.idx == len(app.frames) - 1        # після перемикання показано фінальний результат


def test_switching_n_and_method_updates_state_and_widgets(app):
    app.set_n(20)
    assert app.n == 20 and len(app.solutions["rk4"].x) == 21
    assert app.radio_n.value_selected == "20"
    app.set_mode("euler")
    assert app.mode == "euler" and len(app.frames) == 1 + 20 * 2
    assert app.radio_method.value_selected == "Ейлер"
    app.set_mode(ALL_KEY)
    assert len(app.frames) == 21 and app.radio_method.value_selected == "Усі методи"
    assert len(app.ax.lines) == 4                # еталон + 3 методи


def test_invalid_switch_values(app):
    with pytest.raises(ValueError):
        app.set_n(7)
    with pytest.raises(KeyError):
        app.set_mode("nope")


def test_radio_clicks_trigger_same_logic(app):
    app.radio_n.set_active(2)                     # як клік по «20»
    assert app.n == 20
    app.radio_method.set_active(0)                # «Ейлер»
    assert app.mode == "euler"


def test_rk4_animation_shows_k1_to_k4(app):
    app.reset()
    labels_seen = []
    for _ in range(4):
        app.advance()
        labels_seen.append([t.get_text() for t in app.ax.texts])
    assert labels_seen == [["k1"], ["k1", "k2"], ["k1", "k2", "k3"], ["k1", "k2", "k3", "k4"]]
    app.advance()                                  # крок завершено: проміжні точки зникли, є нова точка
    assert len(app.ax.texts) == 0
    numeric_line = [ln for ln in app.ax.lines if ln.get_label() == "РК4"][0]
    assert len(numeric_line.get_xdata()) == 2


def test_animation_adds_one_point_per_step(app):
    app.reset()
    sizes = []
    while True:
        line = [ln for ln in app.ax.lines if ln.get_label() == "РК4"][0]
        sizes.append(len(line.get_xdata()))
        if not app.advance():
            break
    assert sizes[0] == 1 and sizes[-1] == 6
    assert sizes == sorted(sizes)


def test_autoscale_follows_blowup_in_stability_preset():
    a = SolverApp(preset=1, n=5, mode="euler")
    try:
        a.reset()
        lo0, hi0 = a.ax.get_ylim()
        assert hi0 < 10                            # на початку видно лише e^(−20x) та y0 = 1
        run_to_end(a)
        lo, hi = a.ax.get_ylim()
        y = a.solutions["euler"].y
        assert lo <= y.min() == -243 and hi >= y.max() == 81   # усі точки у видимій зоні
        x0, x1 = a.ax.get_xlim()
        assert x0 <= 0 and x1 >= 1
    finally:
        plt.close(a.fig)


def test_autoscale_covers_all_methods_in_comparison_mode(app):
    app.set_mode(ALL_KEY)
    lo, hi = app.ax.get_ylim()
    for sol in app.solutions.values():
        assert lo <= sol.y.min() and hi >= sol.y.max()


def test_play_pause_and_timer_tick(app):
    app.reset()
    app.toggle_play()
    assert app.playing and app.btn_play.label.get_text() == "Пауза"
    for _ in range(len(app.frames)):
        app._tick()
    assert not app.playing and app.idx == len(app.frames) - 1
    app.toggle_play()                              # з кінця — перезапуск з першого кадру
    assert app.idx == 0 and app.playing
    app.toggle_play()
    assert not app.playing


def test_speed_slider_changes_timer_interval(app):
    app.slider.set_val(900)
    assert app.timer.interval == 900


def test_apply_custom_problem_and_invalid_input(app):
    for key, val in {"f": "x + y", "x0": "0", "y0": "1", "x_end": "1", "exact": ""}.items():
        app.boxes[key].eventson = False
        app.boxes[key].set_val(val)
        app.boxes[key].eventson = True
    assert app.apply_inputs()
    assert app.problem.f_text == "x + y" and app.problem.exact is None
    assert any("Еталон" in ln.get_label() for ln in app.ax.lines)   # без точного — еталон РК4

    app.boxes["f"].eventson = False
    app.boxes["f"].set_val("__import__('os')")
    app.boxes["f"].eventson = True
    assert not app.apply_inputs()
    assert "Помилка" in app.status.get_text()
    assert app.problem.f_text == "x + y"           # стару задачу збережено


def test_preset_switch(app):
    app.radio_preset.set_active(1)
    assert app.problem.f_text == "-20*y"
    assert app.boxes["f"].text == "-20*y"


def test_gui_export_csv(app, tmp_path):
    path = app.export(tmp_path / "gui.csv")
    assert path.exists() and "CSV збережено" in app.status.get_text()
    assert len(path.read_text(encoding="utf-8").splitlines()) == 6 + 1


def test_new_solver_appears_in_gui_without_gui_changes():
    from odelab import Solver, register_solver
    from odelab.solvers import unregister_solver

    @register_solver
    class MidpointSolver(Solver):
        key, name, order, stages = "midpoint", "Середньої точки", 2, 2

        def step(self, f, x, y, h, trace=None):
            k1 = f(x, y)
            k2 = f(x + h / 2, y + h / 2 * k1)
            if trace is not None:
                from odelab import Stage
                trace += [Stage("k1", x, y, k1), Stage("k2", x + h / 2, y + h / 2 * k1, k2)]
            return y + h * k2

    a = None
    try:
        a = SolverApp(preset=0, n=10, mode="midpoint")
        assert "Середньої точки" in [t.get_text() for t in a.radio_method.labels]
        assert len(a.frames) == 1 + 10 * 3
        a.reset()
        a.advance()
        assert [t.get_text() for t in a.ax.texts] == ["k1"]
    finally:
        if a is not None:
            plt.close(a.fig)
        unregister_solver("midpoint")
