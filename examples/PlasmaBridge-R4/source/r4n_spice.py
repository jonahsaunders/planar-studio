"""Resolve both charge paths and split timing independently in libngspice."""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
from r4m_spice import DECK,Engine,circuit
from damped_study import Solver,verify
from r4m_dual import GUARD
from r4n_study import FAULT,FULL,FAILED,STRESS,OUT
from parts import save,require

CASES={
    'R4M open':('open','absent',FAULT,4.),
    'R4N intact':('on','on',FAULT,4.),
    'D206 open':('open','on',FAULT,4.),
    'D209 open':('on','open',FAULT,4.),
    'both open':('open','open',FAULT,4.),
    'short':('short','on',FAULT,4.),
    'full late':('on','on',FULL,4.),
    'full split':('on','on',FULL,1.),
}


def model(a,b,opening):
    def branch(ref,mode):
        if mode=='absent':
            return '* No '+ref
        if mode=='open':
            return '* '+ref+' open'
        if mode=='short':
            return 'R'+ref+' out store .02'
        return 'B'+ref+' out store I=max(0,v(out,store)-1.5)/.02'
    deck=DECK.replace('R4M independent detector and one surviving isolation train',
                      'Charge network '+a+' / '+b+' with external protection')
    deck=deck.replace('B206 out store I=max(0,v(out,store)-1.5)/.02',
                      branch('206',a)+'\n'+branch('209',b))
    deck=deck.replace('v(watts)-285','v(watts)-283').replace('i(L1)-3.45','i(L1)-3.05')
    deck=deck.replace('abs(i(Vmeter))-3.04','abs(i(Vmeter))-3.0')
    deck=deck.replace('Rdump resistor 0 82','''Rdump resistor 0 82
Slocal store branch action 0 drain
Rlocal branch 0 82''')
    if opening!=4.:
        deck=deck.replace('Spath out load 0 action series',f'''Spath out load 0 fast series
Tfast input 0 fast 0 Z0=50 TD={opening}u IC=0,0,0,0
Rfast fast 0 50''')
    require('v(watts)-283' in deck and 'i(L1)-3.05' in deck and 'Slocal' in deck and
            ('Tfast' in deck)==(opening!=4.) and ('B206 ' in deck)==(a=='on')
            and ('B209 ' in deck)==(b=='on'),'SPICE template')
    return deck


def batch(args):
    name,out=args
    engine=Engine()
    a,b,c,opening=CASES[name]
    deck=model(a,b,opening)
    rows=[]
    for i,row in enumerate(STRESS):
        example=out/'split-delay.cir' if i==0 and name=='full split' else None
        obs=circuit(engine,row,c,delay=4.,example=example,template=deck)
        # The inherited observer measures v(action), i.e. source and shunt timing.
        obs['slow_us']=obs.pop('break_us')
        rows.append(dict(scenario=name,case=i+1,ohm=row[1],series_mH=row[2],initial_V=row[4],
                preload_W=c.preload,break_delay_us=opening,
                **{k:round(float(v),7) for k,v in obs.items()},
                over_325=int(max(obs['bus_max_V'],obs['C35_max_V'])>325),
                over_300=int(max(obs['rolling_W'],obs['peak_W'])>300)))
    print(engine.version,name,sum(r['over_325'] for r in rows),sum(r['over_300'] for r in rows),
          max(r['bus_max_V'] for r in rows),max(r['rolling_W'] for r in rows),flush=True)
    return rows


def trial(out,work):
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:
        batches=dict(zip(CASES,pool.map(batch,[(k,out) for k in CASES])))
    solver=Solver(work)
    data=[]
    for label,batch_rows in batches.items():
        a,b,c,opening=CASES[label]
        if label!='short':
            bank=c if 'on' in (a,b) else FAILED
            comparison=solver.run(bank,500,STRESS,port=(opening,4.,4.,1/82,1.5),
                                  store_dump=(1/82,4.),detector=GUARD)
        for i,row in enumerate(batch_rows):
            for key in ('bus_max_V','C35_max_V','rolling_W','load_mJ'):
                row['delta_'+key]='' if label=='short' else round(float(row[key]-comparison[key][i]),7)
            data.append(row)
    save(out/'fault-spice.csv',data)


if __name__=='__main__':
    verify(trial,OUT)
