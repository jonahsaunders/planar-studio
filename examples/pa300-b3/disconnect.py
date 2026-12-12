"""Offline cable-open study. All external clamps and discharge paths are hypothetical."""
import csv
from itertools import product
from math import log
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

BASE=Path(__file__).resolve().parent
FIELDS="initial_V initial_A L1_mH residual_nF knee_V drive_us dump_us peak_V peak_A peak_dump_A zero_us D8_mJ dump_mJ remaining_mJ source_mJ resistive_mJ initial_mJ balance_nJ"


def transient(volts,amps,l_mh,c_nf,knee,drive_us,dump_us,*,method="BDF",refine=False,
              rise_us=0., threshold=325., dump_r=2., limit=1e6, dcr=.35):
    # The load cable separates at the board. No head choke, capacitor, load or
    # return path remains across the inlet. Only the stated local capacitance remains.
    l,c=l_mh*1e-3,c_nf*1e-9
    r=(567-knee)/53.4
    state=np.array([amps,volts,0.,0.,0.,0.])
    initial=.5*l*amps**2+.5*c*volts**2
    peak_i,peak_v,peak_shunt=amps,volts,0.
    # Separate solves at every change of topology. -1 means the extra path is absent.
    events=sorted({t for t in (0.,drive_us,dump_us,dump_us+rise_us,150.) if t>=0})
    def zero(t,y):
        return y[0]
    zero.terminal=True
    zero.direction=-1
    for begin,end in zip(events,events[1:]):
        active=0<=dump_us<=begin
        source=437.5 if begin<drive_us else 0.
        def diverted(t,v):
            if not active:
                return 0.
            scale=np.clip((1e6*t-dump_us)/rise_us,0,1) if rise_us else 1.
            return scale*np.minimum(limit,np.maximum(0,v-threshold)/dump_r)
        def rhs(t,y):
            i,v=y[:2]
            tvs=max(0,v-knee)/r
            shunt=diverted(t,v)
            return [(source-v-dcr*i)/l,(i-tvs-shunt)/c,tvs*v,shunt*v,source*i,dcr*i*i]
        sol=solve_ivp(rhs,(begin*1e-6,end*1e-6),state,events=zero,method=method,
                      max_step=(.1 if refine else .5)*1e-6,rtol=1e-9 if refine else 2e-7,
                      atol=[1e-10,1e-8,1e-13,1e-13,1e-13,1e-13])
        if not sol.success:
            raise ArithmeticError(sol.message)
        state=sol.y[:,-1]
        peak_v=max(peak_v,sol.y[1].max())
        peak_i=max(peak_i,sol.y[0].max())
        if active:
            peak_shunt=max(peak_shunt,max(diverted(sol.t,sol.y[1])))
        if len(sol.t_events[0]):
            break
    else:
        raise ArithmeticError("Choke did not reach zero")
    i,v,tvs,shunt,work,heat=state
    left=.5*c*v*v+.5*l*i*i
    residual=initial+work-tvs-shunt-heat-left
    if abs(residual)>5e-6*(initial+work):
        raise ArithmeticError((residual,initial,work))
    return [volts,amps,l_mh,c_nf,knee,drive_us,dump_us,peak_v,peak_i,peak_shunt,sol.t[-1]*1e6,
            tvs*1e3,shunt*1e3,left*1e3,work*1e3,heat*1e3,initial*1e3,residual*1e9]


def save(name,keys,data):
    with (BASE/(name+".csv")).open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(keys.split())
        w.writerows([[f"{x:.10g}" for x in row] for row in data])


def release_tail():
    # Separate passive RC limit with the source fully removed and no replenishment.
    # Do not count any unknown leakage or TVS conduction. No safe-access time is set.
    rows=[]
    for v,c_nf in [(125,2100),(437.5,.5),(437.5,5),(437.5,47),(437.5,100)]:
        for paths,resistance in product((1,2),(249000*.99,249000*1.01)):
            eq=4*resistance/paths
            tau=eq*c_nf*1e-9
            rows.append([v,c_nf,paths,resistance,eq,v*v/eq,tau,tau*log(10),tau*log(100)])
    save("decay","initial_V nF paths element_ohm equivalent_ohm initial_W tau_s tenth_s hundredth_s",rows)


def sweep():
    rows=[]
    for pair,l,c,knee,drive,dump in product(((103,3.12),(336,.9)),(1.76,2.2,2.64),(.5,5,47,100),
                                            (391,428.1),(0,2),(-1,.25,2)):
        rows.append(transient(*pair,l,c,knee,drive,dump))
    save("disconnect",FIELDS,rows)
    cross=[]
    for dump in (-1,.25,2):
        group=[r for r in rows if r[6]==dump]
        print("Delay, cases, above 340, peaks V/A/shunt A, TVS and shunt mJ",dump,len(group),
              sum(r[7]>340 for r in group),*[max(r[k] for r in group) for k in (7,8,9,11,12)])
        for k in (7,8,9,11,12):
            x=max(group,key=lambda r:r[k])
            y=transient(*x[:7],method="Radau",refine=True)
            cross.append([k,*x[:7],abs(x[7]-y[7]),abs(x[8]-y[8]),abs(x[9]-y[9]),abs(x[11]-y[11]),abs(x[12]-y[12])])
    save("disconnect_check","metric_index "+" ".join(FIELDS.split()[:7])+
         " delta_V delta_A delta_dump_A delta_D8_mJ delta_dump_mJ",cross)
    release_tail()


def coupled():
    # Bound each load using its own largest simulated voltage and L1 current.
    # They can occur at different times. Use both together for a stress test.
    with (BASE/"sense_buffer.csv").open() as f:
        records=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    if len(records)!=72:
        raise ValueError("Need the full buffer study")
    with (BASE/"sense_buffer_extended.csv").open() as f:
        records.extend({k:float(v) for k,v in row.items()} for row in csv.DictReader(f))
    results=[]
    cross=[]
    for load in (34,300,375):
        subset=[x for x in records if x["ohm"]==load]
        v=max(x["head_V"] for x in subset)
        i=max(x["L1_peak_A"] for x in subset)
        for l,c,delay,threshold,resistance in product((1.76,2.64),(90,110),(.25,.5,1,2,-1),(320,330),(1.9,2.1)):
            # The 47 nF head capacitor departs with the cable. Drive can continue
            # for 2 us. A fault-only, current-limited dump ramps up in 0.25 us.
            response=transient(v,i,l,c,428.1,2,delay,rise_us=.25,threshold=threshold,
                               dump_r=resistance,limit=5.,dcr=.21)
            results.append([load,threshold,resistance,*response])
    save("coupled","load_ohm threshold_V dump_ohm "+FIELDS,results)
    for delay in (.25,.5,1,2,-1):
        group=[x for x in results if x[9]==delay]
        for k in (10,11,12,15):
            x=max(group,key=lambda r:r[k])
            y=transient(*x[3:10],method="Radau",refine=True,rise_us=.25,
                        threshold=x[1],dump_r=x[2],limit=5.,dcr=.21)
            cross.append([k,*x[:10],*[abs(x[i]-y[i-3]) for i in (10,11,12,14,15)]])
        print("Cable-open delay, count, above 340, peak V, peak A, dump A and mJ",
              delay,len(group),sum(x[10]>340 for x in group),*[max(x[k] for x in group) for k in (10,11,12,15)])


    save("coupled_check","metric_index load_ohm threshold_V dump_ohm "+" ".join(FIELDS.split()[:7])+
         " delta_V delta_A delta_dump_A delta_D8_mJ delta_dump_mJ",cross)


if __name__=="__main__":
    sweep()
    coupled()
