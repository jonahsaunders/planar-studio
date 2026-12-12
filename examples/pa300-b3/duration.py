"""Extend nine selected transient cases to 60 cycles. Still under half a millisecond."""
import csv
import regulation as r

CYCLES = 60


def extended(*args):
    deck = r.controller(*args)
    freq = r.sim.MAG["hz"]
    short = f"{6e9/freq+250:.9f}n"
    long = f"{CYCLES*1e9/freq+250:.9f}n"
    if short not in deck:
        raise ValueError("B3 transient duration changed")
    return deck.replace(short,long)


if __name__ == "__main__":
    run = r.sim.engine(extended)
    rows = []
    for load in (34,300,375):
        for vin,l,e,c in [(115,3,20,1.25),(125,1,200,.75),(125,2,20,1.25)]:
            args=(vin,load,l,e,c,1,150,150,50,47)
            vals=run(args)
            rows.append([*args,*vals])
            print(load,vin,l,e,c,vals[5],vals[-2],flush=True)
    with (r.BASE/"duration.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(r.sim.FIELDS)
        w.writerows([[f"{x:.8g}" for x in row] for row in rows])
