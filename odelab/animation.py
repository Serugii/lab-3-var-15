"""Логіка кадрів анімації (без залежності від matplotlib — легко тестується).

Для одного методу кадри такі:
    (0, 0)                     — початкова точка;
    (i, j), j = 1..S           — на кроці i з'являються проміжні точки k1..kS;
    (i+1, 0)                   — крок завершено, додано точку y_{i+1}.
Для режиму «усі методи» (порівняння) кадр — це лише крок: (i, 0).
"""
from __future__ import annotations

from typing import NamedTuple


class Frame(NamedTuple):
    done: int    # скільки кроків уже завершено (видно точки 0..done)
    stage: int   # скільки проміжних точок k_j показано для кроку з індексом ``done``


def build_frames(n: int, stages_per_step: int) -> list[Frame]:
    """Послідовність кадрів для n кроків; ``stages_per_step=0`` — без проміжних точок."""
    if n < 1:
        raise ValueError("n має бути ≥ 1")
    if stages_per_step < 0:
        raise ValueError("stages_per_step має бути ≥ 0")
    frames = [Frame(0, 0)]
    for i in range(n):
        frames.extend(Frame(i, j) for j in range(1, stages_per_step + 1))
        frames.append(Frame(i + 1, 0))
    return frames
