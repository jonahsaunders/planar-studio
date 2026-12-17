"""External protection feasibility. Simulates the entire inherited grid without hardware I/O."""
from dataclasses import replace
from itertools import product
import json
import numpy as np
from damped_study import DESIGN, INPUT, MATRIX, TRACE, Solver, verify
from energy import solve
from parts import require, ROOT, save

OUT = ROOT/'R4M/protection'
# Deliberately synthetic detector values. These are independent of the legacy divider and MCU.
# P, max of both nodes, filter current, terminal current, explicit stop, undervoltage.
LIMITS = (285., 311., 3.45, 3.04, 0, 3.5)
NAMES = ('none', 'inhibit', 'terminal power', 'stored voltage', 'filter current',
         'load current', 'low bus', 'feedback mismatch')
DELAY = .75
# Fixed-source challenge outside the operating comparison. Original rows are used separately.
STRESS = np.array([[140,r,l,0,v] for r,l,v in np.unique(INPUT[:,[1,2,4]], axis=0)])
FAULT = replace(DESIGN, mode='stuck', initial=3, preload=230)
FULL = replace(FAULT, preload=300)
PASSIVE = replace(FAULT, mode='off')


def screen(a):
    return dict(cycle=a['peak_W']>300, sliding=a['rolling_W']>300,
                overvoltage=np.maximum(a['bus_max_V'],a['C35_max_V'])>325,
                reverse=np.minimum(a['bus_min_V'],a['C35_min_V'])<0,
                filter_over=a['L1_A']>4, load_over=a['load_A']>3.2)


def port(wait=DELAY, ohms=82., skew=(0.,0.,0.)):
    return (*(wait+x for x in skew),1/ohms,1.5)


def summary(name, a, samples, expected_stop=True):
    mask=screen(a)
    stopped=a['trigger']!=0
    incomplete=(~stopped | (a['break_us']<0) | (a['stop_us']<0) | (a['divert_us']<0) |
                (abs(a['final_V'])>.1) | (abs(a['final_bank_V'])>.1) | (abs(a['final_A'])>.01))
    failures=np.logical_or.reduce(list(mask.values()))
    failures |= incomplete if expected_stop else (stopped | (a['settled']!=1))
    result=dict(scenario=name, rows=len(stopped), mesh=samples, expect_trip=int(expected_stop),
                flags=int(failures.sum()), **{k:int(v.sum()) for k,v in mask.items()},
                detected=int(stopped.sum()), incomplete=int(incomplete.sum()) if expected_stop else '',
                crest_over_300=int((a['crest_W']>300).sum()))
    for k in ('peak_W','rolling_W','crest_W','bus_max_V','bus_min_V','C35_max_V','C35_min_V',
              'L1_A','load_A','detect_us','break_us','initial_mJ','source_mJ','load_mJ',
              'after_detect_mJ','after_break_mJ','dump_mJ','dump_peak_W','remaining_mJ',
              'final_V','final_bank_V','residual_uJ'):
        f=min if '_min_' in k else max
        result[k]=round(float(f(a[k])),7)
    require(result['residual_uJ']<2, 'Numerical energy mismatch '+name)
    return result


def ledger(a,c,inputs):
    for n,(_,r,l,_,v) in enumerate(inputs):
        cap=.0005*(c.direct+c.damped)*v*v
        filter_energy=.5*c.lf*c.initial**2
        load_energy=.5*l*c.primary/3.2*c.preload/r
        require(abs(cap+filter_energy+load_energy-a['initial_mJ'][n])<1e-7,'Initial energy')
        yield dict(case=n+1,vin=inputs[n,0],load_ohm=r,Lseries_mH=l,delay_cycles=inputs[n,3],
                   start_V=v,capacitors_mJ=round(cap,7),filter_mJ=round(filter_energy,7),
                   series_mJ=round(load_energy,7),cause=NAMES[int(a['trigger'][n])],
                   **{k:round(float(a[k][n]),7) for k in ('detect_us','break_us','stop_us','divert_us',
                     'source_mJ','load_mJ','after_detect_mJ','after_break_mJ','dump_mJ','flyback_mJ',
                     'damping_mJ','D8_mJ','D206_mJ','other_mJ','remaining_mJ','residual_uJ','peak_W',
                     'rolling_W','crest_W','bus_max_V','bus_min_V','C35_max_V','L1_A','load_A',
                     'final_V','final_bank_V','final_A')})


def legacy(out):
    exact,_,_=solve(INPUT[:,1],INPUT[:,2]*.001*3.18/3.2,INPUT[:,4],4.4e-6,495000)
    rows=[]
    for row,w in zip(MATRIX,exact.max(axis=0)):
        a,b=[float(row[k]) for k in ('zero_drive_max_cycle_W','zero_drive_128_W')]
        require((b>300)==(w>300),'Exact classification changed')
        if (a>300)!=(b>300):
            rows.append({**row,'exact_W':round(w,7)})
    require(len(rows)==6,'Resolution changes')
    save(out/'resolution.csv',rows)


