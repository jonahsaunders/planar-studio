"""R4G interruption stress. Source absent. Stop at the first negative bank-voltage crossing."""
from functools import lru_cache
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import numpy as np

from energy import HZ,N,LIMIT,solve,grid
from parts import ROOT,rows,save,require

OUT=ROOT/'R4G/review'
LF,RF,SHUNT=.0022,.27,102960.
OPTIONS={'R4G':(4.4e-6,0.,0.),'paired model':(.94e-6,.0047,.608)}
END=N/HZ


@lru_cache(maxsize=None)
def modes(lh,r,cap,active):
    # Linear passive state in the order filter i, bank v, series i. Remove the
    # filter state when the freewheel current reaches zero with positive bank V.
    a=np.array([[-RF/LF,-1/LF,0],[1/cap,-1/(SHUNT*cap),-1/cap],[0,1/lh,-r/lh]])
    if not active:
        a=a[1:,1:]
    d,w=np.linalg.eig(a)
    require(np.all(d.real<0) and np.linalg.cond(w)<1e6,'Ill-conditioned passive modes')
    return d,w,np.linalg.inv(w)


class Piece:
    def __init__(self,lh,r,cap,x):
        self.d,w,inv=modes(lh,r,cap,len(x)==3)
        self.b=w*(inv@x)
        self.s=(self.d[:,None]+self.d[None,:]).reshape(-1)
        self.q=(self.b[:,:,None]*self.b[:,None,:]).reshape(len(x),-1)
        require(np.allclose(self.state([0])[0],x,rtol=0,atol=1e-8),'Initial state mismatch')

    def state(self,t):
        return np.einsum('tj,ij->ti',np.exp(np.outer(t,self.d)),self.b).real

    def squared(self,t):
        # Integral of each state squared. Products of modes, not absolute squares.
        return np.einsum('tj,ij->ti',np.expm1(np.outer(t,self.s))/self.s,self.q).real

    def zero(self,index,end):
        times=np.linspace(0,end,8*N+1)
        y=self.state(times)[:,index]
        if y[0]<=0:
            return 0.
        hit=np.flatnonzero(y<=0)
        if not len(hit):
            return np.inf
        lo,hi=times[hit[0]-1],times[hit[0]]
        for _ in range(44):
            mid=(lo+hi)/2
            if self.state([mid])[0,index]>0:
                lo=mid
            else:
                hi=mid
        return (lo+hi)/2


def residual(option,v0,load,series,i0,j0):
    cap,extra,dcr=OPTIONS[option]
    lh=series*1e-3*3.18/3.2+extra
    r=load+.8+dcr
    initial=np.array([i0,v0,j0])
    weights=np.array([LF,cap,lh])/2
    stored=initial**2*weights
    energy=stored.sum()
    switch=0.
    if i0:
        first=Piece(lh,r,cap,initial)
        switch=first.zero(0,END)
        reversal=first.zero(1,END)
    else:
        first=None
        reversal=np.inf
    if switch<min(reversal,END):
        state=first.state([switch])[0] if first else initial
        require(abs(state[0])<1e-8 and state[1]>0,'Filter release')
        second=Piece(lh,r,cap,state[1:])
        reversal=switch+second.zero(0,END-switch)
    else:
        # A loaded branch can reverse the bank before the filter demagnetizes.
        switch=np.inf
        second=None
    # Only count complete 130 kHz bins before reversal. Include the partial
    # interval in the energy balance but never report it as a full-cycle peak.
    end=min(reversal,END)
    count=min(N,int(np.floor(end*HZ+1e-10)))
    require(count>=1,'No complete cycle')
    t=np.r_[np.arange(count+1)/HZ,end]
    x=np.zeros((len(t),3))
    integ=np.zeros_like(x)
    if i0:
        u=np.minimum(t,switch)
        x[:]=first.state(u)
        integ[:]=first.squared(u)
    if second:
        idx=t>=switch
        u=t[idx]-switch
        x[idx,0]=0.
        x[idx,1:]=second.state(u)
        integ[idx,1:]+=second.squared(u)
    electric=x*x*weights
    joule=integ*np.array([RF,1/SHUNT,r])
    error=np.max(abs((electric+joule).sum(axis=1)-energy))
    require(error<1e-10 and x[:,1].min()>-1e-7 and np.isfinite(joule).all(),'Invalid energy ledger')
    cycles=np.diff(integ[:count+1,2])*load*HZ
    require(cycles.min()>-1e-7,'Negative load power')
    return dict(model=option,initial_V=v0,ohm=load,series_input_mH=round(series,5),filter_A=i0,
                initial_load_A=round(float(j0),6),stored_mJ=round(1000*energy,6),
                bank_mJ=round(1000*stored[1],6),filter_mJ=round(1000*stored[0],6),
                load_inductor_mJ=round(1000*stored[2],6),filter_zero_us=round(switch*1e6,5) if second else "",
                complete_cycles=count,peak_index=int(cycles.argmax()+1),peak_W=round(float(cycles.max()),6),
                over_300=int(cycles.max()>LIMIT),reversal=int(reversal<=END),end_us=round(end*1e6,5),
                load_mJ=round(1000*load*integ[-1,2],6),
                other_loss_mJ=round(1000*(joule[-1].sum()-load*integ[-1,2]),6),
                residual_mJ=round(1000*electric[-1].sum(),6),max_error_pJ=round(error*1e12,5))


def screen(folder):
    source=rows(ROOT/'review/bank-comparison.csv')
    grid(source)
    unique=sorted({(float(r['bank_initial_V']),float(r['ohm']),float(r['Lseries_mH'])) for r in source})
    require(len(unique)==108,'Unexpected passive grid')
    output=[]
    for option,i0,preload in product(OPTIONS,(0.,1.5,3.),(False,True)):
        for v,r,l in unique:
            output.append(residual(option,v,r,l,i0,np.sqrt(230/r) if preload else 0.))
    control=[r for r in output if r['model']=='R4G' and not r['filter_A'] and not r['initial_load_A']]
    v,r,l=(np.array(c) for c in zip(*unique))
    watts,_,_=solve(r,l*1e-3*3.18/3.2,v,OPTIONS['R4G'][0],SHUNT)
    require(all(abs(a['peak_W']-watts[:a['complete_cycles'],j].max())<1e-6
                for j,a in enumerate(control)),'Independent RLC replay mismatch')
    save(folder/'interruption.csv',output)
    by_case=[]
    for model,i0,pre in product(OPTIONS,(0.,1.5,3.),(False,True)):
        subset=[a for a in output if a['model']==model and a['filter_A']==i0 and bool(a['initial_load_A'])==pre]
        by_case.append(dict(model=model,filter_A=i0,preloaded=int(pre),cases=len(subset),
                     over_300=sum(a['over_300'] for a in subset),peak_W=max(a['peak_W'] for a in subset),
                     reversals=sum(a['reversal'] for a in subset),
                     max_error_pJ=max(a['max_error_pJ'] for a in subset)))
    save(folder/'interruption-summary.csv',by_case)
    print(len(output),'interruption states. 108 independent controls. HOLD.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as d:
        folder=Path(d)
        screen(folder)
        for f in folder.iterdir():
            if args.write:
                (OUT/f.name).write_bytes(f.read_bytes())
            else:
                require(f.read_bytes()==(OUT/f.name).read_bytes(),'Stale '+f.name)
