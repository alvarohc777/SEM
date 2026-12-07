# SEM
ATP fault and event simulation automation tool coded in python 

Branch for the extraction of backend logic of program

#### Tareas pendientes

- [ ] Add the option to select max simulation time (right now only available options are initial and final fault time).



## Tests

The tests generate the scenario files in memory and compare them with
reference hashes in `tests/golden_hashes.json`. They do not need ATP.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

- `tests/test_regression.py` fails when a change modifies the generated `.atp` files.
  If the change is on purpose, run `python tests/update_golden.py` and explain it in the pull request.
- `tests/test_known_bugs.py` lists known bugs as `xfail` tests. The pull request that fixes a bug removes its `xfail` mark.

GitHub Actions runs the tests on Windows and Linux for every pull request (`.github/workflows/tests.yml`).
