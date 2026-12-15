"""C3 offline switching screens. Warm fixed resistors, never hardware commands."""
import csv
from functools import lru_cache
from itertools import product
from multiprocessing import get_context
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "pa300-b3"))
import sensing
import switching as sim

# The solver recalculates identical initial states many times.
sim.period = lru_cache(None)(sim.period)
replace = sensing.replace_one
KEYS = "vin ohm leak_x edge_ns charge_x maxstep_ns cycles target_W DCR_ohm gain offset_A voltage_gain tau_us bank_nF".split()
NAMES = KEYS + list(sim.FIELDS[10:]) + "L1_peak_A worst_cycle_W worst_cycle board_V film_peak_A".split()
FIRST = "--first" in sys.argv

def circuit(vin, load, leak, edge, charge, dt, cycles, watts, dcr, gain, offset, vg, tau, bank):
    total = bank + 47
    args = (vin, load, leak, edge, charge, dt, 0, 0, 0, total)
    src = sensing.build(*args, watts=watts, dcr=dcr, independent=True, gain=gain,
                        offset=offset, voltage=vg, tau=tau, cycles=cycles)
    il, v, i = sim.freewheel(vin, load, edge, total, watts)
    if watts != 300 and not FIRST:
        # Increase voltage-error weighting with the larger output bank. The
        # feedback remains a sampled simulation and knows the load.
        src = replace(src, "*("+str(vg)+"*v(measv)-", "*6*("+str(vg)+"*v(measv)-")
    # Replace the old merged node by a board and a detachable cable/head.
    # Approximate parallel film pair and routing by one series RLC.
    src = replace(src, "R1 s h ", "R1 s board ")
    src = replace(src, "Ev rawv 0 h ", "Ev rawv 0 board ")
    src = replace(src, "Bclamp h 0 i={max(0,v(h)", "Bclamp board 0 i={max(0,v(board)")
    src = replace(src, ".save i(L1)", ".save v(board) i(Lfilm) i(L1)")
    cable_i = i + v / 50000
    network = f"""Lfilm board tc 25n ic={il-cable_i-v/495000}
Rfilm tc fo 0.015
Cfilm fo 0 {bank}n ic={v}
Rbleed board 0 495k
Lcable board line 0.5u ic={cable_i}
Rcable line h 0.12
Chead h 0 47n ic={v-0.12*cable_i}"""
    src = replace(src, f"Chead h 0 {total}n ic={v}", network)
    return "PA300 C3 offline. Modelled feedback only. HOLD\n" + src.split("\n", 1)[1]

def metrics(vec, args):
    extra = sensing.metrics(vec, args)
    take = vec("time") >= 250e-9
    return *extra, max(vec("v(board)")[take]), max(abs(vec("i(lfilm)")[take]))

def initialize():
    global run
    # The inherited last-cycle calculation uses arg 1 as resistance.
    run = sim.engine(circuit, damped=False, extra_metrics=metrics)

def solve(args):
    raw = [*args, *run(args)]
    if len(raw) != len(NAMES) or not np.isfinite(raw).all():
        raise ValueError(args)
    return raw

def cases(mode):
    for vin, load, leak, edge, q in product((115,125),(34,300,375),(1,2,3),(20,80,200),(.75,1,1.25)):
        condition = vin, load, leak, edge, q
        # Use the full 300 W request as a control. A separate provisional
        # envelope allows tracking error and limits the high-impedance load.
        watts = min(290, 315**2/load)
        if mode in ("request", "limited"):
            yield (*condition, 1, 6, 300 if mode=="request" else watts, .35, 1, 0, 1, .1, 4400)
        if mode == "spread" and (vin,leak,edge,q) in sensing.POINTS:
            for sign, sv, lag, bank in product((-1,1),(-1,1),(.1,.5),(4180,4620)):
                yield (*condition, 1, 12, watts, .21 if sign<0 else .35, 1+.02*sign,
                       .01*sign, 1+.005*sv, lag, bank)

def extended():
    rows = []
    for kind in ["limited", "spread"]:
        kind = ("first-" if FIRST else "") + kind
        with (ROOT/"checks"/(kind+".csv")).open() as f:
            rows.extend({k:float(v) for k,v in r.items()} for r in csv.DictReader(f))
    for load in (34,300,375):
        group = [r for r in rows if r["ohm"]==load]
        seen = set()
        for metric in ["board_V","head_V","worst_cycle_W","L1_peak_A"]:
            row = max(group,key=lambda r:r[metric])
            x = tuple(row[k] for k in KEYS)
            if x not in seen:
                seen.add(x)
                yield (*x[:5], .25, x[6], *x[7:])
                yield (*x[:5], 2, 180 if FIRST else 360, *x[7:])

def sweep(mode, pool):
    inputs = list(extended() if mode=="extended" else cases(mode))
    if not inputs:
        raise ValueError(mode)
    data = list(pool.imap(solve,inputs))
    if FIRST: mode = "first-"+mode
    with (ROOT/"checks"/(mode+".csv")).open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(NAMES)
        w.writerows([f"{float(v):.11g}" for v in r] for r in data)
    peak = max(data,key=lambda r:r[NAMES.index("board_V")])
    if mode=="limited":
        (ROOT/"checks"/"loaded.cir").write_text(circuit(*peak[:len(KEYS)])+"\n",newline="\n")
    for load in (34,300,375):
        sub = [r for r in data if r[1]==load]
        print(mode,load,len(sub),{k:round(max(r[NAMES.index(k)] for r in sub),5)
              for k in ("board_V","head_V","worst_cycle_W","load_peak_A","L1_peak_A","film_peak_A")},flush=True)

if __name__=="__main__":
    with get_context("spawn").Pool(6,initializer=initialize) as p:
        for name in [x for x in sys.argv[1:] if x!="--first"] or ["request","limited","spread","extended"]:
            sweep(name,p)
