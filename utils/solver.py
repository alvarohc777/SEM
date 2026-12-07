"""Find the ATP solver (tpbig.exe) and build the command that runs it.

SEM reads the solver path from the environment variable ATP_SOLVER.
On Windows, if ATP_SOLVER is not set, SEM uses the path of the
installers repository: C:\\ATP\\atpdraw\\ATP\\tpbig.exe.

On Linux and macOS, a Windows solver (.exe) runs with Wine. The variable
ATP_WINE can name another Wine command. Wine uses its usual WINEPREFIX.

ATP finds its STARTUP file through the variable GNUDIR. SEM sets GNUDIR to
the folder of the solver, as solver.bat did before.
"""

import os
from pathlib import Path, PureWindowsPath

DEFAULT_WINDOWS_SOLVER = PureWindowsPath(r"C:\ATP\atpdraw\ATP\tpbig.exe")

HELP = """Set the environment variable ATP_SOLVER to the full path of tpbig.exe.
  Windows (cmd):  setx ATP_SOLVER "C:\\ATP\\atpdraw\\ATP\\tpbig.exe"   (then open a new terminal)
  Linux (bash):   export ATP_SOLVER="$HOME/atp/tpbig.exe"   (Wine must be installed)"""


class SolverNotFound(RuntimeError):
    """The ATP solver is not configured or does not exist."""


def find_solver(environ=None, platform: str = os.name) -> Path:
    """Return the path of the ATP solver, or raise SolverNotFound."""
    environ = os.environ if environ is None else environ
    value = environ.get("ATP_SOLVER", "").strip().strip('"')
    if value:
        path = Path(value).expanduser()
        if not path.is_file():
            raise SolverNotFound(f"ATP_SOLVER is {path}, but that file does not exist.\n{HELP}")
        return path
    if platform == "nt" and Path(DEFAULT_WINDOWS_SOLVER).is_file():
        return Path(DEFAULT_WINDOWS_SOLVER)
    raise SolverNotFound(f"The ATP solver was not found.\n{HELP}")


def uses_wine(solver: Path, platform: str = os.name) -> bool:
    """A Windows executable needs Wine outside Windows."""
    return platform != "nt" and Path(solver).suffix.lower() == ".exe"


def windows_dir(path: Path, platform: str = os.name) -> str:
    """Folder path as the solver sees it, with a final backslash.

    Wine maps the Linux root folder to drive Z: by default.
    """
    path = Path(path).resolve()
    if platform == "nt":
        return str(path).rstrip("\\") + "\\"
    return "Z:" + str(path).replace("/", "\\").rstrip("\\") + "\\"


def solver_command(solver: Path, atp_file: Path, environ=None, platform: str = os.name) -> list:
    """Command that simulates one .atp file. Output files go next to it."""
    environ = os.environ if environ is None else environ
    command = [str(solver), "both", str(atp_file), "s", "-r"]
    if uses_wine(solver, platform):
        command.insert(0, environ.get("ATP_WINE", "wine"))
    return command


def solver_env(solver: Path, environ=None, platform: str = os.name) -> dict:
    """Environment for the solver process."""
    env = dict(os.environ if environ is None else environ)
    env["GNUDIR"] = windows_dir(Path(solver).parent, platform)
    if uses_wine(solver, platform):
        env.setdefault("WINEDEBUG", "-all")
    return env
