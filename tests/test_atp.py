"""Run the real ATP solver on a small RL circuit.

The test runs only when SEM finds the solver (ATP_SOLVER, or the default
Windows path). On Linux it needs Wine. Without the solver, pytest skips it.
"""

import shutil
import subprocess

import pytest

from helpers import ROOT
from utils import atp_exec
from utils.solver import SolverNotFound, find_solver, solver_command, solver_env


@pytest.fixture
def atp_solver():
    try:
        return find_solver()
    except SolverNotFound:
        pytest.skip("ATP solver not found (set ATP_SOLVER)")


def test_real_solver_and_csv_export(atp_solver, tmp_path, monkeypatch):
    project = tmp_path / "sem project"
    scenarios = project / "2. Scenarios"
    scratch = tmp_path / "scratch"
    scenarios.mkdir(parents=True)
    scratch.mkdir()
    atp_file = scenarios / "rlc.atp"
    shutil.copyfile(ROOT / "tests" / "data" / "rlc.atp", atp_file)

    result = subprocess.run(
        solver_command(atp_solver, atp_file),
        cwd=scratch,
        env=solver_env(atp_solver),
        capture_output=True,
        stdin=subprocess.DEVNULL,
        timeout=300,
    )

    listing = atp_file.with_suffix(".lis").read_text(encoding="latin-1")
    assert "KILL" not in listing, listing[-2000:]
    assert atp_file.with_suffix(".pl4").stat().st_size > 0, result.stdout[-2000:]

    monkeypatch.chdir(project)
    atp_exec.readPL4("rlc.pl4")
    rows = (project / "3. Archivos CSV" / "rlc.csv").read_text().splitlines()
    assert len(rows) == 3 + 21  # 3 header rows, 21 time steps
