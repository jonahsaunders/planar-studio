"""Numerical design experiment for #39. No hardware interfaces or firmware.
Reuses R4 envelope.py's averaged zero-current clamp and sampled controller,
including its original gains and limits. The proposed extra impedance is
hypothetical. No part or operating envelope is approved by this screen.
"""
import argparse
from dataclasses import dataclass, replace
from itertools import product
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from energy import HZ, LIMIT, N, grid, solve
from parts import ROOT, require, rows, save

DEST = ROOT/'review/bank-study'
DATA = rows(ROOT/'review/bank-comparison.csv')
grid(DATA)
VIN, R, V0, DELAY, SERIES = [np.array([float(r[k]) for r in DATA]) for k in
                              ('vin','ohm','bank_initial_V','delay_cycles','Lseries_mH')]
SIZE=len(DATA)


@dataclass(frozen=True)
class Case:
    name: str
    C_uF: float = .94
    added_mH: float = 4.7
    added_ohm: float = .608
    L1_mH: float = 2.2
    L1_ohm: float = .27
    T2_uH: float = 3.18
    mode: str = 'normal'
    prebias_A: float = 0.
    delay_extra: int = 0
    shunt_ohm: float = 495000.

    def load_L(self):
        return (SERIES*self.T2_uH/3.2+self.added_mH)*1e-3


def run(c, samples):
    # State order: filter current, bank voltage, load current, averaged source.
    lf,lh,cap=c.L1_mH*1e-3,c.load_L(),c.C_uF*1e-6
    require(c.mode in ('normal','off','stuck','lost','late_stop'),'unknown fault')
    A=np.zeros((SIZE,4,4))
    A[:,0]=[-c.L1_ohm/lf,-1/lf,0,1/lf]
    A[:,1]=[1/cap,-1/(c.shunt_ohm*cap),-1/cap,0]
    A[:,2,1]=1/lh
    A[:,2,2]=-(R+.8+c.added_ohm)/lh
    A/=HZ*samples
    ident=M=np.broadcast_to(np.eye(4),A.shape)
    for n in range(18,0,-1):
        M=ident+(A@M)/n
    state=np.zeros((SIZE,4))
    state[:,0]=c.prebias_A
    state[:,1]=V0
    peak=np.zeros(SIZE)
    minv,maxv=V0.copy(),V0.copy()
    filter_max,load_max,tail,loop=[np.zeros(SIZE) for _ in range(4)]
    stopped=np.zeros(SIZE,dtype=bool)
    first=np.full(SIZE,N+1,dtype=int)
    target=np.minimum(3,np.sqrt(230/R))
    trace=np.empty((N,SIZE))
    for j in range(N):
        i,b,u,_=state.T
        trip=(b>325)|(i>4)|(u>3.2)|(u*u*R>LIMIT)|(b<0)
        first[trip & ~stopped]=j
        stopped |= trip
        # Inject faults only in the numerical command. No ADC or protection timing model.
        active=(j>=DELAY+c.delay_extra)&~stopped
        measured=b if c.mode!='lost' else np.zeros_like(b)
        error=target*(R+.8)-measured
        loop=np.where(active,np.clip(loop+.00005*error,-.5,.5),loop)
        ref=np.clip(target+.025*error+loop,0,3)
        command=np.clip(measured+.4*i+85*(ref-i),0,VIN*3.5*.87)
        drive=np.where(active,command,0)
        if c.mode=='off':
            drive=0.
        elif c.mode=='stuck':
            drive=VIN*3.5*.87
        elif c.mode=='late_stop':
            # A persistent source through four more cycle boundaries after detection.
            drive=np.where(j<first+4,VIN*3.5*.87,0)
        state[:,3]=drive
        cycle=np.zeros(SIZE)
        for _ in range(samples):
            state=np.einsum('nij,nj->ni',M,state)
            state[:,0]=np.maximum(0,state[:,0])
            cycle+=state[:,2]**2*R/samples
            np.maximum(filter_max,state[:,0],out=filter_max)
            np.maximum(load_max,abs(state[:,2]),out=load_max)
            np.maximum(maxv,state[:,1],out=maxv)
            np.minimum(minv,state[:,1],out=minv)
        trace[j]=cycle
        peak=np.maximum(peak,cycle)
        if j>=455:
            tail+=cycle/65
    require(np.isfinite(trace).all(),'non-finite cycle')
    settled=(abs(tail-230)<11.5)&~stopped
    return dict(peak=peak,maxv=maxv,minv=minv,load=load_max,filter=filter_max,stop=stopped,
                settled=settled,trace=trace,tail=tail)


def passive(c):
    # Treat candidate winding loss as series loss, keep the numerator equal to load R.
    # energy.solve() includes 0.8 ohm of lead loss internally.
    path=R+c.added_ohm
    watts,_,_=solve(path,c.load_L(),V0,c.C_uF*1e-6,c.shunt_ohm)
    return watts*(R/path)


def summarize(c,n,result):
    p=result['peak']
    def maximum(key):
        return round(float(result[key].max()),5)
    return dict(**vars(c),samples=n,rows=SIZE,above_300W=int((p>LIMIT).sum()),
                above_325V=int((result['maxv']>325).sum()),negative_V=int((result['minv']<0).sum()),
                peak_W=maximum('peak'),peak_V=maximum('maxv'),min_V=round(float(result['minv'].min()),5),
                max_load_A=maximum('load'),max_filter_A=maximum('filter'),
                trips=int(result['stop'].sum()),settled=int(result['settled'].sum()))


