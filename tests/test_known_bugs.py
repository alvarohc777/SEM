"""Bugs found in the review of 2026-12-07.

Each test describes the correct behavior and is marked xfail while the bug
exists. strict=True makes the test fail when a fix arrives, so the pull
request that fixes the bug must also remove the xfail mark.
"""

import re
from collections import Counter

import pytest

import helpers
from utils import faults, phase_angle, tool_start


def switch_section(lines):
    start = next(i for i, line in enumerate(lines) if line.startswith("/SWITCH"))
    end = next(i for i, line in enumerate(lines) if line.startswith("/SOURCE"))
    return lines[start + 1 : end]


@pytest.fixture(scope="module")
def load_change_case():
    cases = helpers.build_load_change_study()
    return next(iter(cases.values()))


@pytest.mark.xfail(strict=True, reason="load_change gives two loads the same node")
def test_load_change_nodes_are_unique(load_change_case):
    nodes = [
        line[8:14].strip()
        for line in switch_section(load_change_case)
        if not line.startswith("C") and re.match(r"L\d", line[8:14].strip() or "-")
    ]
    repeated = [n for n, c in Counter(nodes).items() if c > 1]
    assert not repeated


@pytest.mark.xfail(strict=True, reason="original loads are open in the steady state")
def test_original_loads_are_in_steady_state(load_change_case):
    # The switch of an original load closes at Tclose. ATP includes a switch
    # in the steady-state solution only when Tclose is negative.
    lines = switch_section(load_change_case)
    originals = []
    for i, line in enumerate(lines):
        if "switch original" in line:
            group = 2 if "mono" in line else 4
            originals += [c for c in lines[i + 1 : i + group] if not c.startswith("C")]
    assert originals
    assert all(float(c[14:24]) < 0 for c in originals)


@pytest.mark.xfail(strict=True, reason="a fault resistance wider than 6 columns shifts the card")
def test_fault_resistance_must_fit_its_field():
    lines, element_idx = helpers.prepare(helpers.PARAMS)
    with pytest.raises(ValueError):
        faults.atp_fault_file(
            lines.copy(), helpers.PARAMS, element_idx, "Fault01_B812_RF0.00125_L100.00.atp"
        )


@pytest.mark.xfail(strict=True, raises=KeyError, reason="a missing marker gives a bare KeyError")
def test_missing_marker_gives_clear_error():
    lines, element_idx = helpers.prepare(helpers.PARAMS)
    del element_idx["mainSource"]
    with pytest.raises(ValueError, match="mainSource"):
        phase_angle.source_phase_change(lines.copy(), element_idx)


def test_markers_found_in_reference_model():
    element_idx = tool_start.element_indices(helpers.read_model())
    assert {"mainSource", "lineSA", "linesg", "lineswmr", "simulation_time"} <= set(element_idx)
