"""Input checks and fixed-width ATP fields (bugs found on 2026-12-07)."""

import copy

import pytest

import helpers
from utils import faults, phase_angle, tool_start, validation
from utils.atp_fields import fit_real
from utils.errors import InputError, MarkerNotFound
from utils.inputs import inputs


# ATP reads the resistance field (6 columns) as E6.2. Without a decimal point,
# "1e-05" is read as 1e-07 and "1" as 0.01 (checked with ATP 2024).
@pytest.mark.parametrize(
    "text, width, expected",
    [
        ("0.5", 6, " 0.5  "),  # plain decimals stay as before
        ("1.0", 6, " 1.0  "),
        ("1e-05", 6, ".00001"),
        ("0.00125", 6, ".00125"),
        ("1e-07", 6, " 1.E-7"),
        ("1", 6, "    1."),
        ("1000000", 6, "  1.E6"),
        ("4", 10, "        4."),
        ("0.05", 8, "    0.05"),
    ],
)
def test_fit_real(text, width, expected):
    align = "right" if width == 8 else "center"
    assert fit_real(text, width, "value", align) == expected


@pytest.mark.parametrize("text", ["0.0012345", "123456.7", "abc"])
def test_fit_real_rejects(text):
    with pytest.raises(ValueError):
        fit_real(text, 6, "Fault resistance")


def test_fault_resistance_with_exponent_has_decimal_point():
    lines, element_idx = helpers.prepare(helpers.PARAMS)
    case = faults.atp_fault_file(
        lines.copy(), helpers.PARAMS, element_idx, "Fault01_B812_RF1e-05_L100.00.atp"
    )
    line = case[element_idx["lineA"]]
    assert line[26:32] == ".00001"
    assert len(line) == len(lines[element_idx["lineA"]])


def test_fault_resistance_must_fit_its_field():
    lines, element_idx = helpers.prepare(helpers.PARAMS)
    with pytest.raises(ValueError, match="6 columns"):
        faults.atp_fault_file(
            lines.copy(), helpers.PARAMS, element_idx, "Fault01_B812_RF0.0012345_L100.00.atp"
        )


def test_fault_resistances_stop_at_rf():
    assert list(faults.fault_resistances(0.1, 0.3, 0.1)) == [0.1, 0.2, 0.3]
    assert list(faults.fault_resistances(0.5, 1.0, 0.5)) == [0.5, 1.0]
    assert list(faults.fault_resistances(1, 3, 1)) == [1, 2, 3]


def test_missing_marker_gives_clear_error():
    lines, element_idx = helpers.prepare(helpers.PARAMS)
    del element_idx["mainSource"]
    with pytest.raises(ValueError, match="C mainSource"):
        phase_angle.source_phase_change(lines.copy(), element_idx)


def test_check_markers_per_event():
    element_idx = tool_start.element_indices(helpers.read_model())
    validation.check_markers(element_idx, "fault")
    del element_idx["linesg"]
    validation.check_markers(element_idx, "load_change")
    with pytest.raises(MarkerNotFound, match="C FaultSwGround"):
        validation.check_markers(element_idx, "fault")


def test_default_inputs_are_valid():
    defaults = inputs()
    validation.validate_params(defaults)
    lines = helpers.read_model(defaults["base_file_name"])
    element_idx = tool_start.element_indices(lines)
    validation.check_markers(element_idx, defaults["event"])
    fault_types = faults.checked_fault_types(defaults["faults_checkbox"])
    validation.check_buses(lines, element_idx, defaults["buses"], fault_types)


def params(**changes):
    result = copy.deepcopy(helpers.PARAMS)
    result["event"] = "fault"
    result.update(changes)
    return result


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"ti": 0.05, "simulation_time": 0.05}, "never happens"),
        ({"ti": 0.03, "tf": 0.02}, "before it starts"),
        ({"R_step": 0}, "R_step"),
        ({"Ri": 2.0, "Rf": 1.0}, "larger than Rf"),
        ({"Ri": 1234567.5, "Rf": 1234567.5}, "6 columns"),
        ({"buses": [8120]}, "3 digits"),
        ({"event": "faults"}, "event"),
        ({"simulation_time": 0.123456789}, "8 columns"),
    ],
)
def test_wrong_inputs(changes, message):
    with pytest.raises(InputError, match=message):
        validation.validate_params(params(**changes))


def test_bus_must_exist_in_model():
    # Note: helpers.PARAMS uses bus 812, which is not in the reference model.
    # The regression tests keep it, so that their reference hashes stay valid.
    lines, element_idx = helpers.prepare(helpers.PARAMS)
    validation.check_buses(lines, element_idx, [116, 848], list(range(1, 12)))
    with pytest.raises(InputError, match="no node N812A"):
        validation.check_buses(lines, element_idx, [812], [1])


def test_bus_needs_the_phases_of_the_fault():
    lines = [
        "  N100A N200A              1.0                                              0\n",
        "  N100B N200B              1.0                                              0\n",
    ]
    element_idx = {key: 99 for key in validation.FAULT_ELEMENT_KEYS}
    validation.check_buses(lines, element_idx, [100], [1, 2, 4])
    with pytest.raises(InputError, match="no phase C for fault type 03"):
        validation.check_buses(lines, element_idx, [100], [3])
