"""Second-node discharge review. Numerical tests only, previously held PCB unchanged."""
from dataclasses import replace
from itertools import product
import numpy as np
from damped_study import Solver, INPUT, DESIGN, verify
from r4m_energy import FAULT, FULL, PASSIVE, STRESS, OUT, port, summary, LIMITS
from parts import require, save

# Exploratory earlier current detection, independent local energy absorption.
# delay is the assumed aggregate time after detection. No value is a safe setting.
GUARD=(283.,311.,3.05,3.,0,3.5)
OPEN=replace(FAULT,parallel=1e12)
DEST=OUT/'dual'


def trial(out,work):
    solver=Solver(work)
    results=[]
    def run(name,c,inputs=INPUT,*,wait=1.,det=GUARD,second=True,primary=True,
            at=None,mesh=128,store=82.,offset=0.):
        a=solver.run(c,mesh,inputs,port=port(wait) if primary else (wait,wait,wait,0,1.5),
                     detector=det,store_dump=(1/store,wait+offset) if second else None,
                     stuck_cycle=at)
        fault=c.mode!='normal' or at is not None
        stats=summary(name,a,mesh,fault)
        if fault:
            require(np.max(abs(a['final_L1_A']))<.01,'Filter remains active '+name)
        if at is not None:
            require(min(a['detect_us'])>=at/0.13,'Spurious pre-fault trigger')
        results.append(dict(**stats,stuck_cycle=at if at is not None else '',delay_us=wait,
            output_sink=int(primary),bank_sink=int(second),store_lag_us=offset,
            store_mJ=round(float(a['store_dump_mJ'].max()),6),
            store_W=round(float(a['store_peak_W'].max()),6),
            max_end_store_V=round(float(np.max(abs(a['final_bank_V']))),6),
            max_end_filter_A=round(float(np.max(abs(a['final_L1_A']))),8)))
        print(name,len(inputs),stats['flags'],stats['rolling_W'],results[-1]['max_end_store_V'],flush=True)
        return a

    run('nominal',DESIGN)
    run('drive off',replace(DESIGN,mode='off'))
    run('preloaded off',PASSIVE)
    run('preloaded stuck',FAULT)
    run('300 W challenge',FULL)
    run('lost feedback',replace(FAULT,mode='lost'),det=(*GUARD[:4],2,GUARD[-1]))
    run('auxiliary loss',replace(PASSIVE,injection=0),det=(*GUARD[:4],1,GUARD[-1]))
    for cycle in (10,240):
        for delay in (1.,4.):
            run(f'fault at cycle {cycle} after normal start / {delay:g} us',DESIGN,at=cycle,wait=delay)
    # Negative controls are retained regardless of the candidate result.
    pairs=[]
    for second in [False,True]:
        name='with local path' if second else 'no local path'
        a=run('all damping open / '+name,OPEN,STRESS,second=second)
        for j,(_,r,l,_,v) in enumerate(STRESS):
            if not second:
                pairs.append(dict(case=j+1,ohm=r,Lseries_mH=l,initial_V=v))
            prefix='dual_' if second else 'control_'
            pairs[j].update({prefix+k:round(float(a[k][j]),9) for k in
                ('final_V','final_bank_V','final_A','remaining_mJ','store_dump_mJ',
                 'dump_mJ','load_mJ','source_mJ','rolling_W','residual_uJ')})
    save(out/'trapped.csv',pairs)
    run('all damping open / late local path',OPEN,STRESS,offset=40)
    run('output sink failed',FAULT,STRESS,primary=False)
    run('local sink failed',FAULT,STRESS,second=False)
    run('both sinks failed',FAULT,STRESS,primary=False,second=False)
    run('all damping open / 4 us',OPEN,STRESS,wait=4)
    run('D206 open',replace(FAULT,diode=1e6),STRESS)
    run('D206 open / 4 us',replace(FAULT,diode=1e6),STRESS,wait=4)
    run('C35 disconnected',replace(FAULT,damped=0),STRESS,second=False)
    run('old guard / 4 us',FAULT,STRESS,wait=4,det=LIMITS,second=False)
    run('earlier current guard / 4 us',FAULT,STRESS,wait=4)
    run('300 W challenge / 4 us',FULL,STRESS,wait=4)
    for mesh in (64,256,512):
        run('refine '+str(mesh),FULL,STRESS,mesh=mesh)
    save(out/'study.csv',results)
    corners=[]
    for x,y,z,u,w in product((-1,1),repeat=5):
        for pre in (230,300):
            c=replace(FAULT,preload=pre,direct=.22*(1+x*.05),damped=1+y*.05,
                      lf=2.2*(1+z*.1),parallel=(220/3)*(1+u*.01))
            ohms=82*(1+w*.1)
            a=solver.run(c,96,STRESS,port=port(1.,ohms),store_dump=(1/ohms,1.),
                         detector=(285.83,312.,3.0805,3.03,0,3.4))
            corners.append(dict(preload_W=pre,direct_uF=c.direct,damped_uF=c.damped,
                lf_mH=c.lf,parallel_ohm=c.parallel,both_ohm=round(ohms,2),
                **summary('threshold stress',a,96)))
    save(out/'corners.csv',corners)
    print('Corner cases, flags, worst rolling W',sum(r['rows'] for r in corners),
          sum(r['flags'] for r in corners),max(r['rolling_W'] for r in corners))


if __name__=='__main__':
    verify(trial,DEST)
