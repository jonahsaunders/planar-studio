"""Bound the initial power derivative and exercise the actual SPICE permit timing."""
import json
import numpy as np
from parts import rows,save,require
from r4q_transfer import OUT,PRIOR,circuit,Engine,MODES,DWELL,TRIP_LIMIT,BANK_LIMIT,PERIOD,replay
from damped_study import verify,INPUT
from r4n_spice import model
from r4q_load import network
from sense_energy import G,B
from r4q_transfer_check import check, TRIP, DESIGN, Solver


def late_rise(engine,key):
    # Some rows start with a falling current. Resolve the later positive
    # slope using the original unmodified deck and adaptive integration.
    vi,r,l,v=key
    deck=model('on','on',1.).replace('Bfly 0 load',network(3,330000)+'\nBfly 0 load')
    deck=deck.replace('4m 0 @STEP@n','8u 0 @STEP@n')
    j=np.sqrt(300/r)
    for name,val in dict(V=v,RS=1/(G-1/495000),BIAS=B,SOURCE=vi*3.5*.87,LH=l*.001*3.18/3.2,
                         CURRENT=j,VR=j*r,R=r,DELAY=4.,STEP=1).items():
        deck=deck.replace('@'+name+'@',str(val))
    t,current,land,action=engine.run(deck,'time lload#branch v(load) v(fast)')
    require(t[-1]>=PERIOD and np.all(np.diff(t)>0),'Boundary trace')
    before=action<.5
    gap=land-current*(r+.8)
    excess=r*current**2-300
    dt=np.diff(np.r_[0,t])
    window=np.cumsum(dt*(excess+np.r_[0,excess[:-1]])*.5)/PERIOD
    peak=max(window[t<=PERIOD])
    require(min(gap[before])<0<max(gap[before]) and min(excess[before])<0<max(excess[before])
            and peak>0,'Failed to resolve the late rise')
    return round(float(peak*1000),7)


def normal_deck(r,l,valid=True):
    # Independent DC fixture to exercise the SPICE permit and transition to low
    # loss operation. The actual closed-loop grid is handled by the C++ solver.
    v=(r+.84)*np.sqrt(230/r)
    deck=circuit((115,r,l,v),4.,'inserted',watts=0,valid=valid,duration=4000,step=100)
    supply,=[line for line in deck.splitlines() if line.startswith('Vfull bus')]
    require('L1 src f 2.2m ic=3\n' in deck,'Source model drift')
    return deck.replace(supply,'Vfull bus 0 '+str(v)).replace('L1 src f 2.2m ic=3\n','L1 src f 2.2m ic=0\n')


def qualification(out):
    engine=Engine()
    cases=[]
    for r,l in np.unique(INPUT[:,1:3],axis=0):
        for valid in (True,False):
            deck=normal_deck(r,l,valid)
            t,j,b,c,gate_a,gate_b,trip=engine.run(deck,
                'time lload#branch v(out) v(store) v(gatea) v(gateb) v(memory)')
            require(t[-1]>=.003999 and np.isfinite(t+j+b+c+gate_a+gate_b+trip).all(),'DC fixture trace')
            w=r*j**2
            end=float(w[-1])
            permit=''
            if valid:
                require(min(gate_a[-100:])>.5 and min(gate_b[-100:])>.5 and max(trip)<.5
                        and abs(end-230)<11.5 and max(w)<300 and max(max(b),max(c))<325,
                        'Failed DC run')
                permit=float(t[np.argmax(np.minimum(gate_a,gate_b)>.5)])
                require(abs(permit-DWELL)<.2e-6 and
                        max(np.maximum(gate_a,gate_b)[t<DWELL-.2e-6])<.5,'Early permit')
                permit=round(permit*1e6,6)
            else:
                require(max(gate_a)<.5 and max(gate_b)<.5 and min(trip[-100:])>.5 and end<.01,
                        'Invalid transfer released')
            cases.append(dict(load_ohm=r,series_mH=l,valid=int(valid),permit_us=permit,
                   peak_W=round(float(max(w)),6),at_4ms_W=round(end,6),tripped=int(max(trip)>.5)))
    save(out/'qualification.csv',cases)
    (out/'qualification.cir').write_text(normal_deck(100,6.14656))


