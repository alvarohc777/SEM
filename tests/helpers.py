"""Build scenario files in memory, in the same order that main.py uses.

The functions here repeat the steps of main.py without the folders and
without ATP. The tests compare their output with reference hashes, so a
change in the generated .atp files is visible in a pull request.
"""

import hashlib
import random
from pathlib import Path

import numpy as np

from utils import faults, loads, phase_angle, simulation_settings, tool_start

ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = ROOT / "Sistemas de prueba"
DEFAULT_MODEL = "IEEE34_T01_V1.atp"

# Small study: 11 fault types x 2 buses x 2 resistances = 44 fault cases.
PARAMS = {
    "simulation_time": 0.05,
    "min_load": 90,
    "max_load": 120,
    "events_amount": 4,
    "max_load_step": 5,
    "buses": [812, 848],
    "Ri": 0.5,
    "Rf": 1.0,
    "R_step": 0.5,
    "faults_checkbox": {f"fault{i:02}": True for i in range(1, 12)},
    "ti": 0.02,
    "tf": 0.04,
    "microgrid_state": True,
}

SEED = 1234


def seed_all(seed: int = SEED) -> None:
    """Seed both random generators that SEM uses."""
    random.seed(seed)
    np.random.seed(seed)


def read_model(name: str = DEFAULT_MODEL) -> list:
    """Read an .atp model as text, as main.py reads it.

    Universal newlines give lines that end in LF, also when git checks out
    the file with CRLF line ends (core.autocrlf on Windows).
    """
    with open(MODELS_DIR / name, encoding="latin-1") as f:
        return f.readlines()


def digest(lines: list) -> str:
    """SHA-256 of the file content that SEM would write."""
    return hashlib.sha256("".join(lines).encode("latin-1")).hexdigest()


def prepare(params: dict, model: str = DEFAULT_MODEL):
    """Steps of main.py before the per-case loop."""
    lines = read_model(model)
    element_idx = tool_start.element_indices(lines)
    lines = simulation_settings.update_simulation_time(
        lines, params["simulation_time"], element_idx["simulation_time"]
    )
    return lines, element_idx


def fault_names(params: dict) -> list:
    """Names that faults.fault_list_creator writes, without the load part."""
    impedances = np.around(
        np.arange(params["Ri"], params["Rf"] + params["R_step"], params["R_step"]), 5
    )
    bus_impedance = [(bus, z) for bus in params["buses"] for z in impedances]
    checked = [
        idx + 1 for idx, state in enumerate(params["faults_checkbox"].values()) if state
    ]
    return [f"Fault{i:02}_B{bus}_RF{z}.atp" for i in checked for bus, z in bus_impedance]


def add_load_to_names(names: list, load_values) -> list:
    """Same rule as loads.load_list_creator when the list file exists."""
    return [f"{n[:-4]}_L{load:06.2f}.atp" for n, load in zip(names, load_values)]


def build_fault_study(params: dict = PARAMS, model: str = DEFAULT_MODEL) -> dict:
    """Return {file name: lines} for the "fault" event of main.py."""
    seed_all()
    lines, element_idx = prepare(params, model)
    names = fault_names(params)
    initial = loads.initial_loads_creator(
        params["min_load"], params["max_load"], len(names)
    )
    names = add_load_to_names(names, initial)
    YA, YB, YC = loads.base_file_loads(lines)
    out = {}
    for name in names:
        case = lines.copy()
        case = phase_angle.source_phase_change(case, element_idx)
        case, *_ = loads.initial_load_state(YA, YB, YC, case, name)
        case = faults.atp_fault_file(case, params, element_idx, name)
        out[name] = case
    return out


def build_loads_study(params: dict = PARAMS, model: str = DEFAULT_MODEL) -> dict:
    """Return {file name: lines} for the "loads" event of main.py."""
    seed_all()
    lines, element_idx = prepare(params, model)
    initial = loads.initial_loads_creator(
        params["min_load"], params["max_load"], params["events_amount"]
    )
    names = [f"L{load:06.2f}.atp" for load in initial]
    Ya, Yb, Yc = loads.base_file_loads(lines)
    out = {}
    for name in names:
        case = lines.copy()
        case = phase_angle.source_phase_change(case, element_idx)
        case, *_ = loads.initial_load_state(Ya, Yb, Yc, case, name)
        out[name] = case
    return out


def build_load_change_study(params: dict = PARAMS, model: str = DEFAULT_MODEL) -> dict:
    """Return {file name: lines} for the "load_change" event of main.py."""
    seed_all()
    lines, element_idx = prepare(params, model)
    initial = loads.initial_loads_creator(
        params["min_load"], params["max_load"], params["events_amount"]
    )
    target = loads.target_load_vect(
        initial, params["max_load"], params["min_load"], params["max_load_step"]
    )
    target = np.around(target, 2)
    names = [f"L{low:06.2f}_{high:06.2f}.atp" for low, high in zip(initial, target)]
    YA, YB, YC = loads.base_file_loads(lines)
    out = {}
    for name in names:
        case = lines.copy()
        case, Ya, Yb, Yc = loads.initial_load_state(YA, YB, YC, case, name)
        target_lines = loads.target_load_state(Ya, Yb, Yc, case, name)
        case = loads.load_change(case, target_lines, params)
        out[name] = case
    return out


BUILDERS = {
    "fault": build_fault_study,
    "loads": build_loads_study,
    "load_change": build_load_change_study,
}
