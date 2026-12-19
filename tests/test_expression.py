import math

import pytest

from odelab.expression import ExpressionError, parse_expression


def test_variant_rhs():
    f = parse_expression("x*exp(-y)")
    assert f(2.0, 0.0) == pytest.approx(2.0)
    assert f(1.0, 1.0) == pytest.approx(math.exp(-1))


def test_caret_and_constants():
    f = parse_expression("x*e^(-y) + pi")
    assert f(1.0, 0.0) == pytest.approx(1.0 + math.pi)


def test_single_variable():
    exact = parse_expression("log(1 + x**2/2)", ("x",))
    assert exact(2.0) == pytest.approx(math.log(3.0))


def test_decimal_comma_accepted():
    assert parse_expression("0,5*y")(0.0, 4.0) == pytest.approx(2.0)


@pytest.mark.parametrize("bad", [
    "__import__('os').system('echo hi')",
    "x.real",
    "(lambda: 1)()",
    "open('f')",
    "[1, 2]",
    "x if y else 1",
    "z + 1",           # невідома змінна
    "foo(x)",          # невідома функція
    "'a' * 3",
    "x % 2",
    "",
    "x +",
])
def test_rejects_unsafe_or_invalid(bad):
    with pytest.raises(ExpressionError):
        parse_expression(bad)


def test_overflow_and_division_do_not_raise():
    assert parse_expression("exp(y)")(0.0, 1000.0) == math.inf
    assert math.isnan(parse_expression("1/y")(0.0, 0.0))
    assert math.isnan(parse_expression("log(y)")(0.0, -1.0))