def proof(out):
    # U is the voltage at LOAD_P and y the terminal beyond Lload. At I^2 R=300,
    # U*I <= Vbank*I - Rs*I^2 <= Vbank^2/(4 Rs) for positive U.
    # At U<=0 the freewheel solution only reduces positive current.
    surviving=min(min(a,b) for a,b,x,y in MODES.values())
    threshold=BANK_LIMIT**2/(4*TRIP_LIMIT)
    available=BANK_LIMIT**2/(4*surviving)
    require(available<TRIP_LIMIT,'Insufficient resistance at 325 V')
    base=rows(PRIOR/'power-window.csv')
    a={int(r['case']):r for r in base if r['preload_W']=='300' and r['delay_us']=='1'}
    table=[]
    late={}
    engine=Engine()
    for k,(vi,r,l,_,v) in enumerate(INPUT,1):
        j=np.sqrt(TRIP_LIMIT/r)
        # Include the legacy .02 ohm path and R4Q bleeds in the onset diagnosis.
        land=(v-.02*j)/(1+.02/110000)
        rising=land>(r+.8)*j
        failed=int(a[k]['history_over'])
        require(not rising or failed,'Unexpected initial derivative')
        delayed=''
        if failed and not rising:
            key=vi,r,l,v
            if key not in late:
                late[key]=late_rise(engine,key)
            delayed=late[key]
        worst=(BANK_LIMIT-(r+.8+surviving)*j)/(l*.001*3.18/3.2)
        # The expression omits the bleed and break resistance. If the ideal
        # unclamped land is negative, zero is a conservative bound instead.
        bound=max(worst,-(r+.8)*j/(l*.001*3.18/3.2))
        require(bound<0,'Current can increase at the boundary')
        table.append(dict(case=k,ohm=r,initial_A=round(float(j),9),baseline_rising=int(rising),
                          prior_over=failed,delayed_excess_mW=delayed,
                          upper_slope_A_per_s=round(float(bound),6)))
    save(out/'onset.csv',table)
    result=dict(initial_W=TRIP_LIMIT,stored_limit_V=BANK_LIMIT,one_section_min_ohm=surviving,
                resistance_boundary_ohm=round(threshold,7),max_feed_to_series_W=round(available,7),
                rising_before=sum(r['baseline_rising'] for r in table),
                delayed_rise=sum(r['delayed_excess_mW']!='' for r in table),
                largest_boundary_slope_A_per_s=max(r['upper_slope_A_per_s'] for r in table),
                status='Transfer only. No component or hardware qualification.')
    (out/'bound.json').write_text(json.dumps(result,indent=2)+'\n')


def refine(out):
    engine=Engine()
    data=[]
    records=rows(OUT/'matrix.csv')
    for mode in MODES:
        for delay in (1,4):
            group=[r for r in records if r['mode']==mode and int(r['delay_us'])==delay]
            for metric in ('post_W','stored_peak_V','limiter_peak_W','including_history_W'):
                row=max(group,key=lambda r:float(r[metric]))
                key=tuple(float(row[k]) for k in ('input_V','ohms','mH','start_V'))
                fine=replay(engine,key,delay,mode,step=5)
                require(fine['history_over']==int(row['history_over']),'Step-size classification change')
                data.append(dict(mode=mode,delay_us=delay,metric=metric,case=row['case'],
                            coarse=row[metric],fine=fine[metric],change=round(fine[metric]-float(row[metric]),8)))
    save(out/'refinement.csv',data)


def warm(out,work):
    # Secondary sensitivity only. Leave the 283 W trip of the main study intact.
    solver=Solver(work)
    data=[]
    for cycle in (None,10,240):
        a=check(solver,DESIGN,det=(275.,*TRIP[1:]),at=cycle)
        expected=648 if cycle is not None else 0
        require(sum(a['trigger']!=0)==expected and max(a['history_W'])<=300 and max(a['crest_W'])<=300
                and (expected or sum(a['settled'])==648),'Warm-path check')
        data.append(dict(stuck_cycle=cycle if cycle else 'none',rows=len(INPUT),detector_W=275,
                         break_delay_us=4,detected=expected,max_rolling_W=round(float(max(a['history_W'])),7),
                         max_instantaneous_W=round(float(max(a['crest_W'])),7),
                         over_300=int(sum(a['crest_W']>300))))
    save(out/'warm.csv',data)


def trial(out,work):
    proof(out)
    qualification(out)
    refine(out)
    warm(out,work)


if __name__=='__main__':
    verify(trial,OUT)