def trial(out,work):
    legacy(out)
    solver=Solver(work)
    results=[]
    def run(name,c,inputs=INPUT,wait=DELAY,det=LIMITS,n=128,actions=None,detail=False):
        args=actions or port(wait)
        a=solver.run(c,n,inputs,port=args,detector=det)
        stats=summary(name,a,n,c.mode!='normal')
        results.append(dict(**stats,delay_open=args[0],delay_stop=args[1],delay_dump=args[2],
                            dump_ohm=round(1/args[3],4) if args[3] else 'absent'))
        if detail:
            save(out/(name+'.csv'),list(ledger(a,c,inputs)))
        print(name,stats['rows'],stats['flags'],stats['rolling_W'],stats['bus_max_V'],flush=True)
        return a

    normal=run('normal',DESIGN)
    require(normal['settled'].sum()==648 and not results[-1]['flags'],'Nominal delivery')
    zero=run('zero',replace(DESIGN,mode='off'))
    passive=run('preloaded',PASSIVE,detail=True)
    stuck=run('stuck',FAULT,detail=True)
    full=run('full',FULL,detail=True)
    joined=[dict(case=j+1,bank=r['bank'],source_row=r['source_row'],
                 **{key+'_'+k:round(float(a[k][j]),7) for key,a in
                    [('normal',normal),('zero',zero),('off230',passive),('stuck230',stuck),('stuck300',full)]
                    for k in ['peak_W','rolling_W','bus_max_V','trigger']}) for j,r in enumerate(MATRIX)]
    save(out/'paired.csv',joined)
    loss=(*LIMITS[:4],1,LIMITS[-1])
    run('lost feedback with independent witness',replace(FAULT,mode='lost'),
        det=(*LIMITS[:4],2,LIMITS[-1]))
    run('auxiliary loss with independent fault',replace(PASSIVE,injection=0),det=loss)
    run('lost feedback undiagnosed',replace(FAULT,mode='lost'))
    run('both dumps available',FAULT,actions=port(ohms=41))
    run('welded first break, delayed second',FAULT,actions=port(ohms=41,skew=(.25,0,0)))
    run('one failed dump, delayed survivor',FAULT,actions=port(skew=(0,0,.25)))
    run('one source cutoff late',FAULT,actions=port(skew=(0,.25,0)))
    run('all breaks failed',FAULT,STRESS,actions=(5000,DELAY,DELAY,1/82,1.5))
    run('all dumps failed',FAULT,STRESS,actions=(DELAY,DELAY,5000,0,1.5))
    run('source removal late',FAULT,STRESS,actions=(DELAY,32,DELAY,1/82,1.5))
    for desc,changes in [('D206 open',dict(diode=1e6)),('C35 open',dict(damped=0)),
                         ('one damping R open',dict(parallel=110)),('all damping open',dict(parallel=1e12)),
                         ('C36 residual',dict(direct=.01)),('C35 bypassed',dict(direct=1.22,damped=0))]:
        run(desc,replace(FAULT,**changes),STRESS)
    for c in (FAULT,FULL):
        for us in (.5,DELAY,1,1.5,2,4,8):
            run(f'140V / {c.preload}W / {us}us',c,STRESS,us)
    for n in (64,256,512):
        run('mesh '+str(n),FULL,STRESS,n=n)
    save(out/'study.csv',results)
    # Trace every cycle including energy still flowing after the physical path opens.
    for name,c,a in [('stuck',FAULT,stuck),('full',FULL,full),('preloaded',PASSIVE,passive)]:
        j=int(a['rolling_W'].argmax())
        tr=np.empty((520,17))
        solver.run(c,128,INPUT[j:j+1],trace=tr,port=port(),detector=LIMITS)
        save(out/(name+'-worst.csv'),[dict(case=j+1,**dict(zip(TRACE+['dump_mJ','flyback_mJ'],
              map(float,np.round(row,8))))) for row in tr])
    # Endpoint comparisons are stress grids, not distributions. No filtered rows.
    corners=[]
    for x,y,z,u,w in product((-1,1), repeat=5):
        for pre in (230,300):
            c=replace(FAULT,preload=pre,direct=.22*(1+x*.05),damped=1+y*.05,
                      lf=2.2*(1+z*.1),parallel=220/3*(1+u*.01))
            time=port(ohms=82*(1+w*.1))
            det=(287.85,312.,3.49,3.08,0,3.4)
            a=solver.run(c,96,STRESS,port=time,detector=det)
            corners.append(dict(preload_W=pre,direct_uF=c.direct,damped_uF=c.damped,lf_mH=c.lf,
                           parallel_ohm=c.parallel,sink_ohm=round(1/time[3],2),
                           **summary('slow threshold corner',a,96)))
    save(out/'corners.csv',corners)
    report=dict(status='HOLD',time_ms=4,nominal_rows=len(INPUT),detector=list(LIMITS),
                assumed_action_delay_us=DELAY,corner_rows=sum(x['rows'] for x in corners),
                corner_flags=sum(x['flags'] for x in corners),
                corner_max_sliding_W=max(x['rolling_W'] for x in corners),
                corner_max_bus_V=max(x['bus_max_V'] for x in corners))
    (out/'energy.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    verify(trial,OUT)
