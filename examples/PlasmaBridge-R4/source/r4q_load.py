"""R4Q passive paths. Compare land voltage with remote charge and series current."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import math
import multiprocessing
import numpy as np
from parts import require,save
from r4n_tail import tail,Engine,WAVEFORMS,verify
from r4q_board import OUT,BLEEDS

NAMES=tuple(BLEEDS)
MODES={
    'R4N control':(0,False,False),
    'three branches':(3,False,False),
    'one open':(2,False,False),
    'only one left':(1,False,False),
    'external damping':(3,False,True),
    'full external':(3,True,True),
    'full external one open':(2,True,True)
}


def network(n,resistance):
    return '\n'.join(f'{ref} load 0 {resistance}' for ref in NAMES[:n])


def interrupted(kind,v,pf,mode):
    n,drain,brake=MODES[mode]
    deck=tail(kind,v,pf,drain,brake)
    # J124 and J5 are at 'load', *before* Lload. Do not move the new path to y.
    return deck.replace('Bfly 0 load',network(n,330000)+'\nBfly 0 load')


def batch(args):
    kind,v,pf=args
    engine=Engine()
    records=[]
    for mode in MODES:
        deck=interrupted(kind,v,pf,mode)
        t,b,c,x,y,i,j,h,f,a=engine.run(deck,
             'time v(out) v(store) v(load) v(y) l1#branch lload#branch i(Vprobe) v(fast) v(action)')
        require(t[-1]>=.003999 and np.isfinite(t+b+c+x+y+i+j+h+f+a).all() and
                np.all(np.diff(t)>0) and min(f[t>.00009])>.5 and min(a[t>.00009])>.5,'Trip or integration failure')
        def residual(signal):
            return round(float(max(abs(signal[t>=.0039]))),8)
        def cycle(p):
            e=np.r_[0,np.cumsum((p[1:]+p[:-1])*.5*np.diff(t))]
            period=1/130000
            end=t[t>=period+t[0]]
            return round(float(max(np.interp(end,t,e)-np.interp(end-period,t,e))/period),6)
        last=[residual(u) for u in (b,c,x,y,i,j)]
        records.append(dict(scenario=kind,initial_V=v,cap_pF=pf,mode=mode,
            branches=MODES[mode][0],late_out_V=last[0],late_store_V=last[1],late_land_V=last[2],
            late_terminal_V=last[3],late_filter_A=last[4],late_load_A=last[5],
            high_terminal_V=round(float(max(y)),6),low_terminal_V=round(float(min(y)),6),
            land_max_V=round(float(max(x)),6),land_min_V=round(float(min(x)),6),
            channel_cycle_W=cycle(y*h),land_over=int(last[2]>.1),remote_over=int(last[3]>.1),
            current_over=int(max(last[4:])>.01),tail_fail=int(max(last[:4])>.1 or max(last[4:])>.01)))
    return records


def passive(out):
    # No source, no grounding switch, no protection action. The resistor and the
    # lumped capacitor share a physical node. Do not extrapolate to an open cable.
    engine=Engine()
    tests=[]
    for count,cap,sign in product(range(4),(500,2000,2500,10000),(-1,1)):
        r=330000*(1+sign*(.01+75*50e-6))
        deck=f"""Isolated J124 capacitance only
.options reltol=1e-7 abstol=1p gmin=1e-14
Ctest load 0 {cap}p ic=325
{network(count,r)}
.tran 1u 4m 0 1u uic
.end"""
        t,v=engine.run(deck,'time v(load)')
        tau=r*cap*1e-12/count if count else math.inf
        ideal=325*math.exp(-.004/tau)
        require(t[-1]>=.0039999 and abs(v[-1]-ideal)<.001,'RC disagreement')
        tests.append(dict(branches=count,cap_pF=cap,ohms_each=r,initial_V=325,
                         tau_us=round(tau*1e6,6) if count else '',exact_V=round(ideal,8),
                         spice_V=round(float(v[-1]),8),above_point_one=int(v[-1]>.1),
                         continuous_each_W=round(325**2/r,6) if count else 0))
    save(out/'isolated.csv',tests)


def trial(out,work):
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:
        data=[r for a in pool.map(batch,product(WAVEFORMS,[180,230,300],[500,2000])) for r in a]
    save(out/'stop.csv',data)
    (out/'open.cir').write_text(interrupted('open',300,2000,'one open'))
    (out/'short.cir').write_text(interrupted('short',300,2000,'full external'))
    summary=[]
    for mode in MODES:
        a=[r for r in data if r['mode']==mode]
        summary.append(dict(mode=mode,rows=len(a),
             **{k:sum(r[k] for r in a) for k in ('land_over','remote_over','current_over','tail_fail')},
             **{k:max(r[k] for r in a) for k in ('late_land_V','late_terminal_V','late_load_A','channel_cycle_W')}))
        print(summary[-1],flush=True)
    save(out/'stop-summary.csv',summary)
    passive(out)


if __name__=='__main__':
    verify(trial,OUT)
