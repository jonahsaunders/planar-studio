"""Offline B3 sensitivity, J7 empty. No sensor circuit or firmware is implemented."""
import csv
from itertools import product
from pathlib import Path
import sys

import numpy as np

from as_drawn import without_branch
import switching as sim

BASE=Path(__file__).resolve().parent
FIELDS=(*sim.FIELDS,"L1_peak_A","worst_cycle_W","worst_cycle","target_W","DCR_ohm",
        "independent","gain","offset_A","voltage_gain","tau_us","cycles")


def replace_one(src, key, value):
    if src.count(key)!=1:
        raise ValueError(f"Unexpected deck at {key}")
    return src.replace(key,value)


def build(*args, watts, dcr, independent, gain, offset, voltage, tau, cycles):
    src=without_branch(*args,watts=watts)
    if cycles>60:
        # The direction pulse and rise limiter have nominally coincident breakpoints.
        # Merge numerical duplicates within 10 fs without moving commanded edges.
        src=replace_one(src,".options reltol", ".options minbreak=1e-14 reltol")
    src=replace_one(src,"R1 s h 0.35",f"R1 s h {dcr}")
    src=replace_one(src,".save time",".save i(L1) time")
    if independent:
        # A lossless current observation followed by an isolated low-pass model.
        # The monitor reads the choke current directly. It never uses the DCR value.
        il,v,_=sim.freewheel(args[0],args[1],args[3],args[9],watts)
        sensor=f"""Vsensor pick s 0
Hmonitor raw 0 Vsensor 1
Rlag raw meas 1k
Clag meas 0 {tau}n ic={il}
Ev rawv 0 h 0 1
Rv rawv measv 1k
Cv measv 0 {tau}n ic={v}
L1 p pick 2.2m"""
        src=replace_one(src,"L1 p s 2.2m",sensor)
        src=replace_one(src,"v(s,h)/0.35",f"({gain}*v(meas)+({offset}))")
        src=replace_one(src,"*(v(h)-",f"*({voltage}*v(measv)-")
    elif (gain,offset,voltage,tau)!=(1,0,1,0):
        raise ValueError("Proxy does not model an independent channel")
    t=1e9/sim.MAG["hz"]
    return replace_one(src,f"{6*t+250:.9f}n",f"{cycles*t+250:.9f}n")


def metrics(vector,args):
    t,jo,il=map(vector,("time","i(lhead)","i(l1)"))
    period=1/sim.MAG["hz"]
    start=250e-9
    n=round((t[-1]-start)/period)
    if not np.isfinite(il).all() or n<1:
        raise ArithmeticError("Bad choke waveform")
    # Interpolate both ends of each period, including the first. Use the same
    # resistance as the published output calculation (exclude the head's 0.5 ohm).
    power=jo**2*args[1]
    edges=start+np.arange(n+1)*period
    boundary=np.interp(edges,t,power)
    avg=[]
    for k,(a,b) in enumerate(zip(edges,edges[1:])):
        u=t.searchsorted(a,"right")
        v=t.searchsorted(b,"left")
        area=np.trapezoid(np.r_[boundary[k],power[u:v],boundary[k+1]],np.r_[a,t[u:v],b])
        avg.append(area/period)
    return max(abs(il[t>=start])),max(avg),int(np.argmax(avg))+1


def runner():
    setting={}
    def deck(*args):
        return build(*args,**setting)
    run=sim.engine(deck,damped=False,extra_metrics=metrics)
    def evaluate(vin,load,leak,edge,charge,watts,dcr,independent,gain,offset,voltage,tau,cycles,step=1,cn=47):
        args=(vin,load,leak,edge,charge,step,0,0,0,cn)
        setting.update(watts=watts,dcr=dcr,independent=independent,gain=gain,offset=offset,
                       voltage=voltage,tau=tau,cycles=cycles)
        return [*args,*run(args),watts,dcr,int(independent),gain,offset,voltage,tau,cycles]
    return evaluate


POINTS=((115,3,200,.75),(125,2,20,1.25),(125,3,20,1.25))
LOADS=(34,300,375)


