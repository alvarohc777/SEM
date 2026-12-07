"""Make "Sistemas de prueba/IEEE34_top_1_relays.atp" from IEEE34_top_1.atp.

The new model has the relays (IEDs) of the article "Fault Detection System for
Smart City Distribution Networks: A Long Short-Term Memory-Based Approach"
(Energies 2025, 18, 3453), Figure 5, and the load markers that SEM needs.

Changes to IEEE34_top_1.atp (the network does not change, only probes and names):

1. Load markers: "C Carga ..." becomes "C Load ..." as in IEEE34_form1_loads.atp
   (same loads, same order). SEM finds the loads with these markers.
2. Relays R1 to R13: a relay is a current probe (measuring switch) from the bus
   node to the node Rk, and the closed switch from Rk to the line terminal.
   The relay numbers are the numbers of the msc_tesis repository: article relays
   R1 to R6 are R1 to R6, and article R7 to R10 are R10 to R13.
3. Bus 858: IEEE34_top_1.atp used the node of its relay R5 as the bus node.
   The bus node is now X0858.
4. The relay R3 of IEEE34_top_1.atp (834 to 860) is not in the article. It is
   now a closed switch without a probe.

Usage (from the SEM folder):
    python tools/add_article_relays.py
"""

import re
from pathlib import Path

MODELS = Path(__file__).resolve().parents[1] / "Sistemas de prueba"
SOURCE = MODELS / "IEEE34_top_1.atp"
MARKERS = MODELS / "IEEE34_form1_loads.atp"
TARGET = MODELS / "IEEE34_top_1_relays.atp"
ENCODING = "latin-1"
PHASES = "ABC"

# New relays: (bus node, line terminal, relay number).
NEW_RELAYS = [
    ("X0001", "N108", 2),  # bus 808, line to 806
    ("X0001", "N208", 3),  # bus 808, line to 812
    ("X0022", "N112", 4),  # bus 812, line to 808
    ("X0022", "N312", 5),  # bus 812, line to 814
    ("X0002", "N116", 6),  # bus 816, line to 850
    ("X0002", "N216", 7),  # bus 816, line to 824
    ("X0003", "N324", 9),  # bus 824, line to 828
    ("X0004", "N254", 11),  # bus 854, line to 852
]


def is_card(line: str) -> bool:
    return not line.startswith(("C ", "/")) and len(line) >= 14


def nodes(line: str) -> tuple:
    return line[2:8].strip(), line[8:14].strip()


def set_nodes(line: str, first: str, second: str) -> str:
    return line[:2] + first.ljust(6) + second.ljust(6) + line[14:]


def rename(lines: list, old: str, new: str) -> None:
    for idx, line in enumerate(lines):
        if is_card(line):
            first, second = nodes(line)
            if old in (first, second):
                lines[idx] = set_nodes(
                    line, new if first == old else first, new if second == old else second
                )


def main() -> None:
    lines = SOURCE.read_text(encoding=ENCODING).split("\n")
    reference = MARKERS.read_text(encoding=ENCODING).split("\n")

    # 1. Load markers.
    is_marker = re.compile(r"^C (Carga|Load) ")
    marker_idx = [i for i, line in enumerate(lines) if is_marker.match(line)]
    marker_ref = [line for line in reference if is_marker.match(line)]
    assert len(marker_idx) == len(marker_ref), "The two models have other loads."
    for idx, marker in zip(marker_idx, marker_ref):
        lines[idx] = marker

    # Node voltage outputs of the old relays: write them again at the end.
    out_idx = [i for i, line in enumerate(lines) if re.match(r"^  (R\d+[ABC]\s*)+$", line)]
    for idx in reversed(out_idx):
        del lines[idx]

    probe_rest = next(
        line[14:] for line in lines if is_card(line) and nodes(line) == ("X0023A", "R1A")
    )
    new_probes = []

    # 2. and 3. Old relays get the numbers of the article repository; bus 858.
    for p in PHASES:
        rename(lines, f"R5{p}", f"X0858{p}")
        rename(lines, f"R4{p}", f"R8{p}")  # bus 824, line to 816
        rename(lines, f"R2{p}", f"R10{p}")  # bus 854, line to 830

    for idx, line in enumerate(lines):
        if not is_card(line):
            continue
        first, second = nodes(line)
        for p in PHASES:
            if (first, second) == (f"X0858{p}", f"N358{p}"):  # R12: bus 858, line to 832
                lines[idx] = set_nodes(line, f"R12{p}", f"N358{p}")
                new_probes.append((f"X0858{p}", f"R12{p}"))
            if (first, second) == (f"X0009{p}", f"N258{p}"):  # R13: bus 858, line to 834
                lines[idx] = set_nodes(line, f"R13{p}", f"N258{p}")
            if (first, second) == (f"X0009{p}", f"X0858{p}") and "MEASURING" in line:
                lines[idx] = set_nodes(line, f"X0858{p}", f"R13{p}")
            if (first, second) == (f"N334{p}", f"R3{p}"):  # 4. old R3 without probe
                lines[idx] = set_nodes(line, f"N334{p}", f"X0071{p}")
    lines = [
        line
        for line in lines
        if not (is_card(line) and "MEASURING" in line and nodes(line)[1] in ("R3A", "R3B", "R3C"))
    ]

    # 2. New relays.
    for bus, terminal, number in NEW_RELAYS:
        for p in PHASES:
            hits = [
                i
                for i, line in enumerate(lines)
                if is_card(line)
                and "MEASURING" not in line
                and set(nodes(line)) == {bus + p, terminal + p}
            ]
            assert len(hits) == 1, f"No single switch from {bus + p} to {terminal + p}."
            lines[hits[0]] = set_nodes(lines[hits[0]], f"R{number}{p}", terminal + p)
            new_probes.append((bus + p, f"R{number}{p}"))

    last_probe = max(i for i, line in enumerate(lines) if is_card(line) and "MEASURING" in line)
    lines[last_probe + 1:last_probe + 1] = [
        "  " + bus.ljust(6) + relay.ljust(6) + probe_rest for bus, relay in new_probes
    ]

    # Node voltage outputs of R1 to R13, 13 names in each line.
    names = [f"R{number}{p}" for number in range(1, 14) for p in PHASES]
    rows = ["  " + "".join(name.ljust(6) for name in names[j:j + 13]) for j in range(0, len(names), 13)]
    out_pos = lines.index("/OUTPUT") + 1
    lines[out_pos:out_pos] = rows

    TARGET.write_text("\n".join(lines), encoding=ENCODING, newline="")
    print(f"Wrote {TARGET}")


if __name__ == "__main__":
    main()
