"""Offline load-side breaker architecture screen for PA300.
No gate signals, live I/O, hardware selection or fabrication authority.
States are control-cycle averaged, with continuous head and bank energy.
"""
from itertools import product
from pathlib import Path
import csv
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
F=130000
T=1/F
LOADS=(34,300,375)
MODES=('limited','single_path','late','no_dump','welded','unchanged_request','no_break')
DWELLS=(-1,1,2,4,8,16,32,64)

def cases():
    return np.array([r for r in product(LOADS,LOADS,DWELLS,(115,125),(1.76,2.64),
                      (4180,4620),(1.125,1.875),(-1,1),(0,1))
                     if r[0]!=r[1] or r[2]==-1],dtype=float)


def simulate(x,mode,steps):
    r0,r1,dwell,vin,l1,cn,lh,sign,lag=x.T
    # The existing 47 nF remains at the head, downstream of the switch.
    # Include a sensitivity on both the assumed series feed choke and head C.
    bus=240-vin
    L,C,H=l1*1e-3,cn*1e-9,lh*1e-3
    cable=(68*(1+sign*.2)+.5)*1e-6
    ch=47e-9*(1+sign*.1)
    dt=T/steps
    # Regulated steady pre-event candidates. No assumption of full-power
    # operation at a low impedance. Signed errors scale the starting point.
    high = mode=='unchanged_request'
    imax, watts, vlim = (2.90,286,310) if high else (1.03,270,310)
    j=np.minimum.reduce([np.full_like(r0,imax),np.sqrt(watts/r0),vlim/(r0+.62)])*(1+.01*sign)
    v=j*(r0+.5)
    g=1/495000+2/260000
    out=j+v/50000
    rb=.4
    bank=v+rb*out
    i=out+g*bank
    p0=j*j*r0
    # Freeze the pre-event averaged drive until the source responds.
    # Solve the stage equilibrium from C3 averaged.py for the initial duty.
    duty=(bank+1.8+.42*i)/(3.5*bus-1.8-(3.124875+.35-.42)*i)
    source=(3.5*bus-1.8)*duty-1.8
    resistance=.42+(3.124875+.35-.42)*duty
    if (duty>.8).any() or (duty<.05).any():raise ValueError("Initial state out of duty range")
    tdetect=np.full(len(x),np.inf)
    lagtime=(.35+.4*lag)*1e-6
    if mode=='single_path':lagtime+=.25e-6
    if mode=='late':lagtime+=4e-6
    rdump=20. if mode=='single_path' else 10.
    # Estimate the feed current and voltage difference at the terminals.
    # Trip is not allowed to use load, dwell time or the imposed event.
    win=np.tile(p0/steps,(steps,1))
    rolling=p0.copy()
    maxcycle=p0.copy(); maxrolling=p0.copy()
    ib=i.copy(); peak=j.copy(); volts=bank.copy(); port=v.copy(); feed=out.copy()
    cycle=np.zeros(len(x)); loss=np.zeros(len(x)); dumpi=np.zeros(len(x))
    # Simulation horizon covers the latest return plus 32 more periods.
    for tick in range(96*steps):
        t=tick*dt
        k=tick%steps
        load=np.where((dwell<0)|(tick<dwell*steps),r1,r0)
        detect=(out*(1+.02*sign)>1.16)|(abs(bank-v)>1.8+.2*sign)|(bank>325+3*sign)
        tdetect=np.where(detect,np.minimum(tdetect,t),tdetect)
        source_off=t>=tdetect+lagtime+1e-6
        opened=(t>=tdetect+lagtime)&(mode not in ('welded','no_break'))
        dump=opened & (t>=tdetect+lagtime+.25e-6)&(mode!='no_dump')
        # No simultaneous shunt on a welded switch is assumed here.
        # The no_break control also ignores the upstream request.
        if mode=='no_break':source_off=np.zeros(len(x),dtype=bool)
        supply=np.where(source_off,-1.8,source)
        r=np.where(source_off,.42,resistance)
        def rate(a,b,c,d,e):
            # ideal freewheel diodes on the feed and head. Suppress reverse
            # current in the feed only after the input opens.
            return ((supply-b-r*a)/L,
                    (a-g*b-np.where(opened,0,c))/C,
                    (np.where(opened,-.9,b)-d-rb*c)/cable,
                    (c-e-d/50000-np.where(dump,d/rdump,0))/ch,
                    (d-(load+.5)*e)/H)
        def advance(rates,h):
            aa,bb,cc,dd,ee=rates
            return (np.maximum(0,i+h*aa),bank+h*bb,
                    np.where(opened,np.maximum(0,out+h*cc),out+h*cc),
                    np.maximum(0,v+h*dd),j+h*ee)
        mid=advance(rate(i,bank,out,v,j),dt/2)
        i,bank,out,v,j=advance(rate(*mid),dt)
        sample=load*mid[4]**2/steps
        rolling+=sample-win[k]
        win[k]=sample
        cycle+=sample
        if k==steps-1:
            maxcycle=np.maximum(maxcycle,cycle)
            cycle.fill(0)
        maxrolling=np.maximum(maxrolling,rolling)
        loss+=np.where(dump,mid[3]**2/rdump,0)*dt
        dumpi=np.maximum(dumpi,np.where(dump,mid[3]/rdump,0))
        ib=np.maximum(ib,i);peak=np.maximum(peak,abs(j));feed=np.maximum(feed,abs(out))
        volts=np.maximum(volts,bank);port=np.maximum(port,v)
    y=np.column_stack([p0,volts,port,ib,peak,feed,maxcycle,maxrolling,
                       np.where(np.isfinite(tdetect),tdetect*1e6,-1),dumpi,1000*loss])
    if not np.isfinite(y).all():raise ArithmeticError('Unbounded response')
    return y


