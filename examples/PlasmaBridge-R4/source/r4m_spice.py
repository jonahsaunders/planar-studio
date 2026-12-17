"""Cross-check independent analog latch against event-driven integration."""
from pathlib import Path
import numpy as np
from damped_study import Solver,verify
from sense_bench.engine import Engine
from r4m_energy import OUT,FAULT,FULL,port,LIMITS,STRESS,DELAY
from sense_energy import G,B
from parts import require,save

DECK=Path(__file__).with_name('r4m_guard.cir.in').read_text()


def circuit(engine,row,c,delay=DELAY,step=100,example=None,*,template=DECK):
    vin,r,l,_,v=row
    current=np.sqrt(c.preload/r)
    deck=template
    for key,value in dict(V=v,RS=1/(G-1/495000),BIAS=B,SOURCE=vin*3.5*.87 if c.mode=='stuck' else 0,
                          LH=l*.001*3.18/3.2,CURRENT=current,VR=current*r,R=r,DELAY=delay,STEP=step).items():
        deck=deck.replace('@'+key+'@',str(value))
    require('@' not in deck,'Unexpanded deck')
    if example:
        example.write_text(deck)
    t,b,u,j,h,m,s=engine.run(deck,'time v(out) v(store) lload#branch v(resistor) v(memory) v(action)')
    require(t[-1]>=.003999 and np.isfinite(t+b+u+j+h+m+s).all(),'Incomplete SPICE trace')
    require(m[-1]>.9 and s[-1]>.9 and (s>.5).any(),'No latched interruption')
    event=lambda x:float(t[np.argmax(x>.5)]*1e6)
    require(np.all(s[np.argmax(s>.5):]>.5),'Latch dropped')
    times=np.linspace(0,.004,520*256+1)
    power=r*np.interp(times,np.r_[0,t],np.r_[current,j])**2
    p=(power[:-1]+power[1:])/2
    cumul=np.r_[0,p.cumsum()]
    def integral(y):
        return float(np.sum((y[1:]+y[:-1])*np.diff(t)*500))
    return dict(detect_us=event(m),break_us=event(s),peak_W=float(max(p.reshape(520,256).mean(axis=1))),
                rolling_W=float((cumul[256:]-cumul[:-256]).max()/256),bus_max_V=max(v,b.max()),
                C35_max_V=max(v,u.max()),load_mJ=integral(r*j*j),dump_mJ=integral(h*h/82),
                final_V=b[-1],final_bank_V=u[-1])


def trial(out,work):
    engine=Engine()
    solver=Solver(work)
    data=[]
    for c,delay in [(FAULT,DELAY),(FULL,DELAY),(FULL,4.)]:
        a=solver.run(c,256,STRESS,port=port(delay),detector=LIMITS)
        worst=int(a['rolling_W'].argmax())
        for i,row in enumerate(STRESS):
            path=out/'external-guard.cir' if c==FAULT and i==worst else None
            obs=circuit(engine,row,c,delay,example=path)
            data.append(dict(row=i+1,preload_W=c.preload,delay_us=delay,ohm=row[1],
                series_mH=row[2],initial_V=row[4],**{k:round(float(v),7) for k,v in obs.items()},
                **{'delta_'+k:round(float(v-a[k][i]),7) for k,v in obs.items()},
                over_300=int(obs['rolling_W']>300),changed=int((obs['rolling_W']>300)!=(a['rolling_W'][i]>300))))
        print(engine.version,len(data),'SPICE comparisons',flush=True)
    require(len(data)==324 and not any(r['changed'] for r in data),'SPICE classification changed')
    require(max(abs(r['delta_rolling_W']) for r in data)<1 and
            max(abs(r['delta_bus_max_V']) for r in data)<1 and
            max(abs(r['delta_break_us']) for r in data)<.1,'SPICE comparison diverged')
    save(out/'spice.csv',data)
    print({k:max(abs(r['delta_'+k]) for r in data) for k in obs},sum(r['changed'] for r in data))


if __name__=='__main__':
    verify(trial,OUT)
