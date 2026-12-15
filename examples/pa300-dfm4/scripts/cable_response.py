"""Recheck G1 cable interruption with additional assumed receiver and actuator delay."""
import csv
from multiprocessing import get_context
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/"pa300-guard"/"scripts"))
import cable_guard as guard


def cases():
    for r in guard.rows("no-trip"):
        # No usable current signal. Worst pilot capacitance of the previous study.
        for angle in range(0,360,45):
            for delay in (3.5,6.0):
                yield r,r["ohm"],"pilot",angle,1.,delay,2,0
        yield r,r["ohm"],"pilot",90,1.,6.,.5,0
        yield r,r["ohm"],"pilot_drive_stuck",90,1.,6.,2,0
        yield r,r["ohm"],"ovp",329,0,6.,2,0
        if r["ohm"]==375:
            yield r,r["ohm"],"no_stop",329,0,6.,2,0


def main():
    with get_context("spawn").Pool(3,initializer=guard.init) as pool:
        data = list(pool.map(guard.solve,cases()))
    for key in ("pilot","pilot_drive_stuck","ovp","no_stop"):
        rows = np.array([r[8:] for r in data if r[2]==key])
        print(key,len(rows),"maxima",np.round(rows.max(0),5),
              "no stop",sum(rows[:,2]<0),flush=True)
        if key=="pilot":
            if len(rows)!=102 or (rows[:,2]<0).any() or (rows[:,6:]>.001).any():
                raise ValueError("Pilot record")
        if key=="pilot_drive_stuck" and (len(rows)!=6 or (rows[:,6]<1).any()):
            raise ValueError("Stuck drive control")
        if key=="no_stop" and (len(rows)!=2 or max(rows[:,4])<=340):
            raise ValueError("Uninterrupted control")
    with (ROOT/"evidence/cable.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("ohm bank_nF mode phase_deg threshold_V loop_nF actuator_us step_ns "
                    "event_us trip_us stop_us elapsed_us peak_V choke_A late_drive_V reenable").split())
        for row in data:
            w.writerow([f"{x:.10g}" if not isinstance(x,str) else x for x in row])


if __name__=="__main__":
    main()
