"""Selected combined tolerance corners with nominal controller calibration."""
import csv
from itertools import product

import regulation as r


def uncalibrated(vin,load,leak,edge,scale,step,cs,rs,lead,cn):
    # Keep the control target and initial conditions fixed at the nominal capacitance.
    deck = r.controller(vin,load,leak,edge,scale,step,cs,rs,lead,47)
    before = "Chead h 0 47n"
    if deck.count(before) != 1:
        raise ValueError("Unexpected head model")
    return deck.replace(before, f"Chead h 0 {cn}n")


if __name__ == "__main__":
    run = r.sim.engine(uncalibrated)
    rows = []
    for load in (34,300,375):
        # Fast/slow edges, nominal extremes of drive and diode charge.
        for vin,l,e,c in [(115,3,200,.75),(125,3,20,1.25),(125,2,20,1.25)]:
            for cs,rs,lead,cn in product((135,165),(142.5,157.5),(20,100),(42.3,51.7)):
                args=(vin,load,l,e,c,1,cs,rs,lead,cn)
                rows.append([*args,*run(args)])
            print(len(rows), "cases", flush=True)
    with (r.BASE/"tolerance.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(r.sim.FIELDS)
        w.writerows([[f"{x:.8g}" for x in row] for row in rows])
    print("Peak head voltage, load current, final-cycle load power, damping power",
          *[max(row[k] for row in rows) for k in (15,-1,-2,19)])
