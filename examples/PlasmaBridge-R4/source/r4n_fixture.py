"""Imposed load transitions for simulation only. No real reactor parameters."""
from itertools import product
import json
import numpy as np
from damped_study import verify
from parts import require,save
from r4n_board import OUT
from r4n_spice import model,Engine
from sense_energy import G,B

# Define reproducible fault waveforms, never infer a discharge from these events.
WAVEFORMS={
    'open':'0 0 120u 0',
    'flash':'0 0 2u 0 2.05u 1 2.8u 1 2.85u 0',
    'conducting':'0 0 2u 0 2.05u 1',
    'extinction':'0 0 2u 0 2.05u 1 12u 1 12.05u 0',
    'restrike':'0 0 2u 0 2.05u 1 12u 1 12.05u 0 15u 0 15.05u 1',
    'short':'0 0 2u 0 2.05u 1',
}


def fixture(kind,v,pf,*,step=10,watch=False,preloaded=False,sink=False):
    # Simulated cable capacitance resides beyond the series inductance. Its
    # current crosses the terminal meter, separate from the dissipative load.
    deck=model('on','on',1.).replace('Rload y shunt @R@',f'''Vstate state 0 PWL({WAVEFORMS[kind]})
Cstray y shunt {pf}p ic={v}
Rleakage y shunt 100meg
Vprobe y terminal 0
Bchannel terminal shunt I=v(state)*'''+
        ('v(terminal,shunt)/1' if kind=='short' else 'max(0,v(terminal,shunt)-70)/150'))
    deck=deck.replace('4m 0 @STEP@n','120u 0 @STEP@n')
    if watch:
        deck=deck.replace('v(watts)-283','max(v(watts)-283,abs(v(y))-311)')
    # A separate *idealized* dissipative branch at the far side of Lload.
    # No semiconductor, energy rating, parasitic or lead model is implied.
    deck=deck.replace('Vmeter shunt 0 0','Vmeter shunt 0 0\nVabs y local 0\n'+
                      ('Babs local shunt I=max(0,v(local,shunt)-315)/5' if sink else 'Babs local shunt I=0'))
    if not preloaded:
        deck=deck.replace('L1 src f 2.2m ic=3','L1 src f 2.2m ic=0')
    for key,val in dict(V=v,RS=1/(G-1/495000),BIAS=B,SOURCE=125*3.5*.87 if preloaded else v,LH=.006108144,
                        CURRENT=0,VR=v,DELAY=4.,STEP=step).items():
        deck=deck.replace('@'+key+'@',str(val))
    require('@' not in deck and 'Bchannel' in deck and 'Tfast' in deck,'Bad fixture deck')
    return deck


def evaluate(engine,deck):
    t,b,c,v,i,h,mem,fast,slow,loss=engine.run(deck,
           'time v(out) v(store) v(y) i(Vmeter) i(Vprobe) v(memory) v(fast) v(action) i(Vabs)')
    require(np.isfinite(t+b+c+v+i+h+mem+fast+slow+loss).all() and
            t[-1]>=119.999e-6 and np.all(np.diff(t)>0),'Incomplete trace')
    def event(a):
        if not (a>.5).any():
            return None
        k=np.argmax(a>.5)
        require(min(a[k:])>.5,'Unlatched')
        return float(t[k]*1e6)
    def integrate(power):
        return np.r_[0,np.cumsum((power[1:]+power[:-1])*.5*np.diff(t))]
    def sliding(energy):
        period=1/130000
        edges=t[t>=t[0]+period]
        return float(max(np.interp(edges,t,energy)-np.interp(edges-period,t,energy))/period)
    signed=integrate(v*i)
    channel=integrate(v*h)
    voltage=max(abs(v))
    metrics=dict(terminal_max_V=max(v),terminal_min_V=min(v),abs_terminal_A=max(abs(i)),
              max_bank_V=max(max(b),max(c)),terminal_cycle_W=sliding(signed),
              channel_cycle_W=sliding(channel),terminal_mJ=1000*signed[-1],
              channel_mJ=1000*channel[-1],detect_us=event(mem),break_us=event(fast),
              other_us=event(slow),residual_terminal_V=v[-1],
              absorber_peak_W=max(v*loss),absorber_mJ=1000*integrate(v*loss)[-1])
    result={k:round(float(x),6) if x is not None else '' for k,x in metrics.items()}
    result.update(terminal_outside=int(voltage>325 or min(v)<0),
                  power_outside=int(max(metrics['terminal_cycle_W'],metrics['channel_cycle_W'])>300))
    return result,(t,b,c,v,i,h)


def trial(out,work):
    engine=Engine()
    results=[]
    traces=[]
    for kind,v,pf,mode,hot in product(WAVEFORMS,(180,230,300),(500,2000),range(3),(False,True)):
        watch=mode>0
        deck=fixture(kind,v,pf,watch=watch,preloaded=hot,sink=mode==2)
        stats,trace=evaluate(engine,deck)
        row=dict(scenario=kind,initial_V=v,cap_pF=pf,terminal_monitor=int(watch),absorber=int(mode==2),
                 stuck=int(hot),**stats)
        results.append(row)
        if v==230 and pf==500 and not hot:
            if kind=='extinction' and mode in (0,2):
                (out/('extinction.cir' if mode==0 else 'absorber.cir')).write_text(deck)
            # Store extrema together with a regular grid for local replay.
            t,*waves=trace
            picks=set(np.searchsorted(t,np.arange(0,120,.15)*1e-6).clip(0,len(t)-1))
            for wave in waves:
                picks.update([np.argmax(wave),np.argmin(wave)])
            idx=sorted(picks)
            traces.append(dict(row=row,points=np.round(np.column_stack((t*1e6,*waves))[idx],6).tolist()))
    save(out/'fixture.csv',results)
    (out/'fixture-traces.json').write_text(json.dumps(traces,separators=(',',':'))+'\n')
    for kind in WAVEFORMS:
        cases=[r for r in results if r['scenario']==kind]
        print(kind,len(cases),sum(r['terminal_outside'] for r in cases),
              sum(r['power_outside'] for r in cases),max(r['terminal_max_V'] for r in cases))


if __name__=='__main__':
    verify(trial,OUT)
