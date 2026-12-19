"""Безпечний розбір математичних виразів, які вводить користувач.

Замість небезпечного ``eval`` вираз розбирається в AST, і дозволяються лише
числа, змінні, арифметичні операції та кілька математичних функцій.
Приклади: ``x*exp(-y)``, ``-20*y``, ``log(1 + x**2/2)``, ``x*e^(-y)``.
"""
from __future__ import annotations

import ast
import math
from typing import Callable, Sequence

FUNCTIONS: dict[str, Callable[..., float]] = {
    "exp": math.exp,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "atan": math.atan,
    "sqrt": math.sqrt,
    "log": math.log,   # натуральний логарифм
    "ln": math.log,
    "log10": math.log10,
    "abs": abs,
}
CONSTANTS: dict[str, float] = {"pi": math.pi, "e": math.e}

_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
_ALLOWED_UNARY = (ast.UAdd, ast.USub)


class ExpressionError(ValueError):
    """Вираз не можна розібрати або він містить заборонені конструкції."""


def _validate(node: ast.AST, variables: Sequence[str]) -> None:
    if isinstance(node, ast.Expression):
        _validate(node.body, variables)
    elif isinstance(node, ast.BinOp):
        if not isinstance(node.op, _ALLOWED_BINOPS):
            raise ExpressionError("Дозволені операції: + - * / ** (або ^)")
        _validate(node.left, variables)
        _validate(node.right, variables)
    elif isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, _ALLOWED_UNARY):
            raise ExpressionError("Недозволена унарна операція")
        _validate(node.operand, variables)
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ExpressionError("Дозволені лише числові константи")
    elif isinstance(node, ast.Name):
        if node.id not in variables and node.id not in CONSTANTS:
            raise ExpressionError(
                f"Невідоме ім'я '{node.id}'. Доступні змінні: {', '.join(variables)}; "
                f"константи: {', '.join(CONSTANTS)}"
            )
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS:
            raise ExpressionError(
                f"Невідома функція. Доступні: {', '.join(sorted(FUNCTIONS))}"
            )
        if node.keywords:
            raise ExpressionError("Іменовані аргументи не підтримуються")
        for arg in node.args:
            _validate(arg, variables)
    else:
        raise ExpressionError(f"Недозволена конструкція: {type(node).__name__}")


def parse_expression(text: str, variables: Sequence[str] = ("x", "y")) -> Callable[..., float]:
    """Перетворює рядок на функцію ``f(*variables) -> float``.

    Переповнення та ділення на нуль не кидають виняток, а дають ``inf``/``nan``
    (так «вибухаючий» розв'язок можна показати на графіку).
    """
    cleaned = text.strip().replace("^", "**").replace(",", ".")
    if not cleaned:
        raise ExpressionError("Порожній вираз")
    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError as exc:
        raise ExpressionError(f"Синтаксична помилка: {exc.msg}") from exc
    _validate(tree, variables)
    code = compile(tree, "<expression>", "eval")
    namespace = {"__builtins__": {}, **FUNCTIONS, **CONSTANTS}
    names = tuple(variables)

    def func(*args: float) -> float:
        if len(args) != len(names):
            raise TypeError(f"Очікується {len(names)} аргумент(ів): {names}")
        try:
            return float(eval(code, namespace, dict(zip(names, args))))  # noqa: S307
        except OverflowError:
            return math.inf
        except (ZeroDivisionError, ValueError):
            return math.nan

    func.__doc__ = f"f({', '.join(names)}) = {text.strip()}"
    return func
