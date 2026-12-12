"""B2 offline screens. Solve periodic power independently and probe operating boundaries.

Python 3, NumPy, SciPy. Run alongside the unmodified planar-plasma-300w example.
No controller or component qualification is implied.
"""
import csv
from itertools import product
import json
from math import exp, log
from pathlib import Path

import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "planar-plasma-300w" / "analysis"
M = next(m for m in json.loads((SRC / "magnetics.json").read_text()) if m["hz"] == 130000)
N = 3.5
HALF = 0.5 / M["hz"]
GRID = tuple(product((115, 120, 125), (1.76, 2.64), (42.3, 51.7), (1.125, 1.875), (1., 1.25)))
TIMING = tuple(product((1, 3), (250, 350), (.75, 1.25)))


def period(vin, lm, cn, hm, heat, resistance, watts):
    """Same three physical states and losses as B2. Use trapezoidal power quadrature."""
    lc, c, lh = lm * 1e-3, cn * 1e-9, hm * 1e-3
    ron = .35 + N**2 * (.16 + M["RpriAC_ohm"]) * heat

    def operator(volts, r):
        return HALF * np.array([[-r/lc, -1/lc, 0, volts/lc],
                                [1/c, -1/(50000*c), -1/c, 0],
                                [0, 1/lh, -(resistance+.5)/lh, 0],
                                [0, 0, 0, 0]])

    a, b = operator(vin*N-3.6, ron), operator(-1.8, .42)

    def trace(d, count):
        u, v = expm(a*d/count), expm(b*(1-d)/count)
        cycle = np.linalg.matrix_power(v, count) @ np.linalg.matrix_power(u, count)
        init = np.linalg.solve(np.eye(3)-cycle[:3, :3], cycle[:3, 3])
        y = np.r_[init, 1.]
        states = [y]
        p = 0.
        for step, fraction in ((u,d), (v,1-d)):
            acc = 0.
            for _ in range(count):
                nxt = step @ y
                acc += y[2]**2 + nxt[2]**2
                states.append(nxt)
                y = nxt
            p += fraction * resistance * acc / (2*count)
        if np.max(np.abs(y[:3]-init)) > 1e-6:
            raise ArithmeticError("Periodic residual too large")
        return p, np.asarray(states)

    d = brentq(lambda x: trace(x, 32)[0]-watts, .02, .96, xtol=1e-12)
    p, data = trace(d, 256)
    if abs(p-watts) > .001:
        raise ArithmeticError((p, watts))
    return d, data, ron


def short(vin, lm, ron, d, i):
    """Bolted board-output short at start of drive. Fixed old duty, ideal diodes with fixed drops."""
    t = 0.
    l = lm*1e-3
    for _ in range(1000):
        for dt, r, u in ((d*HALF, ron, vin*N-3.6), ((1-d)*HALF, .42, -1.8)):
            steady = u/r
            end = steady + (i-steady)*exp(-r*dt/l)
            if end >= 4:
                return 1e6*(t-l/r*log((steady-4)/(steady-i)))
            i = max(end, 0)
            t += dt
    raise ArithmeticError("Threshold not reached")


def solve(vout, amps, grid=GRID):
    rows = []
    for vin, lm, cn, hm, heat in grid:
        d, z, r = period(vin, lm, cn, hm, heat, vout/amps, vout*amps)
        il = z[:, 0]
        head = z[:, 1].max()
        # IL is monotone during each driven and freewheel segment at these operating points.
        t4 = short(vin, lm, r, d, il[0])
        for leak, dead, mag in TIMING:
            ip = N*il.max()+vin*d/(4*M["hz"]*M["Lm_H"]*mag)
            command = d+(dead*1e-9+2*M["Lsigma_H"]*leak*ip/vin)/HALF
            # RMS target <= 3 A bounds the mean for a resistor. Only a model feasibility flag.
            ok = head <= 340 and command <= .98 and d <= .9 and il.min() > 0 and amps <= 3
            rows.append((head, command, d, ip, t4, ok))
    return np.array(rows)


def summary():
    # Cross-check the four original 300 W loads before extrapolating to new targets.
    with (SRC/"corners.csv").open() as f:
        reference = list(csv.DictReader(f))
    if len(reference) != 192:
        raise ValueError("Expected 192 original corners")
    errors = []
    for line in reference:
        q = {key: float(value) for key, value in line.items()}
        d, z, _ = period(q["vin"], q["LmH"], q["CnF"], q["HmH"], q["hotX"], q["R"], 300.)
        errors.append([abs(d-q["d_eff"]), abs(z[:, 1].max()-q["Vhead_pk"])])
    worst = np.max(errors, axis=0)
    if worst[0] > 1e-5 or worst[1] > .01:
        raise ArithmeticError(worst)
    print("192 re-solved targets, maximum duty and head peak differences", worst)
    targets = [(30,.5),(30,3),(60,3),(100,3),(340,.5)]
    targets += [(v,300/v) for v in (101,150,200,250,300,320,330,335,336,337,338,339,340)]
    with (HERE/"limits.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["load_Vrms","load_Arms","W","cases","within","head_over_340","command_over_98pct",
                    "max_head_V","max_command","max_duty","max_Ipri_A","min_short_to_4A_us"])
        for v, i in targets:
            x = solve(v,i)
            row = [v,round(i,8),round(v*i,4),len(x),int(x[:,5].sum()),int((x[:,0]>340).sum()),
                   int((x[:,1]>.98).sum()),*np.round(x[:,:4].max(axis=0),7),round(x[:,4].min(),6)]
            print(*row)
            w.writerow(row)


def coupled():
    """Overlay body-diode recovery on B2 base losses as a sensitivity, not a prediction."""
    with (SRC/"heat.csv").open() as f:
        heat = list(csv.DictReader(f))
    with (SRC/"recovery.csv").open() as f:
        recovery = list(csv.DictReader(f))
    with (HERE/"thermal.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["I_A","overlap_ns","Eoss_uJ","plate_K_W","events","assumed_nC",
                    "recovery_W","board_W","Tj_C","above_175C"])
        for h, rr in product(heat, recovery):
            loss = float(rr["recovery_W"])
            # Assume all extra loss reaches the common plate through the four MOSFETs equally.
            t = float(h["Tj_C"]) + loss*(float(h["plate_K_W"]) + 1.45/4)
            w.writerow([h["I_A"], h["overlap_ns"], h["Eoss_uJ"], h["plate_K_W"],
                        rr["hard_events"], rr["nC"], round(loss,5),
                        round(float(h["board_W"])+loss,5), round(t,5), int(t > 175)])


if __name__ == "__main__":
    summary()
    coupled()
