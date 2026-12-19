"""Автомасштабування осей за min/max значень даних."""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np


def compute_limits(
    arrays: Iterable[np.ndarray | list[float]],
    margin: float = 0.08,
    log: bool = False,
) -> tuple[float, float]:
    """Повертає (lo, hi) для осі за min/max усіх скінченних значень у ``arrays``.

    * nan/inf ігноруються (щоб «вибухаючий» розв'язок не ламав масштаб);
    * якщо всі значення однакові, межі розширюються, щоб діапазон не був нульовим;
    * для ``log=True`` враховуються лише додатні значення, відступ — у логарифмах.
    """
    chunks = [np.asarray(a, dtype=float).ravel() for a in arrays]
    values = np.concatenate(chunks) if chunks else np.array([])
    values = values[np.isfinite(values)]
    if log:
        values = values[values > 0]
    if values.size == 0:
        return (1e-12, 1.0) if log else (-1.0, 1.0)

    lo, hi = float(values.min()), float(values.max())
    if log:
        llo, lhi = math.log10(lo), math.log10(hi)
        pad = (lhi - llo) * margin if lhi > llo else 0.5
        return 10 ** (llo - pad), 10 ** (lhi + pad)
    if hi == lo:
        pad = abs(lo) * 0.1 if lo != 0 else 1.0
        return lo - pad, hi + pad
    pad = (hi - lo) * margin
    return lo - pad, hi + pad