def screen(out):
    baseline=Case('R4',4.4,0,0)
    option=Case('paired study')
    original=run(baseline,128)
    reference=np.array([float(r['normal_128_W']) for r in DATA])
    require(abs(original['peak']-reference).max()<1e-6,'R4 replay mismatch')
    nominal=run(option,128)
    off=run(replace(option,mode='off'),128)
    exact=passive(option)
    original_exact=passive(baseline)
    require(np.array_equal(original_exact.max(axis=0)>LIMIT,
                           np.array([float(r['zero_drive_128_W'])>LIMIT for r in DATA])),
            'R4 passive mismatch')
    require(np.array_equal(exact.max(axis=0)>LIMIT,off['peak']>LIMIT),'Candidate off comparison')
    cases=[summarize(baseline,128,original),summarize(option,128,nominal),
           summarize(replace(option,name='zero command',mode='off'),128,off)]
    # The archived replay includes only the two 990 kΩ bleeders. Also try the
    # additional two sense chains, as static resistors without ADC clamp dynamics.
    total_shunt=1/(2/990000+2/260000)
    for fault in [replace(option,name='with DC sense paths',shunt_ohm=total_shunt),
                  replace(option,name='capacitors only or added L short',added_mH=0,added_ohm=0),
                  replace(option,name='added L only',C_uF=4.4),
                  replace(option,name='one capacitor open',C_uF=.47),
                  replace(option,name='half added L',added_mH=2.35),
                  replace(option,name='extra delay',delay_extra=16),
                  replace(option,name='command removed with L1 energy',mode='off',prebias_A=3.),
                  replace(option,name='voltage sample stuck low',mode='lost'),
                  replace(option,name='persistent command',mode='stuck'),
                  replace(option,name='late removal',mode='late_stop')]:
        cases.append(summarize(fault,64,run(fault,64)))
    save(out/'faults.csv',cases)

    corners=[]
    worst=np.zeros(SIZE)
    worst_off=np.zeros(SIZE)
    rail=np.zeros(SIZE)
    settled=np.zeros(SIZE,dtype=int)
    for cap,added,lf,t2,loss in product((.893,.987),(4.23,5.17),(1.98,2.42),(2.876,3.543),(0.,.608)):
        c=Case('sensitivity',cap,added,loss,lf,.27,t2)
        r=run(c,32)
        x=passive(c).max(axis=0)
        worst=np.maximum(worst,r['peak'])
        worst_off=np.maximum(worst_off,x)
        rail=np.maximum(rail,r['maxv'])
        settled+=r['settled']
        corners.append(dict(**summarize(c,32,r),passive_peak_W=round(float(x.max()),5),
                            passive_over=int((x>LIMIT).sum())))
    save(out/'corners.csv',corners)
    # Refine the two limiting corners at the same resolution as the reference replay.
    checks=[]
    for metric in ('peak_W','peak_V'):
        row=max(corners,key=lambda d:d[metric])
        c=Case(**{k:row[k] for k in vars(option)})
        high=summarize(c,128,run(c,128))
        checks.append(dict(selected_by=metric,**high))
    save(out/'refined.csv',checks)
    paired=[]
    for j,r in enumerate(DATA):
        paired.append(dict(bank=r['bank'],source_row=r['source_row'],original_W=reference[j],
             paired_W=round(float(nominal['peak'][j]),6),off_W=round(float(off['peak'][j]),6),
             passive_W=round(float(exact[:,j].max()),6),settled=int(nominal['settled'][j]),
             worst_corner_W=round(float(worst[j]),6),worst_corner_V=round(float(rail[j]),6),
             worst_passive_W=round(float(worst_off[j]),6),corners_settled=int(settled[j])))
    save(out/'paired.csv',paired)
    misses=[dict(bank=r['bank'],source_row=r['source_row'],vin=r['vin'],ohm=r['ohm'],
                 Lseries_mH=r['Lseries_mH'],delay_cycles=r['delay_cycles'],bank_initial_V=r['bank_initial_V'],
                 nominal_mean_W=round(float(nominal['tail'][j]),5),
                 nominal_miss=int(not nominal['settled'][j]),corner_misses=len(corners)-int(settled[j]))
            for j,r in enumerate(DATA) if settled[j]<len(corners) or not nominal['settled'][j]]
    save(out/'settling.csv',misses)
    j=int(original['peak'].argmax())
    save(out/'cycles.csv',[dict(bin=i+1,bank=DATA[j]['bank'],source_row=DATA[j]['source_row'],
         default_W=round(float(original['trace'][i,j]),6),paired_W=round(float(nominal['trace'][i,j]),6),
         passive_W=round(float(exact[i,j]),6)) for i in range(N)])
    summary=dict(status='HOLD - simulation only, no circuit change',cases=SIZE,baseline=cases[0],study=cases[1],
                 default_limit_W=LIMIT,cutoff_V=325,default_energy_at_300V_mJ=198,
                 study_energy_at_300V_mJ=42.3,passive_peak_W=round(float(exact.max()),5),
                 corners=len(corners),corner_rows=SIZE*len(corners),peak_corner_W=round(float(worst.max()),5),
                 peak_corner_V=round(float(rail.max()),5),peak_passive_corner_W=round(float(worst_off.max()),5),
                 over_limit=sum(a['above_300W'] for a in corners),
                 over_cutoff=sum(a['above_325V'] for a in corners),
                 passive_over=sum(a['passive_over'] for a in corners),
                 settled=int(settled.sum()),trip_count=sum(a['trips'] for a in corners))
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as d:
        screen(Path(d))
        if args.write:
            DEST.mkdir(parents=True,exist_ok=True)
        for path in Path(d).iterdir():
            saved=DEST/path.name
            if args.write:
                shutil.copyfile(path,saved)
            else:
                require(path.read_bytes()==saved.read_bytes(),'Stale result '+path.name)
