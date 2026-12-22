"""Independent 4 ms switched replay, operating coverage and accounting for the adapter."""
from dataclasses import replace
from itertools import product
import numpy as np
from parts import require, save
from damped_study import DESIGN, INPUT, Solver, verify
from r4m_energy import FULL, FAULT, PASSIVE, STRESS, port, summary
from r4m_dual import GUARD
from r4q_transfer import OUT, DWELL, LOW_BUS, DET, PERIOD

TRIP=(DET,*GUARD[1:5],LOW_BUS)
DELAY_US=DWELL*1e6
NORMAL=(200.,.02,DELAY_US)
SURVIVOR=(90.01,.02,DELAY_US)


def check(solver,c,inputs=INPUT,*,d=4,tx=NORMAL,det=TRIP,n=128,at=None,ohms=82.):
    return solver.run(c,n,inputs,port=(d,4.,4.,1/ohms,1.5),store_dump=(1/ohms,4.),
                      detector=det,transfer=tx,stuck_cycle=at)


def trial(out,work):
    solver=Solver(work)
    table=[]
    def run(label,c,*,tx=NORMAL,d=4.,det=TRIP,at=None,n=128,inputs=INPUT):
        a=check(solver,c,inputs,d=d,tx=tx,det=det,n=n,at=at)
        nominal=c.mode=='normal' and at is None
        state=summary(label,a,n,not nominal)
        state.update(history_over=int(sum(a['history_W']>300)),
            history_W=round(float(max(a['history_W'])),7),
            settled=int(sum(a['settled'])) if nominal else '',
            bypassed=int(sum(a['bypass_us']>=0)),
            bypass_first_us=round(float(min(a['bypass_us'])),7),
            delay_us=d,inserted_ohm=tx[0],qualification_us=round(tx[2],7),uv_V=det[-1],
            min_settled_W=round(float(min(a['settled_W'])),7) if nominal else '',
            max_settled_W=round(float(max(a['settled_W'])),7) if nominal else '',
            path_mJ=round(float(max(a['path_mJ'])),7),
            land_mJ=round(float(max(a['land_bleed_mJ'])),7))
        table.append(state)
        print(label,len(inputs),state['flags'],state['history_over'],state['history_W'],
              state['reverse'],state['bypassed'],flush=True)
        return a

    delivery=run('nominal',DESIGN)
    run('nominal with one bypass stuck',DESIGN,tx=SURVIVOR)
    run('zero command',replace(DESIGN,mode='off'))
    run('preloaded zero command',PASSIVE)
    run('preloaded stuck',FAULT)
    run('feedback lost with separate witness',replace(FAULT,mode='lost'),det=(*TRIP[:4],2,LOW_BUS))
    run('auxiliary loss with separate witness',replace(PASSIVE,injection=0),det=(*TRIP[:4],1,LOW_BUS))
    for cycle in (10,240):
        run(f'stuck after cycle {cycle}',DESIGN,at=cycle)
    for delay in (1.,4.):
        run(f'full transfer {delay:g} us',FULL,d=delay)
        a=run(f'full with one survivor {delay:g} us',FULL,d=delay,tx=SURVIVOR)
        if delay==4:
            full=a
    for mesh in (64,256,500):
        run(f'mesh {mesh}',FULL,tx=SURVIVOR,inputs=STRESS,n=mesh)
    # Deliberately adverse controls. These must not silently disappear.
    run('control both forced on',FULL,tx=(.02,.02,DELAY_US))
    run('control short dwell and old UV',replace(DESIGN,mode='off'),tx=(200.,.02,2*PERIOD*1e6),det=GUARD)
    run('control never bypass',DESIGN,tx=(200.,200.,5000.))
    save(out/'dynamic.csv',table)
    # The full energy ledger uses one surviving section in the slow break case.
    # Report the load and path separately. No pre-fault energy is counted as
    # new delivery after the defined initial state.
    records=[]
    for k,(vin,r,l,cycles,start) in enumerate(INPUT):
        initial=[.0005*(FULL.direct+FULL.damped)*start**2,.5*FULL.lf*FULL.initial**2,
                 .5*l*FULL.primary/3.2*FULL.preload/r]
        require(abs(sum(initial)-full['initial_mJ'][k])<1e-7,'Initial ledger')
        keys=('source_mJ','load_mJ','after_break_mJ','path_mJ','land_bleed_mJ','flyback_mJ',
             'damping_mJ','D206_mJ','D8_mJ','other_mJ','dump_mJ','store_dump_mJ','remaining_mJ',
             'residual_uJ','peak_W','rolling_W','history_W','bus_max_V','C35_max_V','break_us')
        records.append(dict(case=k+1,input_V=vin,ohms=r,mH=l,delay_cycles=cycles,start_V=start,
            initial_cap_mJ=round(initial[0],9),initial_L1_mJ=round(initial[1],9),initial_series_mJ=round(initial[2],9),
            nominal_settled_W=round(float(delivery['settled_W'][k]),8),
            **{key:round(float(full[key][k]),9) for key in keys}))
    save(out/'energy.csv',records)
    corners=[]
    for sx,sy,sz,sr,sd in product((-1,1),repeat=5):
        c=replace(FULL,direct=.22*(1+.05*sx),damped=1+.05*sy,lf=2.2*(1+.1*sz),
                  parallel=(220/3)*(1+.01*sr))
        shunt=82*(1+.1*sd)
        a=check(solver,c,STRESS,tx=SURVIVOR,det=(285.83,312.,3.0805,3.03,0,15.),n=96,ohms=shunt)
        corners.append(dict(direct_uF=c.direct,damped_uF=c.damped,lf_mH=c.lf,
              parallel_ohm=c.parallel,shunt_ohm=round(shunt,2),history_over=int(sum(a['history_W']>300)),
              **summary('one survivor',a,96)))
    save(out/'corners.csv',corners)
    print('Corner flags',sum(r['flags'] for r in corners),sum(r['history_over'] for r in corners),flush=True)
    require(all(not r['flags'] and not r['history_over'] for r in corners),'Corner flags')
    for r in table:
        if not r['scenario'].startswith('control'):
            require(not r['history_over'] and not r['flags'],'Failed '+r['scenario'])
    require(table[-3]['history_over']==234 and table[-2]['reverse']>0 and table[-1]['settled']<648,
            'Missing negative controls')


if __name__=='__main__':
    verify(trial,OUT)
