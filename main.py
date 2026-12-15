# From NumPy Stack
import numpy as np

# CONSTANTS
from utils.CONFIG import EVENT_LIST_PATH, SCENARIOS_DIR, ATP_ENCODING
from utils.solver import find_solver, SolverNotFound
from utils.errors import InputError
from utils import validation

import sys

import utils.CONFIG as CONFIG
from utils import loads, tool_start, simulation_settings

# import modules from utils
import utils.inputs as inputs
import utils.phase_angle as phase_angle
import utils.atp_exec as atp_exec
import utils.tool_start as tool_start
import utils.faults as faults


# Simulating App Inputs
def main():
    params = inputs.inputs()
    # Check the inputs and the model before SEM deletes the earlier results.
    validation.validate_params(params)
    BASE_FILE_PATH = CONFIG.BASE_FILE_PATH

    # Copy lines from base file
    with open(BASE_FILE_PATH, "r", encoding=ATP_ENCODING) as f:
        lines = f.readlines()

    element_idx = tool_start.element_indices(lines)
    validation.check_markers(element_idx, params["event"])
    if params["event"] == "fault":
        validation.check_buses(
            lines,
            element_idx,
            params["buses"],
            faults.checked_fault_types(params["faults_checkbox"]),
        )
    tool_start.create_directories()

    lines = simulation_settings.update_simulation_time(
        lines, params["simulation_time"], element_idx["simulation_time"]
    )

    if params["event"] == "loads":
        # Initial Parameters
        print(CONFIG.BASE_FILE_PATH)

        # Load simulation Parameters
        min_load = params["min_load"]
        max_load = params["max_load"]
        max_load_step = params["max_load_step"]
        events_amount = params["events_amount"]

        initial_load_values = loads.initial_loads_creator(
            min_load, max_load, events_amount
        )
        loads.load_list_creator(initial_load_values)

        Ya, Yb, Yc = loads.base_file_loads(lines)
        with open(EVENT_LIST_PATH, "r") as f:
            for atp_file_name in f:
                atp_file_name = atp_file_name.strip("\n")
                print(atp_file_name)
                lines_copy = lines.copy()
                lines_copy = phase_angle.source_phase_change(lines_copy, element_idx)
                lines_copy, *_ = loads.initial_load_state(
                    Ya, Yb, Yc, lines_copy, atp_file_name
                )
                with open(SCENARIOS_DIR / atp_file_name, "w+", encoding=ATP_ENCODING) as file:
                    file.writelines(lines_copy)
    if params["event"] == "load_change":
        # Load simulation Parameters
        min_load = params["min_load"]
        max_load = params["max_load"]
        max_load_step = params["max_load_step"]
        events_amount = params["events_amount"]

        initial_load_values = loads.initial_loads_creator(
            min_load, max_load, events_amount
        )
        target_load_values = loads.target_load_vect(
            initial_load_values, max_load, min_load, max_load_step
        )
        target_load_values = np.around(target_load_values, 2)
        load_values = np.stack((initial_load_values, target_load_values), axis=1)
        loads.load_change_list_creator(load_values)
        YA, YB, YC = loads.base_file_loads(lines)
        with open(EVENT_LIST_PATH, "r") as f:
            for atp_file_name in f:
                print(f"atp_file_name: {atp_file_name}")
                atp_file_name = atp_file_name.strip("\n")
                lines_copy = lines.copy()
                # lines_copy = phase_angle.source_phase_change(lines_copy, element_idx)
                lines_copy, Ya, Yb, Yc = loads.initial_load_state(
                    YA, YB, YC, lines_copy, atp_file_name
                )
                target_lines = loads.target_load_state(
                    Ya, Yb, Yc, lines_copy, atp_file_name
                )
                lines_copy = loads.load_change(lines_copy, target_lines, params)
                with open(SCENARIOS_DIR / atp_file_name, "w+", encoding=ATP_ENCODING) as file:
                    file.writelines(lines_copy)
        # atp_exec.atp_files_execution()
    if params["event"] == "fault":
        # Fault simulation parameters
        buses = params["buses"]
        Ri = params["Ri"]
        Rf = params["Rf"]
        R_step = params["R_step"]
        faults_checkbox = params["faults_checkbox"]

        # Create Bus-Impedance Combinations List
        impedances = faults.fault_resistances(Ri, Rf, R_step)

        bus_impedance = [(bus, z) for bus in buses for z in impedances]
        # Create Desired faults list
        checked_faults = faults.checked_fault_types(faults_checkbox)

        # Check if at least 1 event is selected
        if not (len(checked_faults) > 0):
            print("No hay fallas")
            return

        faults.fault_list_creator(checked_faults, bus_impedance)

        # Load simulation Parameters
        min_load = params["min_load"]
        max_load = params["max_load"]
        max_load_step = params["max_load_step"]
        events_amount = len(bus_impedance) * len(checked_faults)

        initial_load_values = loads.initial_loads_creator(
            min_load, max_load, events_amount
        )
        loads.load_list_creator(initial_load_values)
        YA, YB, YC = loads.base_file_loads(lines)
        with open(EVENT_LIST_PATH, "r") as f:
            for atp_file_name in f:
                atp_file_name = atp_file_name.strip("\n")
                print(atp_file_name)

                # Modify copied lines
                lines_copy = lines.copy()
                lines_copy = phase_angle.source_phase_change(lines_copy, element_idx)
                lines_copy, *_ = loads.initial_load_state(
                    YA, YB, YC, lines_copy, atp_file_name
                )
                lines_copy = faults.atp_fault_file(
                    lines_copy, params, element_idx, atp_file_name
                )
                with open(SCENARIOS_DIR / atp_file_name, "w", encoding=ATP_ENCODING) as file:
                    file.writelines(lines_copy)

    try:
        solver = find_solver()
    except SolverNotFound as error:
        sys.exit(f"{error}\nThe .atp files are in '{SCENARIOS_DIR}', but ATP did not run.")
    failures = atp_exec.atp_files_execution(solver)
    if failures:
        sys.exit(
            f"{len(failures)} cases had errors. "
            f"Their .lis files are in '{SCENARIOS_DIR}'."
        )


if __name__ == "__main__":
    try:
        main()
    except InputError as error:
        sys.exit(f"Error en los datos de entrada:\n{error}")
