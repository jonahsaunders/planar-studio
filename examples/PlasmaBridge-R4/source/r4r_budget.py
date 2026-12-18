"""Independent R4R current-slope bound and 4 ms replay. No hardware outputs."""
from dataclasses import replace
from itertools import product
import json
from parts import save, require, ROOT
from damped_study import DESIGN, INPUT, Solver, verify
from r4m_energy import FAULT, FULL, PASSIVE, STRESS, summary
from r4q_transfer_check import TRIP, DELAY_US, check
from r4q_window import PERIOD

OUT = ROOT/'R4R'/'review'
# Limits on actual power and total latency, including all sensing errors.
MIN_H = min(INPUT[:,2])*1e-3*DESIGN.primary/3.2
MAX_V = 325.
BOUND = 300.
LOW, HIGH, US = 256., 260., 4.5
NOMINAL = (200.,.038,DELAY_US)
SINGLE = (90.019,.038,DELAY_US)
BOTH = (.038,.038,DELAY_US)


def bound(volts=MAX_V,henries=MIN_H,trip=HIGH,delay=US):
    require(volts>0 and henries>0 and trip>0 and delay>=0,'Invalid domain')
    # d(R j²)/dt <= 2 R j (V - R j)/L. Max at R j = V/2.
    return trip+volts**2/(2*henries)*delay*1e-6


def trial(out,work):
    rate = MAX_V**2/(2*MIN_H)*1e-6
    require(bound()<BOUND<bound(delay=5.) and US<PERIOD*1e6,'Missing timing margin or control')
    (out/'budget.json').write_text(json.dumps(dict(ceiling_W=BOUND,abs_land_max_V=MAX_V,min_L_H=MIN_H,
        max_dP_W_per_us=rate,true_trip_floor_W=LOW,true_trip_ceiling_W=HIGH,
        latency_budget_us=US,peak_bound_W=bound(),max_latency_us=(BOUND-HIGH)/rate,
        late_5us_bound_W=bound(delay=5.),cycle_us=PERIOD*1e6,load_cycle_limit_mJ=BOUND*PERIOD*1000,
        status='Conditional model only. No actual sensor or breaker timing is established.'),indent=2)+'\n')
    solver = Solver(work)
    table, corners = [],[]
    def bench(label, bank, tx=NOMINAL, detector=HIGH, at=None, loss=0, d=4., n=128):
        det = (detector,*TRIP[1:4],loss,TRIP[-1])
        a = check(solver,bank,d=d,tx=tx,det=det,at=at,n=n)
        normal = bank.mode=='normal' and at is None
        row = summary(label,a,n,not normal)
        row.update(history_over=int(sum(a['history_W']>BOUND)),history_W=round(float(max(a['history_W'])),8),
            detector_W=detector,delay_us=d,inserted_ohm=tx[0],settled=int(sum(a['settled'])) if normal else '',
            min_settled_W=round(float(min(a['settled_W'])),7) if normal else '',
            max_settled_W=round(float(max(a['settled_W'])),7) if normal else '')
        table.append(row)
        print(label,row['flags'],row['history_over'],row['crest_W'],flush=True)
        return a

    delivery = bench('nominal lower trip',DESIGN,detector=LOW)
    bench('nominal upper trip',DESIGN)
    bench('nominal one shunt stuck',DESIGN,tx=SINGLE,detector=LOW)
    bench('zero command',replace(DESIGN,mode='off'))
    bench('zero with prior current',PASSIVE)
    bench('lost feedback with independent witness',replace(FAULT,mode='lost'),loss=2)
    bench('lost auxiliary with independent witness',replace(PASSIVE,injection=0),loss=1)
    bench('stuck command',FAULT)
    for cycle in (10,240):
        bench(f'warm stuck at {cycle}',DESIGN,at=cycle)
    for d in (1.,4.):
        bench(f'cold 250 W before trip {d:g} us',replace(FAULT,preload=250),tx=SINGLE,d=d)
        fault = bench(f'both bypasses conducting at trip {d:g} us',replace(FAULT,preload=HIGH),tx=BOTH,d=d)
        bench(f'full established resistive reference {d:g} us',FULL,tx=SINGLE,d=d)
    bench('control forced 300 W both conducting',FULL,tx=BOTH)
    bench('control no bypass',DESIGN,tx=(200.,200.,5000.))
    save(out/'operating.csv',table)
    ledger = []
    for k,(vi,r,l,delay,v) in enumerate(INPUT):
        terms = [.0005*(FULL.direct+FULL.damped)*v**2,.5*FULL.lf*FULL.initial**2,
                 .5*l*FULL.primary/3.2*HIGH/r]
        require(abs(sum(terms)-fault['initial_mJ'][k])<1e-7,'Initial energy mismatch')
        ledger.append(dict(case=k+1,settled_W=round(float(delivery['settled_W'][k]),8),
            cap_mJ=round(terms[0],8),filter_mJ=round(terms[1],8),load_L_mJ=round(terms[2],8),
            **{key:round(float(fault[key][k]),9) for key in ('initial_mJ','source_mJ','load_mJ','after_break_mJ',
             'path_mJ','land_bleed_mJ','flyback_mJ','damping_mJ','D206_mJ','D8_mJ','other_mJ','dump_mJ',
             'store_dump_mJ','remaining_mJ','residual_uJ','rolling_W','history_W','crest_W','break_us')}))
    save(out/'ledger.csv',ledger)
    for sx,sy,sz,sr,sd in product((-1,1),repeat=5):
        bank=replace(FAULT,preload=HIGH,direct=.22*(1+.05*sx),damped=1+.05*sy,
                     lf=2.2*(1+.1*sz),parallel=(220/3)*(1+.01*sr))
        shunt=82*(1+.1*sd)
        a=check(solver,bank,STRESS,tx=BOTH,det=(HIGH,312.,3.0805,3.03,0,15.),n=96,ohms=shunt)
        corners.append(dict(direct_uF=bank.direct,damped_uF=bank.damped,lf_mH=bank.lf,
            parallel_ohm=bank.parallel,shunt_ohm=round(shunt,2),history_over=int(sum(a['history_W']>BOUND)),
            **summary('stuck at upper trip',a,96)))
    save(out/'stress.csv',corners)
    for r in table[:-2]+corners:
        require(not any(r[k] for k in ('flags','history_over','crest_over_300')),'Check '+r['scenario'])
    require(table[-2]['history_over']==234 and table[-1]['settled']==0,'Lost adverse control')


if __name__=='__main__':
    verify(trial,OUT)
