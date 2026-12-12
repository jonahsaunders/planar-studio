"""B3 switching study with the J7 branch physically absent and matched controller cases."""
from pathlib import Path
from itertools import product
import csv

from regulation import controller
import switching as sim

BASE=Path(__file__).resolve().parent


def without_branch(*args,watts=300.):
    src=controller(*args,watts=watts)
    start,end=src.index("Lseries "),src.index("L1 p s ")
    src=src[:start]+src[end:]
    src=src.replace(" i(Lseries) v(sc)","")
    if any(item in src.lower() for item in ("lseries","rdamp","cdamp","v(sc)")):
        raise ValueError("Unexpected external damping network")
    return src


def sweep():
    run=sim.engine(without_branch,damped=False)
    cases=product((115,125),(375,34,300),(1,2,3),(20,80,200),(.75,1,1.25))
    rows=[]
    for scenario in cases:
        args=(*scenario,1,0,0,0,47)
        rows.append([*args,*run(args)])
        if len(rows)%27==0:
            print(len(rows), "cases",flush=True)
    reverse=max(rows,key=lambda x:max(x[10:15]))
    head=max(rows,key=lambda x:x[15])
    power=max(rows,key=lambda x:x[-2])
    for case in {tuple(x[:10]) for x in (reverse,head,power)}:
        for step in (.5,.25):
            args=(*case[:5],step,*case[6:10])
            rows.append([*args,*run(args)])
    rows.sort(key=lambda r:(-r[5],*r[:5]))
    with (BASE/"as_drawn.csv").open("w",newline="") as file:
        w=csv.writer(file,lineterminator="\n")
        w.writerow(sim.FIELDS)
        w.writerows([[f"{v:.8g}" for v in row] for row in rows])
    (BASE/"as_drawn.cir").write_text(without_branch(*reverse[:10])+"\n",encoding="ascii")
    print("Total, worst reverse, inlet, last power and peak current",
          len(rows),max(max(x[10:15]) for x in rows),*[max(x[k] for x in rows) for k in (15,-2,-1)])


if __name__=="__main__":
    sweep()
