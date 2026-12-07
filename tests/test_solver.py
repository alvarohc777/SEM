"""Unit tests for utils/solver.py. They do not need ATP or Wine."""

import os

import pytest

from utils import solver
from utils.solver import SolverNotFound


@pytest.fixture
def fake_exe(tmp_path):
    path = tmp_path / "ATP folder" / "tpbig.exe"
    path.parent.mkdir()
    path.write_bytes(b"")
    return path


def test_find_solver_uses_atp_solver(fake_exe):
    assert solver.find_solver({"ATP_SOLVER": str(fake_exe)}) == fake_exe


def test_find_solver_accepts_quotes(fake_exe):
    assert solver.find_solver({"ATP_SOLVER": f'"{fake_exe}"'}) == fake_exe


def test_find_solver_rejects_missing_file(tmp_path):
    missing = tmp_path / "tpbig.exe"
    with pytest.raises(SolverNotFound, match="does not exist"):
        solver.find_solver({"ATP_SOLVER": str(missing)})


def test_find_solver_without_variable_outside_windows():
    with pytest.raises(SolverNotFound, match="ATP_SOLVER"):
        solver.find_solver({}, platform="posix")


def test_wine_only_for_exe_outside_windows(fake_exe):
    assert solver.uses_wine(fake_exe, platform="posix")
    assert not solver.uses_wine(fake_exe, platform="nt")
    assert not solver.uses_wine(fake_exe.with_suffix(""), platform="posix")


def test_command_on_windows(fake_exe):
    command = solver.solver_command(fake_exe, "case 1.atp", {}, platform="nt")
    assert command == [str(fake_exe), "both", "case 1.atp", "s", "-r"]


def test_command_with_wine(fake_exe):
    command = solver.solver_command(fake_exe, "case.atp", {}, platform="posix")
    assert command == ["wine", str(fake_exe), "both", "case.atp", "s", "-r"]
    command = solver.solver_command(fake_exe, "case.atp", {"ATP_WINE": "wine64"}, platform="posix")
    assert command[0] == "wine64"


@pytest.mark.skipif(os.name == "nt", reason="Wine paths exist only outside Windows")
def test_gnudir_with_wine(fake_exe):
    env = solver.solver_env(fake_exe, {"PATH": "/usr/bin"}, platform="posix")
    folder = str(fake_exe.parent.resolve())
    assert env["GNUDIR"] == "Z:" + folder.replace("/", "\\") + "\\"
    assert env["WINEDEBUG"] == "-all"
    assert env["PATH"] == "/usr/bin"


@pytest.mark.skipif(os.name != "nt", reason="Windows paths")
def test_gnudir_on_windows(fake_exe):
    env = solver.solver_env(fake_exe, {})
    assert env["GNUDIR"] == str(fake_exe.parent.resolve()) + "\\"
    assert "WINEDEBUG" not in env


def test_user_winedebug_is_kept(fake_exe):
    env = solver.solver_env(fake_exe, {"WINEDEBUG": "+err"}, platform="posix")
    assert env["WINEDEBUG"] == "+err"
