"""Offline only. Does a latched independent trip have an adequate timing budget?
No circuit or RP2350 implementation. No real interlock is claimed.
"""
from itertools import product
from multiprocessing import get_context
from math import sqrt
import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq

from cable import rows, save, ROOT
from loss import open_deck
from loaded import sim, KEYS, replace

def forced():
    data=[]
    for r,vt,it,lag in product(rows("stuck"),(320,322,325,328),(3.4,3.6),(.5,1,2,5)):
        load,lm,cn,v,i=(r[k] for k in ("load_ohm","L1_mH","bank_nF","start_V","start_A"))
        l,c=lm*1e-3,cn*1e-9
        a=np.array([[-.21/l,-1/l,437.5/l],[1/c,-1/(495000*c),0],[0,0,0.]])
        def state(t):
            return (expm(a*(t*1e-6))@[i,v,1])[:2]
        def margin(t):
            amps,volts=state(t)
            return min(it-amps,vt-volts)
        trip=brentq(margin,0,r["first_limit_us"])
        amps,volts=state(trip+lag)
        # A lossless energy ceiling after complete source removal. Invalid
        # above the 4 A choke limit. Includes neither cable nor ESL.
        ceiling=sqrt(volts**2+l/c*amps**2)
        data.append([load,lm,cn,vt,it,lag,trip,amps,volts,ceiling])
    save("interlock","load_ohm L1_mH bank_nF trip_V trip_A latency_us detect_us stop_A stop_V ceiling_V",data)
    for lag in (.5,1,2,5):
        sub=[r for r in data if r[3]<=322 and r[5]==lag]
        print("Forced",lag,len(sub),max(r[7] for r in sub),max(r[9] for r in sub),flush=True)

def driver(*args):
    src=open_deck(*args)
    if cutoff is None:
        return src
    # A two-pass event replay models a latching, independent inhibit. Use
    # the first threshold crossing from the unmodified run, regardless of
    # the time at which the cable opened. Model a final 20 ns fall.
    t=cutoff*1e3
    off=f"""Vpermit permit 0 PWL(0 1 {t-20:.8f}n 1 {t:.8f}n 0)
Bdrive ctrl 0 v={{v(permit)*"""
    return replace(src,"Bdrive ctrl 0 v={",off).replace(".save v(board)",".save v(ctrl) v(board)")

def metrics(vec,args):
    t=vec("time")*1e6
    v,i=vec("v(board)"),abs(vec("i(L1)"))
    indices=np.flatnonzero((v>=threshold)|(i>=3.6))
    detect=t[indices[0]] if len(indices) else -1
    post=max(abs(vec("v(ctrl)")[t>cutoff+1e-4])) if cutoff is not None else -1
    return [detect,max(v),max(i),v[-1],post]

def init():
    global run
    run=sim.engine(driver,damped=False,extra_metrics=metrics)

def test(job):
    global cutoff,threshold
    row,threshold=job
    args=[row[k] for k in KEYS]
    cutoff=None
    detect,base,*_=run(args)[-5:]
    if abs(base-row["peak_V"])>.01:
        raise ArithmeticError((base,row["peak_V"]))
    if detect<0:
        # Absence of a shutdown is important evidence. Keep this case.
        return [*args,threshold,base,-1,-1,base,row["peak_A"],row["last_V"],-1],None
    cutoff=detect+1
    seen,peak,current,last,drive=run(args)[-5:]
    if abs(seen-detect)>.01 or drive>1e-5:
        raise ArithmeticError((detect,seen,drive))
    return [*args,threshold,base,seen,cutoff,peak,current,last,drive],driver(*args)

def switched():
    with get_context("spawn").Pool(4,initializer=init) as pool:
        result=pool.map(test,product(rows("no-trip"),(320,322)))
    save("latched"," ".join(KEYS)+" trip_V raw_peak_V detect_us stop_us peak_V peak_A last_V residual_drive_V",
         [r for r,_ in result])
    worst,deck=max((pair for pair in result if pair[1]),key=lambda pair:pair[0][-4])
    (ROOT/"checks"/"latched.cir").write_text(deck+"\n",newline="\n")
    print("Switched",len(result),"latched",sum(bool(d) for r,d in result),"highest",worst[-4])

if __name__=="__main__":
    forced()
    switched()
