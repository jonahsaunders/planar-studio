"""Hypothetical independent cable-current dropout after an established load.
No sensing electronics are on this board. Never qualify startup with this model.
"""
from multiprocessing import get_context
from math import log
import numpy as np

from cable import rows, save, ROOT
from loaded import KEYS, circuit, replace, sim
import interlock

def cable_monitor(*args):
    src=circuit(*args)
    # Downstream of both film capacitors. The existing L1 observation
    # includes current charging the local bank and cannot substitute.
    return replace(src,".save v(board)",".save i(Lcable) v(board)")

def present(vec,args):
    t=vec("time")
    i=vec("i(lcable)")[t>=250e-9]
    return [min(i),max(i)]

def init():
    global run
    run=sim.engine(cable_monitor,damped=False,extra_metrics=present)

def observe(args):
    return [*args,*run(args)[-2:]]

def metrics(vec,args):
    t=vec("time")
    v,i=vec("v(board)"),abs(vec("i(l1)"))
    return [max(v),max(i),v[-1],max(abs(vec("v(ctrl)")[t>interlock.cutoff*1e-6+1e-10]))]

def loss_init():
    global run
    run=sim.engine(interlock.driver,damped=False,extra_metrics=metrics)

def drop(job):
    case,lag=job
    # At a board-end break measured cable current drops to zero. A first-order
    # monitor starts at 4 A, with +2% gain, +20 mA offset, 0.20 A low corner.
    # Allow 1 us more to remove drive after the comparator crosses.
    delay=lag*log(4*1.02/(.20-.02))
    interlock.cutoff=delay+1
    args=[case[k] for k in KEYS]
    args[6]=20
    data=run(args)[-4:]
    return [*args,lag,delay,interlock.cutoff,*data],interlock.driver(*args)

if __name__=="__main__":
    # Duplicate the full limited and spread grids for cable current. The
    # analog monitor is outside the simulation and has no insertion loss.
    inputs=[tuple(r[k] for k in KEYS) for r in rows("limited")+rows("spread")]
    with get_context("spawn").Pool(6,initializer=init) as p:
        data=p.map(observe,inputs)
    save("connected"," ".join(KEYS)+" min_A max_A",data)
    print("Connected extrema",min(d[-2] for d in data),max(d[-1] for d in data),flush=True)
    with get_context("spawn").Pool(3,initializer=loss_init) as p:
        result=p.map(drop,[(r,t) for r in rows("no-trip") for t in (.1,.2,.5)])
    save("dropout"," ".join(KEYS)+" pole_us detect_us stop_us peak_V peak_A last_V residual_drive_V",
         [r for r,_ in result])
    worst,src=max((x for x in result if x[0][-7]<=.2),key=lambda x:x[0][-4])
    (ROOT/"checks"/"dropout.cir").write_text(src+"\n",newline="\n")
    print("Worst up to 0.2 us pole",worst)
