"""Screen the sensitivity of the 27-point metric to adjacent closed copper loops."""
import csv
import json
import numpy as np

with open("study.json") as file:
    study = json.load(file)
with open("neighbors.json") as file:
    board = json.load(file)

core = study["core"]
omega = 2 * np.pi * core["cfg"]["freq"]
impedance = np.diag(1.12 * np.array(board["R"])) + 1j * omega * np.array(board["L"])
assert np.linalg.eigvalsh(board["L"]).min() > 0


def pickup(source, indices):
    """Probe voltage per 1 V RMS of applied primary fundamental."""
    z = np.ix_(indices, indices)
    m = np.array(source["M"])[indices]
    currents = np.linalg.solve(impedance[z], -1j * omega * m)
    flux = np.array(source["direct"]) + currents @ np.array(source["V"])[indices, :]
    z_in = core["Rac"] + 1j * omega * (core["L"] + m @ currents)
    assert z_in.real >= core["Rac"] - 1e-10
    return np.abs(omega * flux / z_in)


# Only the B and C active buck stations have a local closed guard.
local = [[], list(range(7)), list(range(7, 14)), []]
isolated = np.array([pickup(s, i) for s, i in zip(board["sources"], local)])
shared = np.array([pickup(s, list(range(28))) for s in board["sources"]])
single_db = 20 * np.log10(isolated / isolated[0])
shared_db = 20 * np.log10(shared / shared[0])
assert np.allclose(single_db.max(axis=1), [0, -7.63876, -17.093, 0], atol=0.002)
with open("neighbors.csv", "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["row", "isolated_worst_dB", "shared_worst_dB", "max_abs_pickup_shift_dB"])
    for j, row in enumerate("ABCD"):
        shift = np.abs(20 * np.log10(shared[j] / isolated[j])).max()
        result = [row, single_db[j].max(), shared_db[j].max(), shift]
        print(*result)
        writer.writerow(result)
