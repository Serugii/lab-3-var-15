import numpy as np
import pytest

from odelab import EulerSolver, HeunSolver, RK4Solver, stability_problem
from odelab.analysis import euler_amplification

p = stability_problem()
LAMBDA = -20.0


def euler(n):
    return p.solve(EulerSolver(), n)


def test_problem_definition():
    assert (p.x0, p.y0, p.x_end) == (0.0, 1.0, 1.0)
    assert p.exact(0.5) == pytest.approx(np.exp(-10))


def test_n5_blows_up_with_alternating_sign():
    """h = 0.2: |1 + λh| = 3 > 1 → y_i = (−3)^i."""
    y = euler(5).y
    assert euler_amplification(LAMBDA, 0.2) == pytest.approx(-3.0)
    assert y == pytest.approx([(-3.0) ** i for i in range(6)])
    assert abs(y[-1]) > 200 and np.all(np.sign(y[1:]) == [-1, 1, -1, 1, -1])


def test_n10_oscillates_without_decay():
    """h = 0.1: 1 + λh = −1 → y_i = (−1)^i (межа стійкості)."""
    y = euler(10).y
    assert y == pytest.approx([(-1.0) ** i for i in range(11)])
    assert np.all(np.abs(y) == pytest.approx(1.0))


def test_n20_is_stable_and_does_not_oscillate():
    """h = 0.05: 1 + λh = 0 → після першого кроку розв'язок 0, без коливань і росту."""
    y = euler(20).y
    assert y[0] == 1.0
    assert np.all(np.abs(y[1:]) < 1e-12)


def test_amplitude_ordering_matches_stability_theory():
    amp = {n: np.max(np.abs(euler(n).y)) for n in (5, 10, 20)}
    assert amp[5] > amp[10] >= amp[20]
    assert amp[5] > 200 and amp[10] == pytest.approx(1.0) and amp[20] == pytest.approx(1.0)  # y0 = 1


@pytest.mark.parametrize("n, stable", [(5, False), (9, False), (11, True), (40, True)])
def test_stability_threshold_h_below_0_1(n, stable):
    """Область стійкості Ейлера для λ = −20: |1 + λh| < 1 ⇔ h < 0.1 (тобто n > 10)."""
    q = euler_amplification(LAMBDA, 1.0 / n)
    assert (abs(q) < 1) == stable
    last = abs(euler(n).y[-1])
    assert (last < 1.0) == stable             # стійко — загасає, нестійко — зростає


def test_n40_decays_monotonically():
    y = euler(40).y            # h = 0.025 → множник 0.5
    assert y == pytest.approx([0.5**i for i in range(41)])


def test_rk4_is_stable_where_euler_blows_up():
    """Для порівняння: РК4 при n = 10 (h = 0.1, hλ = −2) загасає."""
    y = p.solve(RK4Solver(), 10).y
    assert np.all(np.abs(y) <= 1.0) and abs(y[-1]) < 1e-3


def test_heun_neutrally_stable_at_h_0_1():
    """R(z) = 1 + z + z²/2 = 1 при z = −2 → Хойн при n = 10 тримає y ≡ 1."""
    y = p.solve(HeunSolver(), 10).y
    assert y == pytest.approx(np.ones(11))