def cases(group):
    if group=="compare":
        for load,point,dcr,independent in product(LOADS,POINTS,(.21,.28,.35),(False,True)):
            vin,leak,edge,q=point
            yield (vin,load,leak,edge,q,300,dcr,independent,1,0,1,.1 if independent else 0,6)
    elif group=="buffer":
        # 47 nF at the head plus a hypothetical board-side 100 nF +/-10%.
        # Selected joint error signs and paired gain/DCR cases, not a full factorial.
        for load,point,sign,tau,extra in product(LOADS,POINTS,(-1,1),(.1,.5),(90,110)):
            vin,leak,edge,q=point
            yield (vin,load,leak,edge,q,280,.21 if sign<0 else .35,True,
                   1+.02*sign,.01*sign,1+.005*sign,tau,6,1,47+extra)
    elif group=="reserve":
        # Paired offset and gain signs, with independent voltage gain and lag.
        for load,point,dcr,sign,vg,tau in product(LOADS,POINTS,(.21,.35),(-1,1),(.995,1.005),(.1,.5)):
            vin,leak,edge,q=point
            yield (vin,load,leak,edge,q,280,dcr,True,1+.02*sign,.01*sign,vg,tau,6)
    else:
        raise ValueError(group)


def save(group,rows):
    with (BASE/("sense_"+group+".csv")).open("w",newline="") as file:
        writer=csv.writer(file,lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows([[f"{v:.9g}" for v in row] for row in rows])


def selected(buffer=False):
    # For each load extend the rows with the largest head voltage, cycle power,
    # or current. Repeat at a finer step as a separate numerical check.
    with (BASE/("sense_buffer.csv" if buffer else "sense_reserve.csv")).open() as stream:
        pool=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(stream)]
    if len(pool)!=(72 if buffer else 144):
        raise ValueError("Run the reserve study first")
    for load in LOADS:
        sub=[r for r in pool if r["ohm"]==load]
        unique={}
        for key in ("head_V","worst_cycle_W","load_peak_A","L1_peak_A"):
            row=max(sub,key=lambda r:r[key])
            args=tuple(row[k] for k in ("vin","ohm","leak_x","edge_ns","charge_x","target_W","DCR_ohm",
                                        "independent","gain","offset_A","voltage_gain","tau_us"))
            unique[(*args,row["head_nF"])]=None
        for args in unique:
            yield (*args[:-1],60,1,args[-1])
            yield (*args[:-1],6,.25,args[-1])


def export_case(row, filename):
    vin,load,l,e,q,dt,cs,rs,lead,cn=row[:10]
    watts,dcr,independent,gain,offset,vg,tau,cycles=row[-8:]
    src=build(vin,load,l,e,q,dt,cs,rs,lead,cn,watts=watts,dcr=dcr,independent=bool(independent),
              gain=gain,offset=offset,voltage=vg,tau=tau,cycles=cycles)
    (BASE/filename).write_text(src+"\n",encoding="ascii")


def endurance():
    # Pick the largest six-cycle power for each resistive load.
    with (BASE/"sense_buffer.csv").open() as f:
        data=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    for load in LOADS:
        r=max((x for x in data if x["ohm"]==load),key=lambda x:x["worst_cycle_W"])
        keys=("vin","ohm","leak_x","edge_ns","charge_x","target_W","DCR_ohm",
              "independent","gain","offset_A","voltage_gain","tau_us")
        yield (*(r[k] for k in keys),180,1,int(r["head_nF"]))


def sweep(group):
    run=runner()
    rows=[]
    picks={"extended":False,"buffer_extended":True}
    inputs = selected(picks[group]) if group in picks else cases(group)
    if group=="endurance":
        inputs=endurance()
    for case in inputs:
        rows.append(run(*case))
        if len(rows)%9==0:
            print(group,len(rows),"max head and worst-cycle power",max(r[15] for r in rows),
                  max(r[25] for r in rows),flush=True)
    save(group,rows)
    if group in ("compare","buffer"):
        export_case(max(rows,key=lambda r:r[25]),"sense_"+group+".cir")


if __name__=="__main__":
    for name in sys.argv[1:] or ["compare","reserve","extended","buffer","buffer_extended","endurance"]:
        sweep(name)
