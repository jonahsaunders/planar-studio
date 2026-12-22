"""Check full-cycle power across the fault boundary as well as after the fault."""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import numpy as np
from damped_study import INPUT,MATRIX,verify
from r4n_spice import model,Engine
from r4q_load import network,OUT
from sense_energy import G,B
from parts import save,require

PERIOD=1/130000
# Initial power is imposed as a stress condition. The extended window assumes
# constant prior dissipation for one period. Neither represents a measured history.
OPTIONS=((300,1),(300,4),(290,1),(280,4),(230,4))


def measure(t,p,prior):
    # First 60 us include all mixed pre/post windows. Use 512 intervals per cycle.
    n=512
    grid=np.arange(512*7+1)*(PERIOD/n)
    require(t[-1]>=grid[-1] and np.all(np.diff(t)>0),'Power coverage')
    v=np.interp(grid,np.r_[0.,t],np.r_[prior,p])
    bins=(v[1:]+v[:-1])*.5
    # Cumulative sums of the *difference* avoid false threshold crossings from
    # adding/subtracting the same near-limit prehistory hundreds of times.
    delta=np.r_[np.zeros(n),np.cumsum(bins-prior)]
    running=prior+(delta[n:]-delta[:-n])/n
    return max(running[n-1:]),max(running),max(v)


def group(args):
    vi,r,l,start=args
    engine=Engine()
    rows=[]
    for watts,delay in OPTIONS:
        current=np.sqrt(watts/r)
        deck=model('on','on',delay).replace('Bfly 0 load',network(3,330000)+'\nBfly 0 load')
        deck=deck.replace('4m 0 @STEP@n','60u 0 @STEP@n')
        for k,v in dict(V=start,RS=1/(G-1/495000),BIAS=B,SOURCE=vi*3.5*.87,LH=l*.001*3.18/3.2,
                        CURRENT=current,VR=current*r,R=r,DELAY=4.,STEP=10).items():
            deck=deck.replace('@'+k+'@',str(v))
        require('@' not in deck,'Deck drift')
        tap='fast' if delay==1 else 'action'
        t,j,b,c,m,s=engine.run(deck,f'time lload#branch v(out) v(store) v(memory) v({tap})')
        require(t[-1]>=59.999e-6 and np.isfinite(t+j+b+c+m+s).all(),'Incomplete circuit')
        def event(a):
            if not np.any(a>.5):
                return ''
            i=int(np.argmax(a>.5))
            require(min(a[i:])>.5,'Reset after detection')
            return round(float(t[i]*1e6),6)
        post,both,peak=measure(t,r*j*j,watts)
        rows.append(dict(preload_W=watts,delay_us=delay,detected_us=event(m),break_us=event(s),
            post_W=round(float(post),7),including_history_W=round(float(both),7),
            instantaneous_W=round(float(peak),7),post_over=int(post>300),
            history_over=int(both>300),crest_over=int(peak>300),
            stored_peak_V=round(float(max(max(b),max(c))),6)))
    return args,rows


def trial(out,work):
    # Stuck drive is imposed from time zero, independent of the commanded delay.
    # Solve each distinct electrical state, then retain all original row identities.
    keys=[(vi,r,l,v) for vi,r,l,delay,v in INPUT]
    require(len(set(keys))==216 and len(keys)==648,'Grid drift')
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:
        observations=dict(pool.map(group,sorted(set(keys))))
    table=[]
    for n,(key,src) in enumerate(zip(keys,MATRIX)):
        for obs in observations[key]:
            table.append(dict(case=n+1,bank=src['bank'],source_row=src['source_row'],
                input_V=key[0],ohms=key[1],mH=key[2],start_V=key[3],delay_cycles=INPUT[n,3],**obs))
    save(out/'power-window.csv',table)
    results=[]
    for w,d in OPTIONS:
        a=[r for r in table if r['preload_W']==w and r['delay_us']==d]
        results.append(dict(preload_W=w,delay_us=d,rows=len(a),unique_states=len(observations),
            **{k:sum(r[k] for r in a) for k in ('post_over','history_over','crest_over')},
            **{k:max(r[k] for r in a) for k in ('post_W','including_history_W','instantaneous_W','stored_peak_V')},
            no_trip_in_record=sum(r['break_us']=='' for r in a)))
        print(results[-1],flush=True)
    save(out/'power-summary.csv',results)


if __name__=='__main__':
    verify(trial,OUT)
