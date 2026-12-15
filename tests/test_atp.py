"""Run the real ATP solver on a small RL circuit.

The tests run only when SEM finds the solver (ATP_SOLVER, or the default
Windows path). On Linux they need Wine. Without the solver, pytest skips them.
"""

import shutil

import pytest

from helpers import ROOT
from utils import atp_exec
from utils.atp_exec import CaseFailed
from utils.solver import SolverNotFound, find_solver

DATA = ROOT / "tests" / "data"


@pytest.fixture
def atp_solver():
    try:
        return find_solver()
    except SolverNotFound:
        pytest.skip("ATP solver not found (set ATP_SOLVER)")


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A project folder with spaces in its path, as '2. Scenarios'."""
    work = tmp_path / "sem project"
    (work / "2. Scenarios").mkdir(parents=True)
    monkeypatch.chdir(work)
    return work


def test_real_solver_and_csv_export(atp_solver, project):
    shutil.copyfile(DATA / "rlc.atp", project / "2. Scenarios" / "rlc.atp")

    atp_exec.atp_run("rlc.atp", atp_solver, timeout=300)

    rows = (project / "3. Archivos CSV" / "rlc.csv").read_text().splitlines()
    assert len(rows) == 3 + 21  # 3 header rows, 21 time steps
    assert not list((project / "2. Scenarios").glob("*.lis"))


def test_real_solver_error_is_detected(atp_solver, project):
    # rlc_kill.atp has a time step that is not right-adjusted ("1.E-4 ").
    # ATP stops with KILL = 97, but its exit code is 0.
    shutil.copyfile(DATA / "rlc_kill.atp", project / "2. Scenarios" / "rlc_kill.atp")

    with pytest.raises(CaseFailed, match="KILL = 97"):
        atp_exec.atp_run("rlc_kill.atp", atp_solver, timeout=300)

    assert (project / "2. Scenarios" / "rlc_kill.lis").is_file()
