"""Disconnect without an assumed external shutdown. Model-only failure tests."""
from itertools import product
import sys
from multiprocessing import get_context

import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq

from cable import ROOT, rows, save
from loaded import circuit, sim, replace, KEYS

# The disconnected head is retained as a separate floating-load calculation
# solely for the inherited ngspice vector interface. No branch ties it to
# 'board'. Only board-side quantities are reported here.
def open_deck(*args):
    src = circuit(*args)
    start, end = src.index("Lcable "), src.index("Chead ")
    src = src[:start] + src[end:]
    return replace(src, "Lfilm board", "Cterminal board 0 5n ic="+
                   src.split("Cfilm fo 0 ")[1].split("ic=")[1].splitlines()[0]+"\nLfilm board")

def evaluate(vector, args):
    time = vector("time")
    vb = vector("v(board)")
    il = vector("i(l1)")
    def first(hit):
        idx = np.flatnonzero(hit)
        return time[idx[0]]*1e6 if len(idx) else -1
    return [vb[0],max(vb),max(abs(il)),first(vb>340),first(abs(il)>4),vb[-1]]

def init():
    global run
    run=sim.engine(open_deck,damped=False,extra_metrics=evaluate)

def one(a):
    return [*a,*run(a)[-6:]]

def sweep():
    records=rows("limited")+rows("spread")
    picks=[]
    for load in (34,300,375):
        sub=[r for r in records if r["ohm"]==load]
        for metric in ("L1_peak_A","board_V","worst_cycle_W"):
            case=max(sub,key=lambda x:x[metric])
            args=[case[k] for k in KEYS]
            args[5:7]=[2,180]
            if args not in picks:
                picks.append(args)
    with get_context("spawn").Pool(3,initializer=init) as pool:
        data=pool.map(one,picks)
    cols=" ".join(KEYS)+" start_V peak_V peak_A above_340_us above_4A_us last_V"
    save("no-trip",cols,data)
    worst=max(data,key=lambda x:x[-5])
    (ROOT/"checks"/"no-trip.cir").write_text(open_deck(*worst[:-6])+"\n",newline="\n")
    print("Open, controller still running",[(r[1],*r[-6:]) for r in data])

def stuck():
    # Separate loss of modulation. Ignore the leading-edge ESL transient,
    # end at the first rating or voltage breach, never extrapolate saturation.
    records=rows("limited")+rows("spread")+rows("extended")
    data=[]
    for load,l_mh,cn in product((34,300,375),(1.76,2.64),(2090,4180,4620)):
        sub=[r for r in records if r["ohm"]==load]
        v=max(r["board_V"] for r in sub)
        i=max(r["L1_peak_A"] for r in sub)
        l,c=l_mh*1e-3,cn*1e-9
        a=np.array([[-.21/l,-1/l,437.5/l],[1/c,-1/(495000*c),0],[0,0,0.]])
        def state(t):
            return (expm(a*(t*1e-6)) @ [i,v,1])[:2]
        def margin(t):
            amps,volts=state(t)
            return min(4-amps,340-volts)
        # First bracket before any failed assumption.
        lo=0
        while margin(lo+1)>0 and lo<150:
            lo+=1
        t=brentq(margin,lo,lo+1)
        data.append([load,l_mh,cn,v,i,t,*state(t)])
    save("stuck","load_ohm L1_mH bank_nF start_V start_A first_limit_us amps volts",data)
    print("Constant secondary, first limit us",min(r[5] for r in data))

if __name__=="__main__":
    stuck()
    sweep()
