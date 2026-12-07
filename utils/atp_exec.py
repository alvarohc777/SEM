# CONSTANTS
from utils.CONFIG import (
    ATP_ENCODING,
    ATP_TIMEOUT,
    EVENT_LIST_PATH,
    EXT,
    SCENARIOS_DIR,
    CSV_DIR,
    WORKERS,
)
from utils.solver import find_solver, solver_command, solver_env

# Access os
import subprocess
import os
import re
import shutil
import tempfile
from pathlib import Path

# Multiprocessing
import concurrent.futures

# Numpy stack
import pandas as pd
import numpy as np

# Measure performance
import time

# For readpl4 function
import struct
import mmap

# ATP writes "KILL = <code>." in the .lis file when it stops on an error.
KILL_PATTERN = re.compile(r"^\s*KILL\s*=\s*(\d+)", re.MULTILINE)


# Variable types in the PL4 header. Other types stay as numbers.
PL4_TYPES = {4: "V-node", 7: "E-bran", 8: "V-bran", 9: "I-bran"}


class CaseFailed(RuntimeError):
    """ATP did not simulate a case."""


def default_workers(cores=None) -> int:
    """Cases that run at the same time: leave 3 cores free, use at least 1."""
    cores = os.cpu_count() if cores is None else cores
    return max(1, (cores or 1) - 3)


def atp_files_execution(solver=None, workers=WORKERS, timeout=ATP_TIMEOUT) -> dict:
    """Initiates parallel execution for each file

    Parameters
    ----------
    solver : path, optional
        Path of tpbig.exe. If it is not given, find_solver() finds it
        (environment variable ATP_SOLVER).
    workers : int, optional
        Cases that run at the same time. None: default_workers().
    timeout : float, optional
        Maximum time for one case, in seconds. None: no limit.

    Returns
    -------
    dict
        Cases with an error: file name -> error message. Empty if all cases ran.
    """
    solver = find_solver() if solver is None else Path(solver)
    workers = default_workers() if workers is None else workers
    with open(EVENT_LIST_PATH, "r") as f:
        filenames = [row.strip() for row in f if row.strip()]
    # The environment of the solver comes from this process. With the
    # "forkserver" start method (default on Linux from Python 3.14), the
    # workers do not see later changes to os.environ.
    env = solver_env(solver)
    failures = {}
    t1_total = time.perf_counter()
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(atp_run, filename, solver, timeout, env): filename
            for filename in filenames
        }
        for future in concurrent.futures.as_completed(futures):
            filename = futures[future]
            try:
                future.result()
            except Exception as error:
                message = str(error)
                if not isinstance(error, CaseFailed):
                    message = f"{type(error).__name__}: {message}"
                failures[filename] = message
                print(f"ERROR en {filename}: {message}")
    t2_total = time.perf_counter()
    print(f"Tiempo de simulación total: {round(t2_total-t1_total, 3)}s")
    print(
        f"Casos: {len(filenames)}, sin errores: {len(filenames) - len(failures)}, "
        f"con errores: {len(failures)}\n\n"
    )
    return failures


def check_case(atp_file: Path):
    """Raise CaseFailed if ATP did not simulate the case.

    The exit code of ATP is 0 also after a fatal error. So SEM reads the
    .lis file and checks that the .pl4 file has data.
    """
    lis = atp_file.with_suffix(".lis")
    pl4 = atp_file.with_suffix(".pl4")
    if not lis.is_file():
        raise CaseFailed(f"ATP wrote no {lis.name} file. The solver did not start.")
    match = KILL_PATTERN.search(lis.read_text(encoding="latin-1"))
    if match:
        raise CaseFailed(f"ATP stopped with KILL = {match.group(1)}. See {lis}")
    if not pl4.is_file() or pl4.stat().st_size == 0:
        raise CaseFailed(f"ATP wrote no results ({pl4.name}). See {lis}")


