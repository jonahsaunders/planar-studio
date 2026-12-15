"""Model-only energy constraint study on the unchanged C3 stage plus G1 taps.
The reduced-energy candidate is a separate sensitivity test. No hardware I/O.
"""
import csv
from pathlib import Path
from itertools import product
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FS = 130000
LOADS = (34, 300, 375)
HEADER = "mode initial_ohm step_ohm return_cycles cases aligned_fail any_fail resolution_disagreements peak_V choke_A head_A cycle_W rolling_W initial_min_W initial_max_W"


def solve(steps):
    # Same 64 nuisance corners per transition as C3 averaged.py. No guard
    # action is credited. Both dividers load the board in all three modes.
    grid = np.array(list(product(range(3), LOADS, (115,125), (1.76,2.64),
                                 (4227,4667), (1.125,1.875), (-1,1), (0,1))))
    mode, start, vin, lm, cn, hm, sign, delay = grid.T
    l, c, h = lm*.001, cn*1e-9, hm*.001
    g = 1/495000 + 1/50000 + 2/260000
    dt = 1/(FS*steps)
    i,v,j,pending,vm,im,jm,wm,roll,initial = np.zeros((10,len(mode)))
    window = np.zeros((steps,len(mode)))
    # Do not let the controller read the resistance or time of the step.
    def cycle(n,r):
        nonlocal i,v,j,pending,vm,im,jm,wm,roll,window
        bus = vin if n < 12*130 else 240-vin
        sv = v*(1+sign*.005)
        si = i*(1+sign*.02)+sign*.01
        ref = np.minimum.reduce([imax, np.maximum(0,(vmax-sv)*slope),
                                 286/np.maximum(sv,1)])
        ref = np.minimum(ref, n/FS*350)
        volts = sv+1.8+3.5*ref+90*(ref-si)
        request = np.clip(np.rint(577*volts/(3.5*bus)),0,461)/577
        request = np.where((ref>0) & (request>=29/577),request,0.)
        duty = np.where(delay, pending, request)
        pending = request
        supply = (3.5*bus-1.8)*duty-1.8
        series = .42+(3.124875+.35-.42)*duty
        # Vectorised midpoint quadrature incl. every crossing window.
        p = np.zeros_like(i)
        rolling = window.sum(axis=0)
        for k in range(steps):
            a = np.maximum(0, i+.5*dt*(supply-v-series*i)/l)
            b = v+.5*dt*(i-j-v*g)/c
            d = j+.5*dt*(v-(r+.62)*j)/h
            i = np.maximum(0, i+dt*(supply-b-series*a)/l)
            v = v+dt*(a-d-b*g)/c
            j = j+dt*(b-(r+.62)*d)/h
            if np.any(v < -.001):
                raise ArithmeticError("Reverse voltage exceeds model scope")
            vm = np.maximum(vm,v)
            im = np.maximum(im,i)
            jm = np.maximum(jm,abs(j))
            sample = r*d*d/steps
            p += sample
            rolling += sample-window[k]
            roll = np.maximum(roll,rolling)
            window[k] = sample
        wm = np.maximum(wm,p)
        return p
    imax = np.choose(mode.astype(int), [2.9,1.25,1.20])
    vmax = np.choose(mode.astype(int), [315.,100.,58.])
    slope = np.choose(mode.astype(int), [.35,.07,.06])
    # Warm up once per distinct prehistory, including cold start and bus step.
    for n in range(23*130):
        p = cycle(n,start)
        if n>=22*130:
            initial += p/130
    # Include indefinite changes and short excursions reverting to the
    # original value. Dwell lengths are whole switching periods.
    events = np.array(list(product(LOADS,(-1,1,2,4,8,16,32,64))))
    idx = np.repeat(np.arange(len(start)),len(events))
    change,dwell = np.tile(events,(len(start),1)).T
    take = (start[idx]!=change) | (dwell<0)
    idx,change,dwell = idx[take],change[take],dwell[take]
    mode,start,vin,l,c,h,sign,delay,imax,vmax,slope,i,v,j,pending,vm,im,jm,wm,roll,initial = (
        z[idx] for z in (mode,start,vin,l,c,h,sign,delay,imax,vmax,slope,i,v,j,pending,vm,im,jm,wm,roll,initial))
    window = window[:,idx]
    for k in range(650):
        cycle(23*130+k,np.where((dwell<0)|(k<dwell),change,start))
    flags = (vm>340)|(im>=4)|(jm>3)|(wm>300)|(roll>300)
    result = np.column_stack([mode,start,change,dwell,flags,vm,im,jm,wm,roll,initial])
    if not np.isfinite(result).all() or len(result)!=9792:
        raise ValueError("Incomplete load study")
    return result


def report(a,b):
    if not np.array_equal(a[:,:4],b[:,:4]):
        raise ArithmeticError("Inconsistent case grid")
    # Fail a case if either resolution violates the limit. Keep raw
    # disagreements visible even when the two maxima agree closely.
    unstable = a[:,4]!=b[:,4]
    print('classification disagreements',int(unstable.sum()))
    print('max timestep differences',abs(a[:,5:]-b[:,5:]).max(0))
    b[:,4:10] = np.maximum(a[:,4:10], b[:,4:10])
    keys, rows = np.unique(b[:,:4],axis=0,return_inverse=True)
    rows = rows.ravel()
    data=[]
    for k,key in enumerate(keys):
        group=b[rows==k]
        aligned = (group[:,5]>340)|(group[:,6]>=4)|(group[:,7]>3)|(group[:,8]>300)
        data.append([*map(int,key),len(group),int(aligned.sum()),int(group[:,4].sum()),
                     int(unstable[rows==k].sum()),*group[:,5:10].max(0),
                     group[:,10].min(), group[:,10].max()])
    for mode in range(3):
        for label,take in [('single',b[:,3]<0),('return',b[:,3]>0)]:
            batch=b[take & (b[:,0]==mode) & (b[:,1]!=b[:,2])]
            print(mode,label,len(batch),int(batch[:,4].sum()),batch[:,5:].max(0))
    with (ROOT/'evidence'/'energy.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(HEADER.split())
        w.writerows([[f'{x:.10g}' for x in row] for row in data])


if __name__=='__main__':
    report(solve(32),solve(64))