def flags(y):
    return (y[:,1]>340)|(y[:,2]>340)|(y[:,3]>=4)|(y[:,4]>3)|(y[:,6]>300)|(y[:,7]>300)



def sweep():
    x=cases()
    if x.shape!=(3264,9) or len(np.unique(x,axis=0))!=3264:raise ValueError('grid')
    keys,group=np.unique(x[:,:3],axis=0,return_inverse=True)
    group=group.ravel()
    rows=[]
    for mode in MODES:
        a=simulate(x,mode,128)
        b=simulate(x,mode,256)
        violation=flags(a)|flags(b)
        changed=x[:,0]!=x[:,1]
        if np.any(violation & ~changed) or np.any((b[:,8]>=0)&~changed):
            # A full request intentionally exceeds the proposed trip at 34 ohms.
            if mode!='unchanged_request':raise ValueError('nuisance trip')
        for i,(r0,r1,dwell) in enumerate(keys):
            mask=group==i
            if sum(mask)!=64:raise ValueError('missing corner')
            y=np.maximum(a[mask],b[mask])
            rows.append([mode,r0,r1,dwell,len(y),sum(violation[mask]),
                         sum(flags(a[mask])!=flags(b[mask])),
                         sum((a[mask,8]<0)|(b[mask,8]<0)),min(y[:,0]),*y.max(0)])
        print(mode,'single',sum(violation&changed&(x[:,2]<0)),
              'rapid',sum(violation&(x[:,2]>0)),'resolution changes',sum(flags(a)!=flags(b)),
              'no response',sum((b[:,8]<0)&changed),'max',np.round(np.maximum(a,b).max(0),4),flush=True)
        if mode in ('late','welded','no_dump','no_break','unchanged_request') and not violation.any():
            raise ValueError('missing failure control')
        if mode=='limited' and (violation.any() or np.any((b[:,8]<0)&changed)):
            raise ValueError('limited sensitivity failed')
    with (ROOT/'evidence/limiter.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(('mode initial_ohm final_ohm return_cycles cases failed unstable no_response '
                    'initial_min_W initial_max_W bank_V head_V choke_A head_A feed_A aligned_W '
                    'rolling_W detect_us dump_A dump_mJ').split())
        for row in rows:
            w.writerow([row[0]]+[f'{n:.10g}' for n in row[1:]])


if __name__=='__main__':
    sweep()
