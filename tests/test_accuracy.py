"""Перевірка точності та порядку збіжності. scipy використовується ЛИШЕ тут, як еталон."""
import math

import numpy as np
import pytest

from odelab import EulerSolver, HeunSolver, RK4Solver, Solver, variant15
from odelab.analysis import compute_error_table, compute_order_ratios, observed_order

problem = variant15()


# ---------------------------------------------------------------- точний розв'язок варіанта 15
def test_exact_solution_satisfies_initial_condition():
    assert problem.exact(0.0) == 0.0


@pytest.mark.parametrize("x", [0.0, 0.3, 0.9, 1.0, 1.7, 2.0])
def test_exact_solution_satisfies_ode_by_substitution(x):
    """y = ln(1 + x²/2):  y' = x/(1 + x²/2)  і  x·e^(−y) = x/(1 + x²/2)."""
    y = problem.exact(x)
    y_prime_analytic = x / (1 + x**2 / 2)
    assert problem.f(x, y) == pytest.approx(y_prime_analytic, rel=1e-12, abs=1e-15)
    eps = 1e-6                       # і незалежна перевірка скінченною різницею
    fd = (problem.exact(x + eps) - problem.exact(x - eps)) / (2 * eps)
    assert fd == pytest.approx(problem.f(x, y), abs=1e-8)


# ---------------------------------------------------------------- порівняння зі scipy
def test_scipy_reference_agrees_with_exact_solution():
    solve_ivp = pytest.importorskip("scipy.integrate").solve_ivp
    xs = np.linspace(0, 2, 21)
    ref = solve_ivp(lambda x, y: [problem.f(x, y[0])], (0, 2), [0.0], method="DOP853",
                    t_eval=xs, rtol=1e-13, atol=1e-14)
    assert np.max(np.abs(ref.y[0] - problem.exact_values(xs))) < 1e-10


def test_our_rk4_matches_scipy_on_fine_grid():
    solve_ivp = pytest.importorskip("scipy.integrate").solve_ivp
    sol = problem.solve(RK4Solver(), 1000)
    ref = solve_ivp(lambda x, y: [problem.f(x, y[0])], (0, 2), [0.0], method="DOP853",
                    t_eval=sol.x, rtol=1e-13, atol=1e-14)
    assert np.max(np.abs(ref.y[0] - sol.y)) < 1e-10


@pytest.mark.parametrize("solver", [EulerSolver(), HeunSolver(), RK4Solver()])
def test_methods_agree_with_scipy_on_other_problem(solver):
    """Інша задача (y' = sin(x) − y/2), щоб не підганяти все під варіант."""
    solve_ivp = pytest.importorskip("scipy.integrate").solve_ivp
    f = lambda x, y: math.sin(x) - y / 2
    n = 2000
    sol = solver.solve(f, 0.0, 1.0, 3.0, n)
    ref = solve_ivp(lambda x, y: [f(x, y[0])], (0, 3), [1.0], method="DOP853",
                    t_eval=sol.x, rtol=1e-13, atol=1e-14)
    tol = {1: 5e-3, 2: 5e-6, 4: 1e-10}[solver.order]
    assert np.max(np.abs(ref.y[0] - sol.y)) < tol


# ---------------------------------------------------------------- порядок точності
def ratio(solver: Solver, n: int) -> float:
    e1 = problem.errors(problem.solve(solver, n)).max()
    e2 = problem.errors(problem.solve(solver, 2 * n)).max()
    return e1 / e2


def test_rk4_order_of_accuracy_on_lab_grid():
    """Обов'язковий тест ЛР: e(h)/e(h/2) для РК4 на n = 5→10→20 має бути близьким до 16."""
    r1, r2 = ratio(RK4Solver(), 5), ratio(RK4Solver(), 10)
    assert 14.0 < r1 < 20.0, f"5→10: {r1:.2f}"
    assert 14.0 < r2 < 20.0, f"10→20: {r2:.2f}"


def test_rk4_order_tightly_converges_to_16():
    assert ratio(RK4Solver(), 100) == pytest.approx(16.0, abs=0.5)
    assert observed_order(problem, RK4Solver(), 100) == pytest.approx(4.0, abs=0.05)


def test_euler_order_is_one():
    assert 1.8 < ratio(EulerSolver(), 5) < 2.3
    assert 1.8 < ratio(EulerSolver(), 10) < 2.3
    assert ratio(EulerSolver(), 100) == pytest.approx(2.0, abs=0.05)


def test_heun_order_is_two():
    """На грубій сітці n=5 Хойн ще не в асимптотичному режимі (максимум похибки зсувається),
    тому строгі межі перевіряємо при більших n, а на сітці ЛР — широкий діапазон."""
    assert 3.0 < ratio(HeunSolver(), 10) < 5.5
    assert ratio(HeunSolver(), 100) == pytest.approx(4.0, abs=0.1)
    assert observed_order(problem, HeunSolver(), 100) == pytest.approx(2.0, abs=0.05)


def test_higher_order_gives_smaller_error_on_every_lab_grid():
    rows = compute_error_table(problem, (5, 10, 20), repeats=1)
    err = {(r.method_key, r.n): r.max_error for r in rows}
    for n in (5, 10, 20):
        assert err[("rk4", n)] < err[("heun", n)] < err[("euler", n)]


def test_error_table_and_ratios_structure():
    rows = compute_error_table(problem, (5, 10, 20), repeats=2)
    assert len(rows) == 9
    assert all(r.max_error >= r.end_error >= 0 and r.time_us > 0 for r in rows)
    orders = compute_order_ratios(rows)
    assert [(o.method_key, o.n_from, o.n_to) for o in orders] == [
        (k, a, b) for k in ("euler", "heun", "rk4") for a, b in ((5, 10), (10, 20))
    ]
    assert {o.method_key: o.expected for o in orders} == {"euler": 2.0, "heun": 4.0, "rk4": 16.0}


# ---------------------------------------------------------------- тест має ловити помилку в РК4
class BrokenRK4(Solver):
    """РК4 з типовою помилкою: у k2 та k3 використано h замість h/2."""

    key, name, order, stages = "rk4_broken", "РК4 (з помилкою)", 4, 4

    def step(self, f, x, y, h, trace=None):
        k1 = f(x, y)
        k2 = f(x + h / 2, y + h * k1)          # ПОМИЛКА: має бути h/2
        k3 = f(x + h / 2, y + h * k2)          # ПОМИЛКА: має бути h/2
        k4 = f(x + h, y + h * k3)
        return y + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6


class WrongCoefficientsRK4(Solver):
    """РК4 із хибними вагами (1,1,1,1)/4 замість (1,2,2,1)/6."""

    key, name, order, stages = "rk4_weights", "РК4 (хибні коефіцієнти)", 4, 4

    def step(self, f, x, y, h, trace=None):
        k1 = f(x, y)
        k2 = f(x + h / 2, y + h / 2 * k1)
        k3 = f(x + h / 2, y + h / 2 * k2)
        k4 = f(x + h, y + h * k3)
        return y + h * (k1 + k2 + k3 + k4) / 4


@pytest.mark.parametrize("broken", [BrokenRK4(), WrongCoefficientsRK4()])
def test_order_test_detects_broken_rk4(broken):
    p = observed_order(problem, broken, 40)
    assert abs(p - 4.0) > 1.0, f"тест порядку мав би виявити помилку, але p = {p:.2f}"
    assert not (14.0 < ratio(broken, 10) < 20.0)
