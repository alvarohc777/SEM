"""Run main.py from start to end with a fake solver.

The fake solver copies tests/data/rlc.pl4 next to each .atp file, as ATP
writes its .pl4 file. So the test checks the folders, the command, the
parallel run and the CSV export on Windows and Linux without ATP.

Two environment variables make the fake solver fail for the cases whose
name contains their value: FAKE_ATP_KILL writes a .lis file with a KILL
code and no .pl4 file (as ATP does), FAKE_ATP_HANG waits 10 s.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

import main
from utils import atp_exec
from utils.atp_exec import CaseFailed
from helpers import DEFAULT_MODEL, MODELS_DIR, ROOT

DATA = ROOT / "tests" / "data"

FAKE_SOLVER = '''
import os, shutil, sys, time
from pathlib import Path

mode, atp, *rest = sys.argv[1:]
assert mode == "both" and rest == ["s", "-r"], sys.argv
assert os.environ["GNUDIR"].endswith("\\\\"), os.environ["GNUDIR"]
atp = Path(atp)
Path("dum1.bin").write_bytes(b"scratch file in the working folder")
if os.environ.get("FAKE_ATP_HANG", "?") in atp.name:
    time.sleep(10)
if os.environ.get("FAKE_ATP_KILL", "?") in atp.name:
    atp.with_suffix(".lis").write_text("You lose, fella.\\nKILL = 97.   Fake error.\\n")
    sys.exit(0)
shutil.copyfile({pl4!r}, atp.with_suffix(".pl4"))
atp.with_suffix(".lis").write_text("fake listing\\n")
'''

# utils/inputs.py: 11 fault types x 2 buses x 1 fault resistance.
EXPECTED_CASES = 22


def make_fake_solver(folder: Path) -> Path:
    script = folder / "fake_tpbig.py"
    script.write_text(FAKE_SOLVER.format(pl4=str(DATA / "rlc.pl4")))
    if os.name == "nt":
        solver = folder / "fake_tpbig.cmd"
        solver.write_text(f'@"{sys.executable}" "{script}" %*\n')
    else:
        solver = folder / "fake_tpbig"
        solver.write_text(f"#!/bin/sh\nexec '{sys.executable}' '{script}' \"$@\"\n")
        solver.chmod(0o755)
    return solver


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A SEM project folder with the reference model and its own temp folder."""
    work = tmp_path / "sem project"
    (work / MODELS_DIR.name).mkdir(parents=True)
    shutil.copyfile(MODELS_DIR / DEFAULT_MODEL, work / MODELS_DIR.name / DEFAULT_MODEL)
    temp = tmp_path / "temp"
    temp.mkdir()
    for name in ("TMP", "TEMP", "TMPDIR"):
        monkeypatch.setenv(name, str(temp))
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    # Two workers or more, also on small machines (cpu_count() - 3).
    monkeypatch.setattr(os, "cpu_count", lambda: 5)
    monkeypatch.chdir(work)
    return work


def test_main_runs_all_cases(project, tmp_path, monkeypatch):
    monkeypatch.setenv("ATP_SOLVER", str(make_fake_solver(tmp_path)))

    main.main()

    atp_files = sorted((project / "2. Scenarios").glob("*.atp"))
    csv_files = sorted((project / "3. Archivos CSV").glob("*.csv"))
    assert len(atp_files) == EXPECTED_CASES
    assert [p.stem for p in csv_files] == [p.stem for p in atp_files]
    for csv in csv_files:
        rows = csv.read_text().splitlines()
        assert len(rows) == 3 + 21, csv.name  # 3 header rows, 21 time steps
    # .lis and .dbg files are deleted, scratch files stay in the temp folder.
    assert not list((project / "2. Scenarios").glob("*.lis"))
    assert not list(project.rglob("dum*.bin"))
    assert not list((tmp_path / "temp").glob("sem-atp-*"))


def test_failed_cases_are_reported(project, tmp_path, monkeypatch):
    monkeypatch.setenv("ATP_SOLVER", str(make_fake_solver(tmp_path)))
    monkeypatch.setenv("FAKE_ATP_KILL", "Fault03_")

    with pytest.raises(SystemExit) as error:
        main.main()

    assert "2 cases had errors" in str(error.value)
    scenarios = project / "2. Scenarios"
    csv_files = list((project / "3. Archivos CSV").glob("*.csv"))
    assert len(csv_files) == EXPECTED_CASES - 2
    # SEM keeps the .lis files of the failed cases only.
    kept = sorted(p.name for p in scenarios.glob("*.lis"))
    assert len(kept) == 2 and all(name.startswith("Fault03_") for name in kept)


def test_case_timeout(project, tmp_path, monkeypatch):
    solver = make_fake_solver(tmp_path)
    monkeypatch.setenv("FAKE_ATP_HANG", "slow")
    (project / "2. Scenarios").mkdir()
    (project / "2. Scenarios" / "slow.atp").write_text("BEGIN NEW DATA CASE\n")

    with pytest.raises(CaseFailed, match="did not finish in 1 s"):
        atp_exec.atp_run("slow.atp", solver, timeout=1)


@pytest.mark.parametrize("cores, workers", [(0, 1), (1, 1), (3, 1), (4, 1), (8, 5)])
def test_default_workers(cores, workers):
    assert atp_exec.default_workers(cores) == workers


def test_main_without_solver_keeps_atp_files(project, tmp_path, monkeypatch):
    monkeypatch.setenv("ATP_SOLVER", str(tmp_path / "missing" / "tpbig.exe"))

    with pytest.raises(SystemExit) as error:
        main.main()

    assert "ATP_SOLVER" in str(error.value)
    assert len(list((project / "2. Scenarios").glob("*.atp"))) == EXPECTED_CASES
