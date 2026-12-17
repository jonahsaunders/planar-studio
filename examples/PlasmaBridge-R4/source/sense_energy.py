"""Hypothetical independent interruption, including magnetic energy. Offline only."""
import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from guard_energy import LF,RF,OPTIONS
from energy import HZ,LIMIT
from parts import ROOT,rows,require,save

OUT=ROOT/'R4S/review'
WAITS=(0,1,2,3,4,6,8,10,12,16,24,32)
INPUTS=sorted({(float(row['bank_initial_V']),float(row['ohm']),float(row['Lseries_mH']))
              for row in rows(ROOT/'review/bank-comparison.csv')})
CASES=[(*spec,i,pre) for spec,i,pre in product(INPUTS,(0.,1.5,3.),(False,True))]
V,R,L,I,PRE=map(np.array,zip(*CASES))
J=PRE*np.sqrt(230/R)
DRIVES={'off':0.,'persistent':125*3.5*.87}
# Both DC divider chains include the path from 5 V through the added bias and series pair.
DIV=258000+1/(1/2000+1/152200)
BIAS=5*2000/154200
G=1/495000+2/DIV
B=2*BIAS/DIV


def tail(j,r,lh,t):
    """Load joules in t seconds through an ideal continuation path after separation."""
    return .5*lh*j*j*(R/r)*(-np.expm1(-2*r*t/lh))


def sweep(cap,extra,dcr,drive,steps=52,lf=LF,scale=1.,supply=True):
    """Run all initial states for a given option. steps is a multiple of 13 per microsecond."""
    require(len(CASES)==648 and steps%13==0 and drive>=0,'Sweep settings')
    lh=L*1e-3*3.18/3.2*scale+extra
    r=R+.8+dcr
    dt=1e-6/steps
    per_cycle=steps*100//13
    bias=B if supply else 0.
    # State, useful load joules, combined losses, input work. Ideal reverse blocking at i=0.
    def derivative(s):
        i,v,j=s[:3]
        i=np.maximum(i,0)
        di=(drive-v-RF*i)/lf
        return np.array([np.where((i==0)&(di<0),0.,di),(i-G*v+bias-j)/cap,(v-r*j)/lh,
                         R*j*j,(r-R)*j*j+RF*i*i+v*(G*v-bias),i*drive])
    def stored(s):
        return .5*(lf*s[0]**2+cap*s[1]**2+lh*s[2]**2)
    zeros=np.zeros_like(V)
    s=np.array([I,V,J,zeros,zeros,zeros])
    initial=stored(s)
    peak=last=zeros
    umax=V
    imax=I
    results=[]
    for n in range(steps*max(WAITS)+1):
        if n:
            a=derivative(s)
            b=derivative(s+a*(dt/2))
            c=derivative(s+b*(dt/2))
            d=derivative(s+c*dt)
            s+=(a+2*b+2*c+d)*(dt/6)
            s[0]=np.maximum(0,s[0])
            umax=np.maximum(umax,s[1])
            imax=np.maximum(imax,s[0])
            require(np.min(s[1])>1,'Bank reversal before separation')
        if n%per_cycle==0:
            peak=np.maximum(peak,(s[3]-last)*HZ)
            last=s[3].copy()
        if n%steps or n//steps not in WAITS:
            continue
        i,v,j,load,loss,source=s
        # Model an ideal open at both boundaries at once. The load coasts with no
        # added loss. L1 returns into the bank. Each subsequent RL bin is smaller.
        rest=(per_cycle-n%per_cycle)*dt
        watts=np.maximum.reduce([peak,(load-last+tail(j,r,lh,rest))*HZ,
                                  np.exp(-2*r*rest/lh)*tail(j,r,lh,1/HZ)*HZ])
        available=.5*(lf*i*i+cap*v*v)
        ceiling=np.maximum(umax,np.sqrt(2*available/cap))
        # Lossless post-open energy bound, not a prediction of actual voltage.
        error=np.abs(stored(s)+load+loss-source-initial)
        require(np.isfinite(watts+ceiling).all() and error.max()<5e-6,'Unbalanced first interval')
        results.append(dict(wait=n//steps,W=watts,U=ceiling,V=umax,I=imax,A=i.copy(),J=j.copy(),
                       delivered=(load+.5*lh*j*j*R/r)*1000,bank=available*1000,source=source.copy()*1000,
                       initial=initial*1000,error=error*1e6))
    return results


