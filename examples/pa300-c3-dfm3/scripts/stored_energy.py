"""How much of an unexpected load step survives *perfect* source isolation?

Disconnect the converter and its choke at the event. Leave the film bank and
head connected. Use the same lumped head, cable resistance and shunt loads
as averaged.py. This is a counterfactual, not a switch present on the board.
"""
import csv
from pathlib import Path
from functools import lru_cache

import numpy as np
from scipy.linalg import expm
from averaged import FS

ROOT = Path(__file__).resolve().parents[1]
KEYS = "vin initial_ohm final_ohm L1_mH total_nF head_mH sense_sign delay_cycles".split()
METRICS = "bank_mJ head_mJ peak_A first_W peak_cycle_W delivered_mJ balance_nJ".split()
CYCLES = 16


def initial():
    with (ROOT/"checks/head-step.csv").open(newline="") as f:
        data = [r for r in csv.DictReader(f) if float(r["latency_us"]) == .25]
    x = np.array([[float(r[k]) for k in KEYS + ["board_V", "head_A"]] for r in data])
    if len(x) != 384 or not np.isfinite(x).all() or len(np.unique(x[:, :8], axis=0)) != 384:
        raise ValueError("Incomplete initial state grid")
    return x


def solve(x, steps):
    r, cap, henry = x[:,2], x[:,4]*1e-9, x[:,5]*.001
    g = 1/495000 + 1/50000
    dt = 1/(FS*steps)
    v, i = x[:,8], x[:,9]
    bank, head = .5*cap*v*v, .5*henry*i*i
    peak, worst, total, error, delivered = abs(i), 0., 0., 0., 0.

    def slope(v, i):
        return -(i+v*g)/cap, (v-(r+.62)*i)/henry

    # RK4. Integrate heat in every resistor on the same quadrature nodes.
    for n in range(CYCLES):
        energy = 0.
        for _ in range(steps):
            a,b = slope(v,i)
            v2,i2 = v+.5*dt*a, i+.5*dt*b
            c,d = slope(v2,i2)
            v3,i3 = v+.5*dt*c, i+.5*dt*d
            e,f = slope(v3,i3)
            v4,i4 = v+dt*e, i+dt*f
            h,k = slope(v4,i4)
            i2dt = dt/6*(i*i+2*i2*i2+2*i3*i3+i4*i4)
            v2dt = dt/6*(v*v+2*v2*v2+2*v3*v3+v4*v4)
            total += (r+.62)*i2dt + g*v2dt
            energy += r*i2dt
            v = v + dt/6*(a+2*c+2*e+h)
            i = i + dt/6*(b+2*d+2*f+k)
            peak = np.maximum(peak, abs(i))
            if np.any(v < 0):
                raise ArithmeticError("Reversed bank would require a different model")
        if n == 0:
            first = energy*FS
        delivered += energy
        worst = np.maximum(worst, energy*FS)
        residual = bank+head-.5*(cap*v*v+henry*i*i)-total
        error = np.maximum(error, abs(residual))
    return np.column_stack([bank*1e3, head*1e3, peak, first, worst, delivered*1e3, error*1e9])


@lru_cache(None)
def cycle_matrix(load, total_nf, head_mh):
    # Independent exact integration of [V², V*I, I², integral(load*I²)].
    c, l = total_nf*1e-9, head_mh*1e-3
    a, b = (1/495000 + 1/50000)/c, (load+.62)/l
    return expm(np.array([[-2*a, -2/c, 0, 0], [1/l, -a-b, -1/c, 0],
                          [0, 2/l, -2*b, 0], [0, 0, load, 0]]) / FS)


def crosscheck(x, result):
    exact = []
    for row in x:
        m = cycle_matrix(row[2], row[4], row[5])
        v,i = row[8:]
        state = np.array([v*v,v*i,i*i,0.])
        energy = []
        for _ in range(CYCLES):
            prior = state[-1]
            state = m @ state
            energy.append(state[-1]-prior)
        exact.append([energy[0]*FS, max(energy)*FS, sum(energy)*1000])
    error = abs(np.asarray(exact) - result[:,3:6])
    if not np.isfinite(error).all() or error.max() > .001:
        raise ArithmeticError("Discharge and matrix solutions disagree")
    print("Matrix cross-check, maximum differences (W, W, mJ)", error.max(0))


if __name__ == "__main__":
    x = initial()
    a,b = solve(x,32),solve(x,64)
    if (not np.isfinite([a,b]).all() or b[:,-1].max() > 1 or
            not np.allclose(a[:,:6],b[:,:6],rtol=2e-5,atol=1e-7) or
            not np.array_equal(a[:,2:5]>[3,300,300], b[:,2:5]>[3,300,300])):
        raise ArithmeticError("Resolution or energy check failed")
    crosscheck(x,b)
    with (ROOT/"checks/stored-energy.csv").open("w",newline="") as f:
        out = csv.writer(f,lineterminator="\n")
        out.writerow(KEYS+METRICS)
        out.writerows([[f"{v:.11g}" for v in row] for row in np.column_stack((x[:,:8],b))])
    for r0,r1 in sorted(set(map(tuple,x[:,1:3]))):
        group = b[(x[:,1]==r0)&(x[:,2]==r1)]
        print(r0,r1,len(group),"violations A, first W, cycle W",
              (group[:,2:5]>[3,300,300]).sum(0),"maxima",group.max(0))
