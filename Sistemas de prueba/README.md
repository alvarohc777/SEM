# Test systems

ATP models of the modified IEEE 34-node feeder. SEM reads the model that `utils/inputs.py` names (`base_file_name`).

## IEEE34_top_1_relays.atp

`IEEE34_top_1.atp` (December 2023) with the relays (IEDs) of the article
"Fault Detection System for Smart City Distribution Networks: A Long Short-Term Memory-Based Approach"
(Energies 2025, 18, 3453, [doi:10.3390/en18133453](https://doi.org/10.3390/en18133453)), Figure 5.
`tools/add_article_relays.py` makes it from `IEEE34_top_1.atp`. The network does not change: the voltages and currents are the same as in `IEEE34_top_1.atp`.

A relay is a current probe from the bus node to the node `Rk`, and a closed switch from `Rk` to the line. The current is positive from the bus into the line.
The relay numbers are the numbers of the [msc_tesis](https://github.com/alvarohc777/msc_tesis) repository (`utils/relay_list.py`).

| Relay | Relay in the article | Bus | Line to bus | Probe |
| --- | --- | --- | --- | --- |
| R1 | R1 | 800 | 802 | `X0023A-R1A` |
| R2 | R2 | 808 | 806 | `X0001A-R2A` |
| R3 | R3 | 808 | 812 | `X0001A-R3A` |
| R4 | R4 | 812 | 808 | `X0022A-R4A` |
| R5 | R5 | 812 | 814 | `X0022A-R5A` |
| R6 | R6 | 816 | 850 | `X0002A-R6A` |
| R7 | (not in the article) | 816 | 824 | `X0002A-R7A` |
| R8 | (not in the article) | 824 | 816 | `X0003A-R8A` |
| R9 | (not in the article) | 824 | 828 | `X0003A-R9A` |
| R10 | R7 | 854 | 830 | `X0004A-R10A` |
| R11 | R8 | 854 | 852 | `X0004A-R11A` |
| R12 | R9 | 858 | 832 | `X0858A-R12A` |
| R13 | R10 | 858 | 834 | `X0858A-R13A` |

Other changes from `IEEE34_top_1.atp`:

- The load markers are `C Load ...` (as in `IEEE34_form1_loads.atp`), so SEM can make load change events.
- The bus node of bus 858 is `X0858`. `IEEE34_top_1.atp` used the node of its relay R5 as the bus node.
- The relay R3 of `IEEE34_top_1.atp` (834 to 860) is now a closed switch without a probe.
- In `IEEE34_top_1.atp`, R2 is R10 here, R4 is R8 and R5 is R13 (with the opposite sign).

The ATPDraw project (`.acp`) of this model is not in this repository. If you change the network in ATPDraw, run `tools/add_article_relays.py` again on the new `IEEE34_top_1.atp`.
