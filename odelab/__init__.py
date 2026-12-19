"""ЛР №3: чисельні методи для задачі Коші (Ейлер, Хойн, РК4)."""
from .expression import ExpressionError, parse_expression
from .problem import CauchyProblem, stability_problem, variant15
from .solvers import (
    EulerSolver,
    HeunSolver,
    RK4Solver,
    Solution,
    Solver,
    Stage,
    available_solvers,
    get_solver,
    register_solver,
)

__all__ = [
    "CauchyProblem", "EulerSolver", "ExpressionError", "HeunSolver", "RK4Solver",
    "Solution", "Solver", "Stage", "available_solvers", "get_solver",
    "parse_expression", "register_solver", "stability_problem", "variant15",
]
