import numpy as np
import pytest

from odelab import (CauchyProblem, EulerSolver, HeunSolver, RK4Solver, Solver, available_solvers,
                    get_solver, register_solver, variant15)
from odelab.solvers import unregister_solver


def rhs_minus_y(x, y):
    return -y


# ---------------------------------------------------------------- один крок
def test_euler_single_step():
    assert EulerSolver().step(lambda x, y: x + y, 1.0, 2.0, 0.5) == pytest.approx(2.0 + 0.5 * 3.0)


def test_heun_single_step():
    f = lambda x, y: x + y
    k1 = f(1.0, 2.0)
    k2 = f(1.5, 2.0 + 0.5 * k1)
    assert HeunSolver().step(f, 1.0, 2.0, 0.5) == pytest.approx(2.0 + 0.5 * (k1 + k2) / 2)


def test_rk4_single_step_matches_hand_computation():
    f = lambda x, y: x + y
    x, y, h = 1.0, 2.0, 0.5
    k1 = f(x, y)
    k2 = f(x + h / 2, y + h / 2 * k1)
    k3 = f(x + h / 2, y + h / 2 * k2)
    k4 = f(x + h, y + h * k3)
    assert RK4Solver().step(f, x, y, h) == pytest.approx(y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4))


def test_rk4_stage_trace_has_four_points_k1_to_k4():
    trace = []
    RK4Solver().step(lambda x, y: x + y, 0.0, 1.0, 0.2, trace)
    assert [s.label for s in trace] == ["k1", "k2", "k3", "k4"]
    assert trace[0].x == 0.0 and trace[1].x == pytest.approx(0.1) and trace[3].x == pytest.approx(0.2)


@pytest.mark.parametrize("solver, stages", [(EulerSolver(), 1), (HeunSolver(), 2), (RK4Solver(), 4)])
def test_trace_length_equals_declared_stages(solver, stages):
    trace = []
    solver.step(lambda x, y: x + y, 0.0, 1.0, 0.1, trace)
    assert len(trace) == stages == solver.stages


# ---------------------------------------------------------------- точні формули для y' = -y
def test_euler_closed_form_for_linear_problem():
    n, h = 10, 0.1
    sol = EulerSolver().solve(rhs_minus_y, 0.0, 1.0, 1.0, n)
    assert sol.y[-1] == pytest.approx((1 - h) ** n)


def test_heun_closed_form_for_linear_problem():
    n, h = 10, 0.1
    sol = HeunSolver().solve(rhs_minus_y, 0.0, 1.0, 1.0, n)
    assert sol.y[-1] == pytest.approx((1 - h + h**2 / 2) ** n)


def test_rk4_closed_form_for_linear_problem():
    n, h = 10, 0.1
    sol = RK4Solver().solve(rhs_minus_y, 0.0, 1.0, 1.0, n)
    assert sol.y[-1] == pytest.approx((1 - h + h**2 / 2 - h**3 / 6 + h**4 / 24) ** n)


# ---------------------------------------------------------------- сітка та валідація
def test_grid_and_solution_fields():
    sol = RK4Solver().solve(rhs_minus_y, 0.5, 1.0, 2.5, 8)
    assert len(sol.x) == len(sol.y) == 9
    assert sol.x[0] == 0.5 and sol.x[-1] == 2.5
    assert sol.h == pytest.approx(0.25)
    assert sol.y[0] == 1.0
    assert sol.elapsed >= 0
    assert sol.trace == []            # без trace=True стадії не зберігаються


def test_solve_with_trace_records_every_step():
    sol = RK4Solver().solve(rhs_minus_y, 0.0, 1.0, 1.0, 5, trace=True)
    assert len(sol.trace) == 5 and all(len(t) == 4 for t in sol.trace)


@pytest.mark.parametrize("n", [0, -3, 2.5])
def test_invalid_n_rejected(n):
    with pytest.raises(ValueError):
        EulerSolver().solve(rhs_minus_y, 0.0, 1.0, 1.0, n)


def test_invalid_interval_rejected():
    with pytest.raises(ValueError):
        EulerSolver().solve(rhs_minus_y, 1.0, 1.0, 1.0, 5)
    with pytest.raises(ValueError):
        CauchyProblem(rhs_minus_y, 2.0, 1.0, 1.0)


# ---------------------------------------------------------------- Strategy / реєстр
def test_builtin_methods_registered_in_order():
    assert [s.key for s in available_solvers()][:3] == ["euler", "heun", "rk4"]
    assert [s.order for s in available_solvers()][:3] == [1, 2, 4]


def test_solver_is_abstract():
    with pytest.raises(TypeError):
        Solver()  # type: ignore[abstract]


def test_unknown_method_raises():
    with pytest.raises(KeyError):
        get_solver("does-not-exist")


def test_new_method_can_be_added_without_changing_interface():
    """Новий метод = підклас Solver + @register_solver; ніщо інше не змінюється."""

    @register_solver
    class MidpointSolver(Solver):
        key, name, order, stages = "midpoint", "Середньої точки", 2, 2

        def step(self, f, x, y, h, trace=None):
            return y + h * f(x + h / 2, y + h / 2 * f(x, y))

    try:
        assert "midpoint" in [s.key for s in available_solvers()]
        problem = variant15()
        sol = problem.solve(get_solver("midpoint"), 10)
        assert problem.errors(sol).max() < 5e-3          # другий порядок: точніше за Ейлера
        assert problem.errors(sol).max() < problem.errors(problem.solve(EulerSolver(), 10)).max()
    finally:
        unregister_solver("midpoint")
    assert "midpoint" not in [s.key for s in available_solvers()]


def test_duplicate_key_with_other_class_rejected():
    class Fake(Solver):
        key, name, order, stages = "euler", "fake", 1, 1

        def step(self, f, x, y, h, trace=None):
            return y

    with pytest.raises(ValueError):
        register_solver(Fake)
    assert get_solver("euler").__class__ is EulerSolver
