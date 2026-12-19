import csv

import pytest

from odelab import available_solvers, variant15
from odelab.cli import main
from odelab.io_utils import export_csv

problem = variant15()


def test_export_csv_content(tmp_path):
    solutions = [problem.solve(s, 5) for s in available_solvers()]
    path = export_csv(tmp_path / "sub" / "out.csv", problem, solutions)
    assert path.exists()
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 6
    assert list(rows[0].keys()) == ["i", "x", "y_exact", "y_euler", "abs_err_euler", "y_heun",
                                    "abs_err_heun", "y_rk4", "abs_err_rk4"]
    last = rows[-1]
    assert float(last["x"]) == 2.0
    assert float(last["y_exact"]) == pytest.approx(problem.exact(2.0))
    assert float(last["y_rk4"]) == pytest.approx(solutions[2].y[-1], abs=0, rel=1e-15)
    assert float(last["abs_err_euler"]) == pytest.approx(abs(problem.exact(2.0) - solutions[0].y[-1]))


def test_export_csv_custom_delimiter_and_no_exact(tmp_path):
    from odelab import CauchyProblem
    p = CauchyProblem.from_strings("x+y", 0, 1, 1)
    sol = p.solve(available_solvers()[0], 4)
    path = export_csv(tmp_path / "o.csv", p, [sol], delimiter=";")
    header = path.read_text(encoding="utf-8").splitlines()[0]
    assert header == "i;x;y_euler"


def test_export_rejects_mixed_grids_and_empty(tmp_path):
    s = available_solvers()[0]
    with pytest.raises(ValueError):
        export_csv(tmp_path / "a.csv", problem, [problem.solve(s, 5), problem.solve(s, 10)])
    with pytest.raises(ValueError):
        export_csv(tmp_path / "b.csv", problem, [])


def test_cli_runs_and_exports(tmp_path, capsys):
    out = tmp_path / "res.csv"
    code = main(["--n", "10", "--method", "rk4", "--csv", str(out)])
    text = capsys.readouterr().out
    assert code == 0 and out.exists()
    assert "РК4" in text and "Ейлер" not in text
    assert "n = 10" in text


def test_cli_custom_function_has_no_error_columns(tmp_path, capsys):
    out = tmp_path / "c.csv"
    code = main(["--f", "x+y", "--x0", "0", "--y0", "1", "--xend", "1", "--n", "4", "--csv", str(out)])
    assert code == 0
    assert "y_exact" not in out.read_text(encoding="utf-8").splitlines()[0]


def test_cli_reports_bad_input(capsys):
    assert main(["--f", "__import__('os')"]) == 2
    assert "Помилка" in capsys.readouterr().out
    assert main(["--n", "0"]) == 2
    assert main(["--xend", "-1"]) == 2


def test_cli_interactive(tmp_path, capsys):
    answers = iter(["x*exp(-y)", "0", "0", "2", "5", "heun", str(tmp_path / "i.csv")])
    code = main(["--interactive"], input_fn=lambda _prompt: next(answers))
    assert code == 0
    assert (tmp_path / "i.csv").exists()
    assert "Хойн" in capsys.readouterr().out
