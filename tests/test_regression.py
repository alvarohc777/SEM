"""The generated .atp files must not change by accident.

If a pull request changes them on purpose, run tests/update_golden.py and
explain the change in the pull request.
"""

import json
from pathlib import Path

import pytest

import update_golden

GOLDEN = json.loads((Path(__file__).parent / "golden_hashes.json").read_text())


@pytest.fixture(scope="module")
def current():
    return update_golden.compute()


@pytest.mark.parametrize("study", sorted(GOLDEN))
def test_same_files_as_reference(study, current):
    assert sorted(current[study]) == sorted(GOLDEN[study]), "file names changed"
    changed = [n for n, h in current[study].items() if GOLDEN[study][n] != h]
    assert not changed, f"{len(changed)} files changed, for example {changed[:3]}"


def test_reference_covers_all_fault_types():
    names = GOLDEN["fault"]
    assert len(names) == 44
    assert {n[:7] for n in names} == {f"Fault{i:02}" for i in range(1, 12)}
