"""Lower bound on the first cycle after an unknown load change.
Assume the head retains its series inductance and remains connected to a
nonnegative voltage. Ideal zero input *immediately* after the change is
the fastest possible decay in that class, independent of regulator tuning.
Also screen a hypothetical head transfer that diverts current away from
the load after an assumed latency. No physical switching hardware implied.
"""
import csv
from pathlib import Path

import numpy as np
from averaged import FS, solve

ROOT=Path(__file__).resolve().parents[1]
HEADER=("vin initial_ohm final_ohm L1_mH total_nF head_mH sense_sign delay_cycles "
        "head_A board_V first_cycle_floor_W instant_W stored_head_mJ "
        "latency_us event_cycle_W rolling_W current_A").split()


def study(substeps):
    x,j0,v0=solve(substeps,prestep=True)
    _,r0,r1,_,_,hm,_,_,_=x.T
    h=hm*.001
    period=1/FS
    rate=(r1+.62)/h
    floor=r1*j0*j0*(-np.expm1(-2*rate*period))/(2*rate*period)
    out=[]
    # Separate sensitivity: hold the bank stiff during the brief response,
    # then assume all current is commutated into a separate energy sink.
    # Compare an event-aligned cycle with a sliding window containing the
    # preceding operating point. This is not the switching waveform.
    inf=v0/(r1+.62)
    d=j0-inf
    for lag in (.25,.5,1,2):
        dt=lag*1e-6
        area=inf**2*dt - 2*inf*d*np.expm1(-rate*dt)/rate - d*d*np.expm1(-2*rate*dt)/(2*rate)
        watts=r1*area/period
        # Check the window ending just before transfer. Treat preceding
        # current as constant for the fraction before the disturbance.
        window=watts+r0*j0*j0*(1-dt/period)
        peak=np.maximum(j0,inf+d*np.exp(-rate*dt))
        out.append(np.column_stack((x[:,:8],j0,v0,floor,r1*j0**2,500*h*j0**2,
                                    np.full(len(x),lag),watts,window,peak)))
    return np.vstack(out)


if __name__=="__main__":
    a=study(16)
    b=study(32)
    if not np.isfinite(b).all() or not np.array_equal(a[:,10]>300,b[:,10]>300):
        raise ArithmeticError("First-period result is resolution-sensitive")
    for lag in (.25,.5,1,2):
        g=b[b[:,13]==lag]
        print(lag,len(g),"passive floor >300W",sum(g[:,10]>300),
              "transfer beyond event W / window W / A",sum(g[:,14]>300),
              sum(g[:,15]>300),sum(g[:,16]>3),"max",g[:,14:].max(0))
    with (ROOT/"checks/head-step.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(HEADER)
        w.writerows([[f"{x:.10g}" for x in row] for row in b])
