import os
from pathlib import Path

# Global Constants
# Folders relative to the folder where SEM runs (the repository root).
EVENTS_DIR = Path("1. Events list")
SCENARIOS_DIR = Path("2. Scenarios")
CSV_DIR = Path("3. Archivos CSV")
BASE_FILES_DIR = Path("Sistemas de prueba")
EVENT_FILES_LIST = "event_files_list.txt"
EVENT_LIST_PATH = EVENTS_DIR / EVENT_FILES_LIST

# ATPDraw writes .atp files in a single-byte code page. latin-1 reads and
# writes every byte without change, on Windows and on Linux.
ATP_ENCODING = "latin-1"

# Output files of the solver that SEM deletes after a case without errors.
# SEM keeps them for a case with an error, so you can read the error.
EXT = (".dbg", ".lis")

# Cases that run at the same time. None: cpu_count() - 3, at least 1.
WORKERS = None

# Maximum time for one case, in seconds. None: no limit.
ATP_TIMEOUT = 3600
CWD = os.getcwd()

# Filename CONSTANT
BASE_FILE_NAME = ""
BASE_FILE_PATH = ""
