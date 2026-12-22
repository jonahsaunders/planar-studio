"""Independent nonlinear ngspice check for the trapped-charge comparison."""
from damped_study import Solver, verify
from parts import require,save
from r4m_dual import DEST,GUARD,OPEN,STRESS,port
from r4m_spice import DECK,Engine,circuit


def model(second):
    deck=DECK
    for i in range(156,159):
        deck=deck.replace(f'R{i} out store 220',f'R{i} out store 3e12')
    deck=deck.replace('v(watts)-285','v(watts)-283').replace('i(L1)-3.45','i(L1)-3.05')
    deck=deck.replace('abs(i(Vmeter))-3.04','abs(i(Vmeter))-3.0')
    if second:
        deck=deck.replace('Rdump resistor 0 82','''Rdump resistor 0 82
* Additional sink reaches the second node independently of the damping resistors.
Slocal store branch action 0 drain
Rlocal branch 0 82''')
    require('R158 out store 3e12' in deck and 'v(watts)-283' in deck and 'i(L1)-3.05' in deck
            and 'abs(i(Vmeter))-3.0' in deck and ('Slocal' in deck)==second,'Deck drift')
    return deck


def trial(out,work):
    solver=Solver(work)
    engine=Engine()
    results=[]
    for second in [False,True]:
        opts=dict(port=port(1.),detector=GUARD,store_dump=(1/82,1.) if second else None)
        # At 500 steps per 130 kHz period the 1 us action takes exactly 65
        # substeps. Preserve the unaligned 256-step discrepancy for comparison.
        coarse=solver.run(OPEN,256,STRESS,**opts)
        a=solver.run(OPEN,500,STRESS,**opts)
        worst=a['C35_max_V'].argmax()
        for i,row in enumerate(STRESS):
            example=out/'local-discharge.cir' if second and i==worst else None
            obs=circuit(engine,row,OPEN,delay=1.,template=model(second),example=example)
            results.append(dict(case=i+1,local=int(second),**{k:round(float(v),7) for k,v in obs.items()},
                coarse_delta_W=round(float(obs['rolling_W']-coarse['rolling_W'][i]),7),
                **{'delta_'+k:round(float(v-a[k][i]),7) for k,v in obs.items()},
                retained=int(abs(obs['final_bank_V'])>.1)))
        print(engine.version,len(results),'rows',flush=True)
    errors={k:max(abs(r['delta_'+k]) for r in results) for k in obs}
    print(errors)
    require(len(results)==216 and all(x['retained']!=x['local'] for x in results),'Charge classification')
    require(max(errors[k] for k in ('bus_max_V','final_bank_V','rolling_W'))<1,'SPICE disagreement')
    save(out/'spice.csv',results)


if __name__=='__main__':
    verify(trial,DEST)
