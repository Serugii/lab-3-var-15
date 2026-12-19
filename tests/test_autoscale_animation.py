import math

import numpy as np
import pytest

from odelab.animation import Frame, build_frames
from odelab.autoscale import compute_limits


# ---------------------------------------------------------------- автомасштаб
def test_limits_cover_min_and_max_with_margin():
    lo, hi = compute_limits([np.array([1.0, 3.0]), np.array([-2.0, 0.0])], margin=0.1)
    assert lo == pytest.approx(-2.0 - 0.5) and hi == pytest.approx(3.0 + 0.5)


def test_limits_constant_data_not_degenerate():
    lo, hi = compute_limits([[5.0, 5.0, 5.0]])
    assert lo < 5.0 < hi
    lo, hi = compute_limits([[0.0, 0.0]])
    assert lo < 0.0 < hi


def test_limits_ignore_nan_and_inf():
    lo, hi = compute_limits([[1.0, math.nan, math.inf, -math.inf, 2.0]], margin=0.0)
    assert (lo, hi) == (1.0, 2.0)


def test_limits_empty_or_all_nonfinite_fallback():
    assert compute_limits([]) == (-1.0, 1.0)
    assert compute_limits([[math.nan]]) == (-1.0, 1.0)


def test_limits_log_scale_uses_positive_values_only():
    lo, hi = compute_limits([[0.0, 1e-6, 1e-2, -1.0]], log=True, margin=0.0)
    assert lo == pytest.approx(1e-6) and hi == pytest.approx(1e-2)
    assert compute_limits([[0.0]], log=True)[0] > 0


def test_limits_grow_with_blowup_data():
    """Стійкість: при зростанні |y| межі мають розширюватись, щоб усе лишалось видимим."""
    y = np.array([1.0, -3.0, 9.0, -27.0, 81.0, -243.0])
    for k in range(2, len(y) + 1):
        lo, hi = compute_limits([y[:k]])
        assert lo <= y[:k].min() and hi >= y[:k].max()


# ---------------------------------------------------------------- кадри
def test_frames_for_rk4():
    frames = build_frames(3, 4)
    assert len(frames) == 1 + 3 * (4 + 1)
    assert frames[0] == Frame(0, 0) and frames[-1] == Frame(3, 0)
    assert frames[1:6] == [Frame(0, 1), Frame(0, 2), Frame(0, 3), Frame(0, 4), Frame(1, 0)]


def test_frames_without_stages_for_comparison_mode():
    assert build_frames(5, 0) == [Frame(i, 0) for i in range(6)]


def test_frames_monotone_progress():
    done = [f.done for f in build_frames(7, 2)]
    assert done == sorted(done)


def test_frames_invalid_args():
    with pytest.raises(ValueError):
        build_frames(0, 4)
    with pytest.raises(ValueError):
        build_frames(5, -1)
