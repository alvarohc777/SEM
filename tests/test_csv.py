"""CSV export of a .pl4 file (atp_exec.readPL4)."""

import shutil

import pandas as pd

from helpers import ROOT
from utils import atp_exec


def test_csv_header_has_plain_node_names(tmp_path, monkeypatch):
    (tmp_path / "2. Scenarios").mkdir()
    shutil.copyfile(ROOT / "tests" / "data" / "rlc.pl4", tmp_path / "2. Scenarios" / "rlc.pl4")
    monkeypatch.chdir(tmp_path)

    atp_exec.readPL4("rlc.pl4")

    csv = tmp_path / "3. Archivos CSV" / "rlc.csv"
    rows = csv.read_text().splitlines()
    assert rows[:3] == [
        "time;V-node;V-node;I-bran;I-bran;I-bran",
        ";SRC;LOAD;FAULT;SRC;LOAD",
        ";;;;LOAD;",
    ]
    assert rows[3].split(";")[:2] == ["0.0", "100.0"]
    assert len(rows) == 3 + 21

    data = pd.read_csv(csv, sep=";", header=[0, 1, 2])
    assert list(data.columns.get_level_values(1)[1:]) == ["SRC", "LOAD", "FAULT", "SRC", "LOAD"]