def atp_run(filename: str, solver, timeout=ATP_TIMEOUT, env=None):
    """Executes passed .atp file.

    Parameters
    ----------
    filename : str
        Name of .atp extension file.
    solver : path
        Path of tpbig.exe.
    timeout : float, optional
        Maximum time for the case, in seconds. None: no limit.
    env : dict, optional
        Environment of the solver. None: solver_env(solver).

    Raises
    ------
    CaseFailed
        ATP did not simulate the case. The .lis file stays.
    """

    t1 = time.perf_counter()

    print(f"Iniciando {filename}")
    atp_file_path = Path.cwd() / SCENARIOS_DIR
    atp_file_name = atp_file_path / filename
    pl4_filename = atp_file_name.with_suffix(".pl4").name

    # Results of an earlier run must not hide an error of this run.
    for suffix in (".pl4", *EXT):
        atp_file_name.with_suffix(suffix).unlink(missing_ok=True)

    # The solver writes .lis, .pl4 and .dbg next to the .atp file. It also
    # writes scratch files with fixed names (dum*.bin, *.tmp) in its working
    # folder. Each case gets its own temporary working folder, so parallel
    # cases do not share these files. The folder is deleted after the case,
    # as solver.bat deleted these files.
    scratch = tempfile.mkdtemp(prefix="sem-atp-")
    try:
        # The console output goes to a file. With Wine, a pipe adds about
        # 2 s to each case, because wineserver keeps the pipe open.
        with open(Path(scratch) / "solver.out", "wb") as console:
            subprocess.run(
                solver_command(solver, atp_file_name),
                cwd=scratch,
                env=solver_env(solver) if env is None else env,
                stdin=subprocess.DEVNULL,
                stdout=console,
                stderr=subprocess.STDOUT,
                timeout=timeout,
            )
    except subprocess.TimeoutExpired:
        raise CaseFailed(f"ATP did not finish in {timeout} s.") from None
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    check_case(atp_file_name)
    readPL4(pl4_filename)

    # Delete only the files of this case. Other cases can still be running.
    for suffix in EXT:
        atp_file_name.with_suffix(suffix).unlink(missing_ok=True)

    t2 = time.perf_counter()
    print(f"Terminó {filename} en {round(t2-t1, 3)}(s)")


def readPL4(pl4file: str):
    """This function extracts signals from a PL4 file and saves
    it as a CSV file. Function found at: https://github.com/ldemattos/readPL4.
    'Describe and read ATP's (Alternative Transients Program) PL4 binary data file format by means of reverse engineering.'

    Parameters
    ----------
    pl4file : str
        Name of .pl4 file
    """
    miscData = {"deltat": 0.0, "nvar": 0, "pl4size": 0, "steps": 0, "tmax": 0.0}

    with open(SCENARIOS_DIR / pl4file, "rb") as f:
        pl4 = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)

        # Read DELTAT
        miscData["deltat"] = struct.unpack("<f", pl4[40:44])[0]
        DT = miscData["deltat"]

        # Read number of vars
        miscData["nvar"] = struct.unpack("<L", pl4[48:52])[0] / 2
        nv = int(miscData["nvar"])

        # Read PL4 disk size
        miscData["pl4size"] = struct.unpack("<L", pl4[56:60])[0] - 1

        # Compute the number of simulation miscData['steps'] from the PL4's file size
        miscData["steps"] = (miscData["pl4size"] - 5 * 16 - miscData["nvar"] * 16) / (
            (miscData["nvar"] + 1) * 4
        )
        step = int(miscData["steps"])

        miscData["tmax"] = (miscData["steps"] - 1) * miscData["deltat"]

        # PL4 header: type, first node and second node of each variable.
        # The node names are bytes: decode them, so that the CSV has R01A
        # and not b'R01A  '.
        types, from_nodes, to_nodes = ["time"], [""], [""]
        for i in range(0, nv):
            pos = 5 * 16 + i * 16
            h = struct.unpack("3x1c6s6s", pl4[pos : pos + 16])
            var_type = int(h[0])
            types.append(PL4_TYPES.get(var_type, str(var_type)))
            from_nodes.append(h[1].decode(ATP_ENCODING).strip())
            to_nodes.append(h[2].decode(ATP_ENCODING).strip())
        data = np.memmap(
            f,
            dtype=np.float32,
            mode="r",
            shape=(step, nv + 1),
            offset=5 * 16 + nv * 16,
        )
        archivopl4 = pl4file

        # ------------ CONVERT DATA TO CSV--------------#
        header = pd.MultiIndex.from_arrays([types, from_nodes, to_nodes])
        data = pd.DataFrame(data, columns=header)

        csv_path = Path.cwd() / CSV_DIR
        csv_path.mkdir(parents=True, exist_ok=True)

        csv_name = csv_path / f"{archivopl4[:-4]}.csv"
        data.to_csv(csv_name, sep=";", index=False)
