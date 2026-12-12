"""Offline regulation study with fixed resistive loads and symmetric drive.
The slow outer loop for real plasma is not represented. Never hardware control code.
"""
from pathlib import Path
import csv
from itertools import product
import math
import switching as sim

BASE = Path(__file__).resolve().parent
original = sim.deck


def controller(vin, load, leak, edge, scale, step, cs, rs, lead, cn, *, watts=300.):
    # The operating target comes from measured bus voltage and a known resistor.
    # Feedforward avoids assuming that the old effective duty is the terminal drive.
    if (vin,load) not in sim.RATED:
        sim.RATED[vin,load] = sim.period(vin,2.2,47,1.5,1,load,300.)[0]
    src = original(vin,load,leak,edge,scale,step,cs,rs,lead,cn,watts=watts)
    t = 1e9 / sim.MAG["hz"]
    half = t/2
    vin_sec = 3.5*vin
    il,v,i = sim.freewheel(vin,load,edge,cn,watts)
    # Reference state at the sampling aperture, 100 ns before the first edge.
    target = il - (1.8+v+.42*il)*150e-9/.0022
    duty = sim.RATED[vin,load] if watts==300. else sim.period(vin,2.2,cn,1.5,1,load,watts)[0]
    # Once-per-cycle sample/hold. Hold the same width for both polarities.
    position = min(1,max(0,(math.sqrt(watts*load)-110)/170))
    trim = 3+8.5*position
    kp,kv = 135-25*position, .4+position
    drive = f"""Vtick tick 0 PULSE(0 1 140n 1n 1n 9n {t}n)
Vreset ramp 0 PULSE(0 1 250n {half-1}n 0.9n 0.1n {half}n)
Vdir dir 0 PULSE(-1 1 249n 1n 1n {half-1}n {t}n)
Vrise rise 0 PULSE(0 1 250n {edge}n 1n {half-edge-2}n {half}n)
.model sample SW(Ron=1 Roff=1e14 Vt=0.5 Vh=0.1)
Smeasure demand keep tick 0 sample
Chold keep 0 100p ic={duty}
Bdemand demand 0 v={{max(0.05,min(0.90,{duty}-({kp}*(v(s,h)/0.35-{target})+{kv}*(v(h)-{v})+{trim})/{vin_sec}))}}
Bdrive ctrl 0 v={{{vin_sec}*v(dir)*min(v(rise),max(0,(v(keep)-v(ramp))*{half/edge}+1))}}
Edrive src b ctrl 0 1
"""
    return src[:src.index("Vdrive src")] + drive + src[src.index("Rsource src"):]



def sweep():
    run=sim.engine(controller)
    rows=[]
    for vin,load,l,e,c in product((115,125),(375,34,300),(1,2,3),(20,80,200),(.75,1,1.25)):
        args=(vin,load,l,e,c,1,150,150,50,47)
        rows.append([*args,*run(args)])
        if len(rows)%18==0:
            print(len(rows),"cases",max(r[15] for r in rows),flush=True)
    worst=max(rows,key=lambda r:r[15])
    hottest=max(rows,key=lambda r:r[19])
    for case in (worst,hottest):
        for dt in (.5,.25):
            a=(*case[:5],dt,*case[6:10])
            rows.append([*a,*run(a)])
    (BASE/"regulated.cir").write_text(controller(*worst[:10])+"\n",encoding="ascii")
    with (BASE/"regulation.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(sim.FIELDS)
        w.writerows([[f"{x:.8g}" for x in r] for r in rows])
    print("Head peak and final cycle power range",max(r[15] for r in rows),
          min(r[-2] for r in rows),max(r[-2] for r in rows))


if __name__ == "__main__":
    sweep()
