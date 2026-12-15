"""PA300 C3 low-frequency averaged study. No device I/O or firmware.
Model the larger C3 bank and a sampled regulator without known load resistance.
All limits use simulated values including startup. No switching stress prediction.
"""
import csv
from itertools import product
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FS = 130000
N = ("vin initial_ohm final_ohm L1_mH total_nF head_mH sense_sign delay_cycles planned_pause "
     "peak_V peak_A peak_head_A peak_W final_W final_V final_A first_limit_ms").split()


def target(v, t):
    # Power and current requests are intentionally below the design limits.
    # A bus-voltage taper takes priority at light load. No resistance input.
    return np.minimum.reduce([np.minimum(2.90, t*350),
                              286 / np.maximum(v, 1), np.maximum(0, (315-v)*.35)])


def solve(substeps, prestep=False):
    # Cold start followed by an input voltage step at 12 ms and a load step at
    # 23 ms. The diagonal cases hold the same resistor for the whole test.
    x = np.array(list(product((115,125),(34,300,375),(34,300,375),
                              (1.76,2.64),(4227,4667),(1.125,1.875),(-1,1),(0,1),(0,1))))
    x = x[(x[:,1]!=x[:,2]) | (x[:,-1]==0)]
    vin, r0, r1, lm, cn, hm, sign, delay, planned = x.T
    l, c, h = lm*.001,cn*1e-9,hm*.001
    dt = 1/(FS*substeps)
    i, v, j, pending, peakv, peaki, peakj, peakp, last = np.zeros((9,len(x)))
    first = np.full(len(x),-1.)
    # Model symmetric drive and continuous current using one unipolar averaged
    # stage. Clamp freewheel reversal at zero. Include the nominal series
    # terms from loaded.cir and the 47 nF head on the board for low frequencies.
    for n in range(36*130):
        if prestep and n == 23*130:
            take = (r0!=r1) & (planned==0)
            return x[take], j[take], v[take]
        bus = vin if n < 12*130 else 240-vin
        r = r0 if n < 23*130 else r1
        sensed_v = v*(1+sign*.005)
        sensed_i = i*(1+sign*.02)+sign*.01
        # Experimental pause before a *known* load change. It cannot prevent
        # an unannounced impedance change. No reconnect authorization.
        elapsed = np.where((planned>0) & (n>=14*130), max(0,(n-24*130)/FS),n/FS)
        ref = target(sensed_v, elapsed)
        volts = sensed_v+1.8+3.5*ref+90*(ref-sensed_i)
        request = np.clip(np.rint(577*volts/(3.5*bus)),0,461)/577
        request = np.where((ref>0) & (request>=29/577), request, 0.)
        duty = np.where(delay, pending, request)
        pending = request
        supply = (3.5*bus-1.8)*duty-1.8
        series = .42+(3.124875+.35-.42)*duty
        def slope(a,b,d):
            return ((supply-b-series*a)/l, (a-d-b*(1/495000+1/50000))/c,
                    (b-(r+.62)*d)/h)
        power = 0.
        for _ in range(substeps):
            a,b,d = slope(i,v,j)
            im = np.maximum(0,i+dt*a/2)
            jm = j+dt*d/2
            a,b,d = slope(im,v+dt*b/2,jm)
            i = np.maximum(0,i+dt*a)
            v = v+dt*b
            j = j+dt*d
            power += r*jm**2/substeps
            peakv = np.maximum(peakv,abs(v))
            peaki = np.maximum(peaki,i)
            peakj = np.maximum(peakj,abs(j))
        peakp = np.maximum(peakp,power)
        excess = (peakv>340)|(peakp>300)|(peakj>3)|(peaki>=4)
        first = np.where((first<0)&excess,n/130,first)
        if n>=35*130:
            last += power/130
    results = np.column_stack((x,peakv,peaki,peakj,peakp,last,v,j,first))
    if not np.isfinite(results).all():
        raise ArithmeticError("invalid integration")
    return results


if __name__=="__main__":
    a = solve(16)
    b = solve(32)
    if not np.array_equal(a[:,-1]<0,b[:,-1]<0):
        raise ArithmeticError("time-step dependent pass/fail")
    for m in [b[:,1]==b[:,2],(b[:,1]!=b[:,2])&(b[:,8]==0),b[:,8]==1]:
        print(sum(m),sum(b[m,-1]>=0),"out of bounds. Max V/A/head A/W",b[m,9:13].max(0),
              "final W",b[m,13].min(),b[m,13].max())
    print("step difference V/A/A/W/W",abs(a[:,9:14]-b[:,9:14]).max(0))
    with (ROOT/"checks/averaged.csv").open("w", newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(N)
        w.writerows([[f"{x:.10g}" for x in row] for row in b])
