# SEM
ATP fault and event simulation automation tool coded in python 

This version is based on the original SEM tool by **Mildre José Fernández** and **Daniela Carolina Latorre**.
They developed it as their final project in Electrical Engineering at Universidad del Norte, Barranquilla, Colombia.

Branch for the extraction of backend logic of program

## Credits

- **Original tool (2021):** Mildre José Fernández and Daniela Carolina Latorre designed and developed SEM, with its graphical interface, as their final project. Their files are in the tag [`v.0.0.0`](https://github.com/alvarohc777/SEM/tree/v.0.0.0).
- **This version (since 2023):** Álvaro Herrada Coronell ([alvarohc777](https://github.com/alvarohc777)) changed and extended the original tool as thesis work.
- **Thesis advisor:** César Orozco Henao, who supervised all the changes in this version.
- **PL4 reader:** the function `readPL4` in `utils/atp_exec.py` comes from [ldemattos/readPL4](https://github.com/ldemattos/readPL4).

#### Tareas pendientes

- [ ] Add the option to select max simulation time (right now only available options are initial and final fault time).



## Run

SEM runs on Windows and on Linux. On Linux, the Windows ATP solver runs with Wine.
The study parameters are in `utils/inputs.py`.
Use Python 3.11 or newer. The tests run on Python 3.11 and 3.15.
Run `main.py` from the repository folder: SEM reads the models in `Sistemas de prueba`
and writes `1. Events list`, `2. Scenarios` and `3. Archivos CSV` in the same folder.

SEM finds the ATP solver (`tpbig.exe`) in this order:

1. The environment variable `ATP_SOLVER`, if it is set.
2. On Windows only: `C:\ATP\atpdraw\ATP\tpbig.exe` (the path of the ATP installer).

SEM sets `GNUDIR` to the solver folder, so ATP finds its `STARTUP` file there.
A `solver.bat` file is not necessary.

### Windows

```bat
py -3 -m venv env
env\Scripts\activate.bat
python -m pip install -r batch_files\requirements.txt
rem Only if tpbig.exe is not in C:\ATP\atpdraw\ATP\ (then open a new terminal):
setx ATP_SOLVER "D:\path\to\tpbig.exe"
python main.py
```

### Linux (Ubuntu 24.04)

Wine runs the 32-bit `tpbig.exe`. Do not run Wine as `root`.

```bash
sudo dpkg --add-architecture i386
sudo apt update
sudo apt install wine wine32:i386
python3 -m venv env
source env/bin/activate
python -m pip install -r batch_files/requirements.txt
export ATP_SOLVER="$HOME/atp/tpbig.exe"   # folder with tpbig.exe and STARTUP
python main.py
```

Optional: `ATP_WINE` names another Wine command (for example `wine64`).
SEM uses the default Wine prefix (`WINEPREFIX`).

### CSV files

Each case gives one CSV file in `3. Archivos CSV` (separator `;`). The first 3 rows are the header:
the variable type (`V-node`, `I-bran`, ...), the first node and the second node.
The other rows are the time and the values of each step.

```python
import pandas as pd
data = pd.read_csv("3. Archivos CSV/<case>.csv", sep=";", header=[0, 1, 2])
```

### Errors and limits

SEM checks the inputs and the model before it deletes the results of the last run.
It stops with a list of the problems, for example a fault that starts after the end
of the simulation (`ti >= simulation_time`), a bus that is not in the model, a value
that does not fit in its ATP field, or a missing marker comment (`C mainSource`, `C RFA`, ...).

ATP gives exit code 0 also when it stops on an error. So SEM reads each `.lis` file:
a case with `KILL = <code>` or without a `.pl4` file has an error.
SEM keeps the `.lis` file of each case with an error in `2. Scenarios`, prints a summary,
and `main.py` ends with exit code 1.

`utils/CONFIG.py` sets the limits:

- `WORKERS`: cases that run at the same time. Default: number of cores - 3, at least 1.
- `ATP_TIMEOUT`: maximum time for one case, in seconds. Default: 3600.

## Tests

The tests generate the scenario files in memory and compare them with
reference hashes in `tests/golden_hashes.json`. Only `tests/test_atp.py` needs ATP.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

- `tests/test_regression.py` fails when a change modifies the generated `.atp` files.
  If the change is on purpose, run `python tests/update_golden.py` and explain it in the pull request.
- `tests/test_known_bugs.py` lists known bugs as `xfail` tests. The pull request that fixes a bug removes its `xfail` mark.
- `tests/test_end_to_end.py` runs `main.py` with a fake solver.
- `tests/test_atp.py` runs the real ATP solver on `tests/data/rlc.atp`. It runs only when SEM finds the solver.

GitHub Actions runs the tests on Windows and Linux for every pull request (`.github/workflows/tests.yml`).

## License

GPL-3.0. See `LICENSE`.
