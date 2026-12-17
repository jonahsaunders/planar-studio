"""Offline feasibility only. The three independent actions are absent from the PCB."""
from itertools import product
import numpy as np
from damped_study import verify,Solver,INPUT,DESIGN,replace,compact,PORT
from protect_board import OUT
from parts import require,save


UNIQUE=np.array([[140,r,l,0,v] for r,l,v in np.unique(INPUT[:,[1,2,4]],axis=0)])
NEVER=5000
DEFAULT=(4,4,4,1/82,1.5)
PRE=replace(DESIGN,mode='off',preload=230,initial=3)


def summarize(c,a,port,samples):
    row=compact(c,a,samples)
    return {**row,'L1_initial_A':c.initial,'load_initial_W':c.preload,'source':c.mode,
        **{k:t if t<NEVER else 'absent' for k,t in zip(('break_us','stop_us','dump_us'),port)},
        'shunt_ohm':round(1/port[3],4) if port[3] else 'absent','diode_V':port[4],
        'above_4A':int(sum(a['L1_A']>4)),'above_3p2A':int(sum(a['load_A']>3.2)),
        'crest_above_300':int(sum(a['crest_W']>300)),
        **{k:round(float(max(a[k])),7) for k in PORT}}


def trial(out,work):
    engine=Solver(work)
    records=[]
    def run(name,c=PRE,port=DEFAULT,samples=96,u=UNIQUE):
        bank=replace(c,name=name)
        a=engine.run(bank,samples,u,port=port)
        row=summarize(bank,a,port,samples)
        records.append(row)
        return row,a
    cases=[]
    for i,j in product([0,1.5,3],[0,230]):
        c=replace(PRE,initial=i,preload=j)
        for label,port in [('R4D', (NEVER,NEVER,NEVER,0,1.5)),('break only',(4,0,NEVER,0,1.5)),
                         ('three actions',DEFAULT)]:
            row,a=run(label,c,port,128)
            if label=='R4D':
                require((row['over_300']==16 and row['negative']==42) if (i,j)==(3,230) else True,'Control changed')
                compare=engine.run(c,128,UNIQUE)
                require(all(np.array_equal(a[k],v) for k,v in compare.items()),'Legacy replay')
            else:
                require(row['residual_uJ']<.5,'Numerical balance')
            if label=='three actions':
                require(not any(row[k] for k in ('over_300','rolling_over_300','above_325','negative','above_4A',
                        'above_3p2A','crest_above_300')),'External screen regression')
            if (i,j)==(3,230):
                cases.extend(dict(scenario=label,ohm=r,Lseries_mH=l,initial_V=v,
                     **{k:round(float(vec[n]),7) for k,vec in a.items()})
                     for n,(_,r,l,_,v) in enumerate(UNIQUE))
    save(out/'shutdown-cases.csv',cases)
    stuck=replace(PRE,mode='stuck')
    for mode in (PRE,stuck):
        for t in (0,1,2,4,6,8,10,12,16,32):
            run('latency',mode,(t,t,t,1/82,1.5),128)
    for label,o,t,h,r,f in [
         ('break failed',NEVER,4,4,82,1.5),('break and dump failed',NEVER,4,NEVER,0,1.5),
         ('source late',4,32,4,82,1.5),('dump failed',4,4,NEVER,0,1.5),
         ('dump late',4,4,32,82,1.5),('low conductance',4,4,4,164,1.5),
         ('low freewheel drop',4,4,4,82,.5),('high freewheel drop',4,4,4,82,2.5),
         ('one-cycle lag',12,4,4,82,1.5),('zero forward drop proxy',4,4,4,82,0)]:
        run(label,stuck,(o,t,h,1/r if r else 0,f))
    for label,kwargs in [('C35 open',dict(damped=0)),('C36 reduced to 10n',dict(direct=.01)),
            ('D206 open',dict(diode=1e6)),('one bank R open',dict(parallel=110)),
            ('all bank R open',dict(parallel=1e12)),('supply lost',dict(injection=0))]:
        run(label,replace(stuck,**kwargs))
    # All historical inputs and preloaded maximum drive, plus one high-current challenge.
    for bank in [stuck,replace(stuck,initial=4),replace(stuck,preload=300)]:
        run('all original rows',bank,DEFAULT,128,INPUT)
    # Compare independent end-to-end deadlines for redundant series paths and paired sinks.
    # Each source cutoff must remove the entire modeled drive independently. No device is specified.
    redundant=[]
    for t in (4,6,8,12):
        for key,ohms in [('both paths',41),('one complete channel unavailable',82)]:
            c=replace(stuck,name=key)
            port=(t,t,t,1/ohms,1.5)
            a=engine.run(c,128,INPUT,port=port)
            redundant.append(summarize(c,a,port,128))
    save(out/'redundancy.csv',redundant)
    save(out/'shutdown.csv',records)
    corners=[]
    for x,y,z,u,w in product((-1,1),repeat=5):
        c=replace(stuck,name='external 4 us',direct=.22*(1+x*.05),damped=1+y*.05,lf=2.2*(1+z*.10),parallel=(220/3)*(1+u*.01))
        port=(4,4,4,1/(82*(1+w*.10)),1.5)
        a=engine.run(c,64,UNIQUE,port=port)
        corners.append(dict(c36_uF=c.direct,c35_uF=c.damped,lf_mH=c.lf,rd=c.parallel,**summarize(c,a,port,64)))
    save(out/'shutdown-corners.csv',corners)
    refine=[]
    for command in (PRE,stuck):
        prev=None
        for n in (64,128,256):
            a=engine.run(command,n,UNIQUE,port=DEFAULT)
            refine.append(dict(samples=n,mode=command.mode,**{k:round(max(abs(a[k]-prev[k])),7) if prev else ''
                 for k in ['rolling_W','bus_max_V','load_mJ','dump_mJ','flyback_mJ','L1_A']}))
            prev=a
    save(out/'shutdown-convergence.csv',refine)
    alternatives=[]
    for cf,r in product((.01,.022,.047,.082,.10,.15,.22),(73,120,220,500,1500)):
        c=replace(PRE,direct=cf,parallel=r)
        a=engine.run(c,64,UNIQUE)
        alternatives.append(dict(direct_uF=cf,bank_ohm=r,**compact(c,a,64)))
    save(out/'passive-options.csv',alternatives)
    print('R4P conditional interruption screens',len(records),'corner rows',len(corners)*len(UNIQUE))


if __name__=='__main__':
    verify(trial,OUT)
