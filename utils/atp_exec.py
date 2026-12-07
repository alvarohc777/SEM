# CONSTANTS
from utils.CONFIG import (
    EVENT_LIST_PATH,
    EXT,
    SCENARIOS_DIR,
    CSV_DIR,
)
from utils.solver import find_solver, solver_command, solver_env

# Access os
import subprocess
import os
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

from itertools import repeat


def atp_files_execution(solver=None):
    """Initiates parallel execution for each file

    Parameters
    ----------
    solver : path, optional
        Path of tpbig.exe. If it is not given, find_solver() finds it
        (environment variable ATP_SOLVER).
    """
    solver = find_solver() if solver is None else Path(solver)
    cores = os.cpu_count()
    with open(EVENT_LIST_PATH, "r") as f:
        filenames = [row.strip("\n") for row in f]
    t1_total = time.perf_counter()
    with concurrent.futures.ProcessPoolExecutor(max_workers=cores - 3) as executor:
        executor.map(atp_run, filenames, repeat(solver))
    t2_total = time.perf_counter()
    print(f"Tiempo de simulación total: {round(t2_total-t1_total, 3)}s\n\n")


def atp_run(filename: str, solver):
    """Executes passed .atp file.

    Parameters
    ----------
    filename : str
        Name of .atp extension file.
    solver : path
        Path of tpbig.exe.
    """

    t1 = time.perf_counter()

    pl4_filename = filename.replace(".atp", ".pl4")
    print(f"Iniciando {filename}")
    atp_file_path = Path.cwd() / SCENARIOS_DIR
    atp_file_name = atp_file_path / filename

    # The solver writes .lis, .pl4 and .dbg next to the .atp file. It also
    # writes scratch files with fixed names (dum*.bin, *.tmp) in its working
    # folder. Each case gets its own temporary working folder, so parallel
    # cases do not share these files. The folder is deleted after the case,
    # as solver.bat deleted these files.
    scratch = tempfile.mkdtemp(prefix="sem-atp-")
    try:
        apt_process = subprocess.Popen(
            solver_command(solver, atp_file_name),
            cwd=scratch,
            env=solver_env(solver),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.PIPE,
        )
        apt_process.communicate()
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    readPL4(pl4_filename)

    files_to_delete = []
    try:
        for file in EXT:
            files_to_delete.extend(atp_file_path.glob(file))

        for file in files_to_delete:
            os.remove(file)
    except:
        pass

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

        # generate pandas dataframe to store PL4's header
        dfHEAD = pd.DataFrame(columns=["TYPE", "FROM", "TO"])

        for i in range(0, nv):
            pos = 5 * 16 + i * 16
            h = struct.unpack("3x1c6s6s", pl4[pos : pos + 16])
            # dfHEAD = dfHEAD.append(
            #     {"TYPE": int(h[0]), "FROM": h[1], "TO": h[2]}, ignore_index=True
            # )
            df_new_row = pd.DataFrame(
                {"TYPE": [int(h[0])], "FROM": [h[1]], "TO": [h[2]]}
            )
            dfHEAD = pd.concat([dfHEAD, df_new_row])

            dfHEAD["TYPE"] = dfHEAD["TYPE"].apply(lambda x: "V-node" if x == 4 else x)
            dfHEAD["TYPE"] = dfHEAD["TYPE"].apply(lambda x: "E-bran" if x == 7 else x)
            dfHEAD["TYPE"] = dfHEAD["TYPE"].apply(lambda x: "V-bran" if x == 8 else x)
            dfHEAD["TYPE"] = dfHEAD["TYPE"].apply(lambda x: "I-bran" if x == 9 else x)
        # print(dfHEAD)
        # print(dfHEAD.type)
        data = np.memmap(
            f,
            dtype=np.float32,
            mode="r",
            shape=(step, nv + 1),
            offset=5 * 16 + nv * 16,
        )
        archivopl4 = pl4file

        # ------------ CONVERT DATA TO CSV--------------#
        header_1 = dfHEAD.iloc[:, 0].to_list()
        header_2 = dfHEAD.iloc[:, 1].to_list()
        header_3 = dfHEAD.iloc[:, 2].to_list()

        header_1.insert(0, "time".ljust(6))
        header_2.insert(0, "".ljust(6))
        header_3.insert(0, "".ljust(6))

        header = pd.MultiIndex.from_arrays([header_1, header_2, header_3])
        data = pd.DataFrame(data, columns=header)

        csv_path = Path.cwd() / CSV_DIR
        csv_path.mkdir(parents=True, exist_ok=True)

        csv_name = csv_path / f"{archivopl4[:-4]}.csv"
        data.to_csv(csv_name, sep=";", index=False)
