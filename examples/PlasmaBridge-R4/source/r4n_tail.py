"""Isolate the effect of a hypothetical third, load-side discharge path."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import multiprocessing
import numpy as np
from r4n_fixture import fixture,WAVEFORMS,Engine,verify,OUT
from parts import require,save


def tail(kind,v,pf,drain,brake=False):
    deck=fixture(kind,v,pf,watch=True,sink=True,step=50)
    # Impose the same end-of-test stop on both sides of the comparison.
    deck=deck.replace('120u 0 50n uic','4m 0 50n uic')
    deck=deck.replace('Bset one memory I=', '''Vstop stop 0 PWL(0 0 80u 0 80.01u 1)
Bset one memory I=''').replace('tanh(v(demand)/.001)','tanh(max(v(demand),v(stop)-.5)/.001)')
    deck=deck.replace('Vabs y local 0','''Vabs y local 0
Vdis y endpoint 0
Send endpoint returnpath action 0 drain
Rend returnpath shunt '''+('1000' if drain else '1e12'))
    require('4m 0 50n uic' in deck and 'v(stop)-.5' in deck,'Stop model drift')
    # Keep both the on-board freewheel path and the original lead resistance.
    # In the third comparison only, introduce series dissipation in the external
    # fixture on the delayed stop signal. The bypass is an idealized switch.
    deck=deck.replace('Rlead z y .8','Rlead z line .8\n'+
        ('''Sbypass line y 0 action series
Rbrake line y 10''' if brake else 'Vwire line y 0'))
    return deck


def pair(args):
    kind,v,pf=args
    engine=Engine()
    rows=[]
    for drain,brake in [(False,False),(True,False),(True,True)]:
        deck=tail(kind,v,pf,drain,brake)
        t,b,c,y,i,j,fast,slow,d,clamp,line=engine.run(deck,
            'time v(out) v(store) v(y) l1#branch lload#branch v(fast) v(action) i(Vdis) i(Vabs) v(line)')
        require(t[-1]>.003999 and np.isfinite(t+b+c+y+i+j+fast+slow+d+clamp+line).all()
                and min(fast[t>.00009])>.5 and min(slow[t>.00009])>.5,'Truncated trip')
        def integral(p):
            return round(float(np.sum((p[1:]+p[:-1])*.5*np.diff(t)*1000)),8)
        def late(x):
            return round(float(max(abs(x[t>=.0039]))),8)
        rows.append(dict(scenario=kind,initial_V=v,cap_pF=pf,load_discharge=int(drain),brake=int(brake),
            break_us=round(float(t[np.argmax(fast>.5)]*1e6),6),
            action_us=round(float(t[np.argmax(slow>.5)]*1e6),6),
            max_terminal_V=round(float(max(y)),6),min_terminal_V=round(float(min(y)),6),
            tail_out_V=late(b),tail_store_V=late(c),tail_terminal_V=late(y),
            tail_L1_A=late(i),tail_load_A=late(j),absorber_mJ=integral(y*clamp),
            discharge_mJ=integral(y*d),discharge_peak_W=round(float(max(y*d)),6),
            brake_mJ=integral((line-y)**2/10),brake_peak_W=round(float(max((line-y)**2/10)),6)))
    return rows


def trial(out,work):
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:
        rows=[r for twins in pool.map(pair,product(WAVEFORMS,[180,230,300],[500,2000])) for r in twins]
    save(out/'tail.csv',rows)
    (out/'tail.cir').write_text(tail('extinction',300,500,True))
    (out/'short.cir').write_text(tail('short',300,500,True,True))
    for drain,brake in [(0,0),(1,0),(1,1)]:
        a=[r for r in rows if r['load_discharge']==drain and r['brake']==brake]
        print(drain,len(a),sum(r['tail_terminal_V']>.1 for r in a),
              {k:max(r[k] for r in a) for k in a[0] if k.startswith('tail_') or k.startswith('discharge_')})


if __name__=='__main__':
    verify(trial,OUT)
