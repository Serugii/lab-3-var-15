"""Чисельні методи розв'язання задачі Коші y' = f(x, y), y(x0) = y0.

Патерн Strategy
---------------
* ``Solver``  — абстрактна стратегія. Кожен метод реалізує лише ``step``
  (один крок інтегрування). Цикл по сітці (``solve``) спільний для всіх
  методів (шаблонний метод).
* ``EulerSolver``, ``HeunSolver``, ``RK4Solver`` — конкретні стратегії.
* Реєстр (``register_solver``) дозволяє додати новий метод без зміни
  інтерфейсу та без правок у GUI/скриптах: достатньо написати підклас
  ``Solver`` і позначити його декоратором ``@register_solver``.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Callable, ClassVar

import numpy as np

RightHandSide = Callable[[float, float], float]


@dataclass(frozen=True)
class Stage:
    """Проміжна оцінка нахилу k_j: нахил ``k`` обчислено в точці (x, y)."""

    label: str
    x: float
    y: float
    k: float


@dataclass
class Solution:
    """Результат роботи методу на рівномірній сітці з n кроками."""

    method_key: str
    method_name: str
    n: int
    h: float
    x: np.ndarray
    y: np.ndarray
    elapsed: float                      # секунди, один запуск
    trace: list[list[Stage]] = field(default_factory=list)  # trace[i] — стадії i-го кроку


class Solver(ABC):
    """Абстрактна стратегія чисельного методу для одного кроку."""

    key: ClassVar[str]      # короткий ідентифікатор (для реєстру/CLI)
    name: ClassVar[str]     # назва для користувача
    order: ClassVar[int]    # теоретичний порядок точності
    stages: ClassVar[int]   # кількість обчислень f на крок

    @abstractmethod
    def step(
        self,
        f: RightHandSide,
        x: float,
        y: float,
        h: float,
        trace: list[Stage] | None = None,
    ) -> float:
        """Повертає y_{i+1}. Якщо ``trace`` задано — дописує в нього стадії k_j."""

    def solve(
        self,
        f: RightHandSide,
        x0: float,
        y0: float,
        x_end: float,
        n: int,
        trace: bool = False,
    ) -> Solution:
        """Інтегрує на [x0, x_end] з n рівними кроками (спільний для всіх методів)."""
        if not isinstance(n, (int, np.integer)) or n < 1:
            raise ValueError("Кількість кроків n має бути цілим числом ≥ 1")
        if not x_end > x0:
            raise ValueError("Потрібно x_end > x0")
        n = int(n)
        h = (x_end - x0) / n
        xs = np.linspace(x0, x_end, n + 1)
        ys = np.empty(n + 1)
        ys[0] = y0
        steps_trace: list[list[Stage]] = []

        y = float(y0)
        t_start = time.perf_counter()
        if trace:
            for i in range(n):
                stages: list[Stage] = []
                y = self.step(f, float(xs[i]), y, h, stages)
                ys[i + 1] = y
                steps_trace.append(stages)
        else:
            for i in range(n):
                y = self.step(f, float(xs[i]), y, h)
                ys[i + 1] = y
        elapsed = time.perf_counter() - t_start

        return Solution(self.key, self.name, n, h, xs, ys, elapsed, steps_trace)


# --------------------------------------------------------------------------- реєстр
_REGISTRY: dict[str, type[Solver]] = {}


def register_solver(cls: type[Solver]) -> type[Solver]:
    """Декоратор: додає клас методу до реєстру за ``cls.key``."""
    if cls.key in _REGISTRY and _REGISTRY[cls.key] is not cls:
        raise ValueError(f"Метод з ключем '{cls.key}' уже зареєстровано")
    _REGISTRY[cls.key] = cls
    return cls


def unregister_solver(key: str) -> None:
    _REGISTRY.pop(key, None)


def get_solver(key: str) -> Solver:
    try:
        return _REGISTRY[key]()
    except KeyError:
        raise KeyError(f"Невідомий метод '{key}'. Доступні: {', '.join(_REGISTRY)}") from None


def available_solvers() -> list[Solver]:
    """Усі зареєстровані методи в порядку реєстрації."""
    return [cls() for cls in _REGISTRY.values()]


# --------------------------------------------------------------------------- методи
@register_solver
class EulerSolver(Solver):
    """Явний метод Ейлера: y_{i+1} = y_i + h·f(x_i, y_i). Порядок 1."""

    key = "euler"
    name = "Ейлер"
    order = 1
    stages = 1

    def step(self, f, x, y, h, trace=None):
        k1 = f(x, y)
        if trace is not None:
            trace.append(Stage("k1", x, y, k1))
        return y + h * k1


@register_solver
class HeunSolver(Solver):
    """Модифікований метод Ейлера (Хойна, «предиктор–коректор»). Порядок 2."""

    key = "heun"
    name = "Хойн"
    order = 2
    stages = 2

    def step(self, f, x, y, h, trace=None):
        k1 = f(x, y)
        y_pred = y + h * k1
        k2 = f(x + h, y_pred)
        if trace is not None:
            trace.append(Stage("k1", x, y, k1))
            trace.append(Stage("k2", x + h, y_pred, k2))
        return y + h * (k1 + k2) / 2.0


@register_solver
class RK4Solver(Solver):
    """Класичний метод Рунге–Кутта 4-го порядку."""

    key = "rk4"
    name = "РК4"
    order = 4
    stages = 4

    def step(self, f, x, y, h, trace=None):
        half = h / 2.0
        k1 = f(x, y)
        y2 = y + half * k1
        k2 = f(x + half, y2)
        y3 = y + half * k2
        k3 = f(x + half, y3)
        y4 = y + h * k3
        k4 = f(x + h, y4)
        if trace is not None:
            trace.append(Stage("k1", x, y, k1))
            trace.append(Stage("k2", x + half, y2, k2))
            trace.append(Stage("k3", x + half, y3, k3))
            trace.append(Stage("k4", x + h, y4, k4))
        return y + h * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
