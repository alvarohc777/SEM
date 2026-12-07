"""Write tests/golden_hashes.json from the current code.

Run it only when a pull request changes the generated .atp files on purpose,
and explain the change in the pull request:

    python tests/update_golden.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import helpers  # noqa: E402

STUDIES = {
    "fault": (helpers.build_fault_study, helpers.PARAMS, helpers.DEFAULT_MODEL),
    "loads": (helpers.build_loads_study, helpers.PARAMS, helpers.DEFAULT_MODEL),
    "load_change": (helpers.build_load_change_study, helpers.PARAMS, helpers.DEFAULT_MODEL),
    # A latin-1 model with another topology. It has no load switch templates.
    "fault_top_1": (
        helpers.build_fault_study,
        {**helpers.PARAMS, "buses": [812], "Rf": 0.5},
        "IEEE34_top_1.atp",
    ),
}


def compute() -> dict:
    result = {}
    for study, (build, params, model) in STUDIES.items():
        cases = build(params, model)
        result[study] = {name: helpers.digest(lines) for name, lines in cases.items()}
    return result


if __name__ == "__main__":
    path = HERE / "golden_hashes.json"
    path.write_text(json.dumps(compute(), indent=1, sort_keys=True) + "\n")
    print(f"Wrote {path}")
