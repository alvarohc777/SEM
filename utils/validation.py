"""Check the study inputs and the model before SEM writes any file."""

from utils import faults
from utils.atp_fields import fit_real
from utils.errors import InputError

EVENTS = ("fault", "loads", "load_change")

# Phases that each fault type connects (see faults.atp_fault_file).
FAULT_PHASES = {
    1: "A", 2: "B", 3: "C", 4: "AB", 5: "BC", 6: "AC",
    7: "AB", 8: "BC", 9: "AC", 10: "ABC", 11: "ABC",
}

# Markers that each event needs (keys of tool_start.element_indices).
EVENT_MARKERS = {
    "fault": (
        "lineA", "lineB", "lineC", "lineSA", "lineSB", "lineSC", "linesg",
        "lineswmr", "mainSource", "microGridSource",
    ),
    "loads": ("mainSource", "microGridSource"),
    "load_change": (),
}

# Lines of the model that hold fault elements: their nodes are not buses.
FAULT_ELEMENT_KEYS = ("lineA", "lineB", "lineC", "lineSA", "lineSB", "lineSC", "linesg")


def validate_params(params: dict) -> None:
    """Raise InputError with every problem in params."""
    problems = []

    def check(condition, message):
        if not condition:
            problems.append(message)

    def check_field(value, width, name, align="center"):
        try:
            fit_real(value, width, name, align)
        except InputError as error:
            problems.append(str(error))

    event = params.get("event")
    check(event in EVENTS, f"event = {event!r}. Use one of {', '.join(EVENTS)}.")
    simulation_time = params["simulation_time"]
    check(simulation_time > 0, f"simulation_time = {simulation_time} must be positive.")
    check_field(simulation_time, 8, "simulation_time", align="right")
    check(
        params["min_load"] <= params["max_load"],
        f"min_load = {params['min_load']} is larger than max_load = {params['max_load']}.",
    )

    if event in ("loads", "load_change"):
        check(params["events_amount"] >= 1, "events_amount must be 1 or more.")

    if event == "fault":
        ti, tf = params["ti"], params["tf"]
        check(
            0 <= ti < simulation_time,
            f"The fault starts at ti = {ti} s, but the simulation ends at "
            f"simulation_time = {simulation_time} s. The fault never happens.",
        )
        check(tf > ti, f"The fault ends at tf = {tf} s, before it starts (ti = {ti} s).")
        check_field(ti, 10, "ti")
        check_field(tf, 10, "tf")
        check(params["R_step"] > 0, f"R_step = {params['R_step']} must be positive.")
        check(params["Ri"] <= params["Rf"], f"Ri = {params['Ri']} is larger than Rf = {params['Rf']}.")
        if params["R_step"] > 0:
            for resistance in faults.fault_resistances(params["Ri"], params["Rf"], params["R_step"]):
                check_field(resistance, 6, "Fault resistance")
        for bus in params["buses"]:
            check(
                isinstance(bus, int) and 100 <= bus <= 999,
                f"Bus {bus!r}: SEM needs a bus number with 3 digits (node names N<bus>A).",
            )

    if problems:
        raise InputError("\n".join(f"- {problem}" for problem in problems))


def check_markers(element_idx, event: str) -> None:
    """Raise MarkerNotFound if the model has no marker that the event needs."""
    for key in ("simulation_time", *EVENT_MARKERS.get(event, ())):
        element_idx[key]


def model_nodes(lines: list, skip=()) -> set:
    """Node names in the node columns of the cards (columns 3-8 and 9-14)."""
    nodes = set()
    for idx, line in enumerate(lines):
        if idx in skip or line[:2] in ("C ", "C\n") or line.startswith("/"):
            continue
        nodes.add(line[2:8].strip())
        nodes.add(line[8:14].strip())
    nodes.discard("")
    return nodes


def check_buses(lines: list, element_idx, buses: list, fault_types: list) -> None:
    """Raise InputError if a fault needs a bus phase that the model does not have."""
    skip = {element_idx[key] for key in FAULT_ELEMENT_KEYS}
    nodes = model_nodes(lines, skip)
    problems = []
    for bus in buses:
        phases = {phase for phase in "ABC" if f"N{bus}{phase}" in nodes}
        if not phases:
            problems.append(f"- Bus {bus}: the model has no node N{bus}A, N{bus}B or N{bus}C.")
            continue
        for fault_type in fault_types:
            missing = set(FAULT_PHASES[fault_type]) - phases
            if missing:
                problems.append(
                    f"- Bus {bus} has no phase {', '.join(sorted(missing))} "
                    f"for fault type {fault_type:02}."
                )
    if problems:
        raise InputError("\n".join(problems))
