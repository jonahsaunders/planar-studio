"""Symmetric startup sensitivity with finite local bypass and shared source resistance.

Starts with the driver supply settled and both bootstrap capacitors empty. Assumes
two identical paths charge simultaneously. Does not model the driver state machine.
"""
from itertools import product
import csv
from pathlib import Path
import numpy as np
from scipy.linalg import expm

BASE = Path(__file__).resolve().parent


def sweep():
    data=[]
    for rail,shared,bypass,boot,rboot,vf in product((14.55,15.45),(.1,.5,1,2,5),(4,8,12,20),(.35,1,1.1),
                                                   (2.29,3.81),(.7,1.7)):
        # Each half circuit sees twice the common feed resistance. Times are in us.
        rs=2*shared
        a=np.array([[-(1/rs+1/rboot)/bypass,1/(rboot*bypass)],
                    [1/(rboot*boot),-1/(rboot*boot)]])
        steady=np.array([rail,rail-vf])
        start=np.array([0.,vf-rail])
        # A sum of two real negative exponentials. Solve dVDD/dt = 0 analytically.
        rates=np.linalg.eigvals(a)
        fast,slow=sorted(rates)
        tmin=np.log(fast/slow)/(slow-fast)
        low, _ = steady+expm(a*tmin)@start
        vdd,hb = steady+expm(a*20)@start
        data.append([rail,shared,bypass,boot,rboot,vf,bypass/boot,tmin,low,vdd,hb,2*(rail-vf)/rboot])
    with (BASE/"reservoir.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow("rail_V shared_ohm bypass_uF boot_uF total_boot_ohm Vf_V capacitance_ratio time_min_us VDD_min_V VDD_20us_V HB_HS_20us_V initial_pair_A".split())
        w.writerows([[f"{v:.9g}" for v in row] for row in data])
    for group in (data,[r for r in data if r[6]>=10],[r for r in data if r[6]<10]):
        print(len(group), "min VDD and first HB, peak two-path current, HB below 10 V",
              min(r[8] for r in group),min(r[10] for r in group),max(r[11] for r in group),
              sum(r[10]<10 for r in group))


if __name__=="__main__":
    sweep()
