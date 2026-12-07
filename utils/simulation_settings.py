from utils.atp_fields import fit_real


# lines = update_simulation_time(lines, element_idx["simulation_time"])
def update_simulation_time(lines, simulation_time, simulation_time_idx):
    simulation_time = fit_real(simulation_time, 8, "simulation_time", align="right")
    simulation_time_line = lines[simulation_time_idx]
    lines[simulation_time_idx] = (
        f"{simulation_time_line[:8]}{simulation_time}{simulation_time_line[16:]}"
    )
    return lines
