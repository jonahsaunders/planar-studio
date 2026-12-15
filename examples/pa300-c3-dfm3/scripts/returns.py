"""Repeat outlet cases with return paths and a diode before the head bank.
Hypothetical external additions only. The board itself lacks this circuitry.
"""
from multiprocessing import get_context

import numpy as np
from outlet import circuit, metrics, jobs, save, MODES, ROOT, sim, replace


def protected(*args):
    # Ease the contact conductance at first touch to avoid a discontinuous
    # derivative where the 180 degree event coincides with a drive edge.
    src = replace(circuit(*args),"100*v(short)","100*v(short)*v(short)*(3-2*v(short))")
    # shunt the stored choke energy at the head, prevent the remote capacitor
    # discharging back into the harness and return the series coil current
    # to the board if it reverses. Junction model is a sensitivity assumption.
    src = replace(src,"Rcable line h 0.12","""Rcable line headin 0.12
.model fast D(Is=2e-10 N=1.6 Rs=.055 )
Creverse headin h 40p
Cfree 0 h 40p
Creset sw board 40p
Dreverse headin h fast
Dfree 0 h fast
Dreset sw board fast""")
    return replace(src,".save i(Vfeed)",".save v(headin) i(Vfeed)")


def readings(vec,args):
    y=metrics(vec,args)
    v,h=vec("v(headin)"),vec("v(h)")
    if not np.isfinite([v,h]).all():
        raise ArithmeticError("bad diode voltage")
    return [*y,max(abs(h)),max(h-v)]


def init():
    global run
    run=sim.engine(protected,damped=False,extra_metrics=readings)


def solve(job):
    c,r,m,phase,l,delay,step,_=job
    return [r,c["bank_nF"],MODES.index(m),phase,l,delay,step,*run(job)[-14:]]


if __name__=="__main__":
    tasks=list(jobs())
    with get_context("spawn").Pool(4,initializer=init) as pool:
        data=[]
        for i,row in enumerate(pool.imap(solve,tasks)):
            data.append(row)
            if i%13==12:
                print("complete",i+1,flush=True)
    save("return-paths","ohm bank_nF mode phase_deg feed_uH delay_us step_ns open_us board_V choke_A "
         "port_V switch_V feed_A series_A reverse_A fault_A delivered_mJ late_feed_A late_source_V "
         "abs_head_V reverse_diode_V",data)
    sample=next(j for j in tasks if j[1]==375 and j[0]["bank_nF"]==4180 and j[6]==.5)
    (ROOT/"checks/return-paths.cir").write_text(protected(*sample)+"\n",newline="\n")
    for k,m in enumerate(MODES):
        a=np.array([r[7:] for r in data if r[2]==k])
        print(m,len(a),np.round(a.max(0),5))
