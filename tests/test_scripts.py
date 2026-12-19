"""Смоук-тести скриптів: вони мають відпрацювати та створити очікувані файли."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(script, *args):
    return subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT, timeout=120,
                          env={"MPLBACKEND": "Agg", "PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT)})


def test_make_plots_creates_six_plots_and_overview(tmp_path):
    r = run("make_plots.py", "--outdir", tmp_path)
    assert r.returncode == 0, r.stderr
    names = {p.name for p in tmp_path.glob("*.png")}
    expected = {f"{kind}_n{n}.png" for kind in ("solutions", "errors") for n in (5, 10, 20)}
    assert expected | {"overview.png"} == names
    assert all((tmp_path / n).stat().st_size > 5_000 for n in names)


def test_run_tables_outputs_tables_and_csv(tmp_path):
    r = run("run_tables.py", "--outdir", tmp_path, "--repeats", 3)
    assert r.returncode == 0, r.stderr
    md = (tmp_path / "tables.md").read_text(encoding="utf-8")
    assert "Ейлер" in md and "Хойн" in md and "РК4" in md and "5→10" in md and "10→20" in md
    assert len((tmp_path / "error_table.csv").read_text().splitlines()) == 1 + 9


def test_stability_script(tmp_path):
    r = run("stability_test.py", "--outdir", tmp_path)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "stability.png").stat().st_size > 5_000
    assert "-3" in r.stdout and "-1" in r.stdout
