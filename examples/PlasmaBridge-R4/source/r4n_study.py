"""R4N charge-path faults and independent load-break timing. Models only."""
from dataclasses import replace
from itertools import product
import numpy as np
from parts import require,save
from damped_study import Solver,DESIGN,INPUT,verify
from r4m_dual import GUARD
from r4m_energy import FAULT,FULL,STRESS,PASSIVE,summary
from r4n_board import OUT

# The two equal-drop ideal diodes form one unilateral constraint as long as
# either path survives. Resolve individual branches separately in ngspice.
FAILED = replace(FAULT,diode=1e6)


def exercise(out,work):
    solver=Solver(work)
    stats=[]
    def run(label,bank,inputs,opening=1.,other=1.,*,det=GUARD,steps=128,external=True):
        flags=dict(port=(opening,other,other,1/82,1.5),store_dump=(1/82,other),detector=det)
        a=solver.run(bank,steps,inputs,**flags) if external else solver.run(bank,steps,inputs)
        if not external:
            n=len(inputs)
            # With no switches or sinks there can be no independent interruption.
            # Report the actual load stress without interpreting missing actions as successful.
            from r4m_energy import screen
            mask=screen(a)
            entry=dict(scenario=label,rows=n,mesh=steps,expect_trip=1,flags=n,
                   **{k:int(v.sum()) for k,v in mask.items()},detected=0,incomplete=n,
                   crest_over_300=int(sum(a['crest_W']>300)))
            for k in stats[0]:
                if k not in entry:
                    entry[k]=round(float((min if '_min_' in k else max)(a[k])),7) if k in a else ''
        else:
            entry=summary(label,a,steps,bank.mode!='normal')
        entry.update(load_break_us=opening if external else '',other_actions_us=other if external else '',
                     external_model=int(external),charge_peak_A=round(float(max(a['D206_A'])),7))
        stats.append(entry)
        print(label,len(inputs),entry['flags'],entry['rolling_W'],entry['bus_max_V'],flush=True)
        return a

    for key,c in [('nominal',DESIGN),('zero',replace(DESIGN,mode='off')),
                  ('preloaded zero',PASSIVE),('stuck',FAULT),('full',FULL)]:
        run(key,c,INPUT)
    run('lost with witness',replace(FAULT,mode='lost'),INPUT,det=(*GUARD[:4],2,GUARD[-1]))
    run('auxiliary loss',replace(PASSIVE,injection=0),INPUT,det=(*GUARD[:4],1,GUARD[-1]))
    run('no external protection in load model',FAULT,STRESS,external=False)
    for key,c in [('both open',FAILED),('one survivor',FAULT),('full preload',FULL)]:
        for opening,other in product((1.,4.),repeat=2):
            run(f'{key} / {opening:g}-{other:g}',c,STRESS,opening,other)
    run('full preload split',FULL,INPUT,1.,4.)
    run('full preload delayed',FULL,INPUT,4.,4.)
    run('full preload split finer',FULL,STRESS,1.,4.,steps=500)
    save(out/'timing.csv',stats)
    corners=[]
    for signs in product((-1,1),repeat=5):
        x,y,z,u,w=signs
        c=replace(FULL,direct=.22*(1+x*.05),damped=1+y*.05,
                  lf=2.2*(1+z*.1),parallel=(220/3)*(1+u*.01))
        ohms=82*(1+w*.1)
        a=solver.run(c,128,STRESS,port=(1.,4.,4.,1/ohms,1.5),store_dump=(1/ohms,4.),
                     detector=(285.83,312.,3.0805,3.03,0,3.4))
        corners.append(dict(direct_uF=c.direct,damped_uF=c.damped,lf_mH=c.lf,
             parallel_ohm=c.parallel,dump_ohm=round(ohms,2),**summary('split delay',a,128)))
    save(out/'timing-corners.csv',corners)
    print('Split corners',sum(r['rows'] for r in corners),sum(r['flags'] for r in corners),
          max(r['rolling_W'] for r in corners),max(r['bus_max_V'] for r in corners))


if __name__=='__main__':
    verify(exercise,OUT)