def review(out):
    summary=[]
    full=[]
    details=[]
    for (name,opts),(mode,drive) in product(OPTIONS.items(),DRIVES.items()):
        label='R4S' if name=='R4G' else name
        fast=sweep(*opts,drive,steps=26)
        fine=sweep(*opts,drive,steps=104)
        for a,b in zip(fast,fine):
            dw,du=[float(np.max(abs(a[k]-b[k]))) for k in ('W','U')]
            require(dw<.05 and du<.05,'Refine time step')
            require(np.array_equal(a['W']>LIMIT,b['W']>LIMIT) and np.array_equal(a['U']>325,b['U']>325),
                    'Control classification moved')
            key=dict(layout=label,source=mode,wait_us=b['wait'])
            summary.append(dict(**key,cases=len(V),above_300=int(sum(b['W']>LIMIT)),peak_W=round(max(b['W']),5),
                 before_above_325=int(sum(b['V']>325)),bound_above_325=int(sum(b['U']>325)),
                 voltage_bound_V=round(max(b['U']),5),peak_L1_A=round(max(b['I']),5),
                 delivered_max_mJ=round(max(b['delivered']),5),retained_max_mJ=round(max(b['bank']),5),
                 max_error_uJ=round(max(b['error']),7),refinement_W=round(dw,7),refinement_V=round(du,7)))
            for metric in ('W','U','delivered'):
                idx=b[metric].argmax()
                details.append(dict(**key,metric=metric,state=int(idx)+1,initial_V=V[idx],ohm=R[idx],
                    input_mH=L[idx],initial_L1_A=I[idx],initial_load_A=round(J[idx],6),
                    initial_mJ=round(b['initial'][idx],6),source_mJ=round(b['source'][idx],6),
                    L1_at_open_A=round(b['A'][idx],6),load_at_open_A=round(b['J'][idx],6),
                    peak_W=round(b['W'][idx],6),bound_V=round(b['U'][idx],6),
                    load_mJ=round(b['delivered'][idx],6),bank_plus_L1_mJ=round(b['bank'][idx],6)))
        for i,(v,r,l,current,pre) in enumerate(CASES):
            item=dict(layout=label,source=mode,state=i+1,initial_V=v,ohm=r,input_mH=l,
                      initial_L1_A=current,preload_W=230 if pre else 0)
            for b in fine:
                item['peak_W_'+str(b['wait'])+'us']=round(b['W'][i],5)
                item['bound_V_'+str(b['wait'])+'us']=round(b['U'][i],5)
            full.append(item)
    save(out/'isolation-grid.csv',full)
    save(out/'isolation-summary.csv',summary)
    save(out/'isolation-extremes.csv',details)
    corners=[]
    for c,lf,scale,mode in product((.95,1.05),(.9,1.1),(.9,1.1),DRIVES):
        for b in sweep(4.4e-6*c,0,0,DRIVES[mode],lf=LF*lf,scale=scale,supply=mode!='off'):
            corners.append(dict(cap_scale=c,filter_scale=lf,series_scale=scale,source=mode,wait_us=b['wait'],
                      cases=len(V),above_300=int(sum(b['W']>LIMIT)),peak_W=round(max(b['W']),5),
                      bound_above_325=int(sum(b['U']>325)),voltage_bound_V=round(max(b['U']),5)))
    save(out/'isolation-corners.csv',corners)
    print(len(full)*len(WAITS),'nominal switches and',len(corners)*len(V),'sensitivity cases. HOLD.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory() as d:
        folder=Path(d)
        review(folder)
        for p in folder.iterdir():
            if args.write:
                (OUT/p.name).write_bytes(p.read_bytes())
            else:
                require(p.read_bytes()==(OUT/p.name).read_bytes(),'Stale '+p.name)
