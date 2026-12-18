"""Transfer-state limiter experiment. Offline only, no board or hardware control."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import multiprocessing
import numpy as np
from damped_study import INPUT, MATRIX, verify
from parts import rows, save, require
from r4q_load import OUT as PRIOR, network
from r4q_window import PERIOD, measure
from r4n_spice import model, Engine
from sense_energy import G, B

OUT=PRIOR.parent/'transfer'
# Independent bypasses across normally inserted series losses. Differential cases
# retain full charge, full L1 and load currents, legacy detection and actuation times.
# The control ties both bypasses on. No protection or voltage credit for that fault.
MODES={
    'inserted':(100.,100.,False,False),
    'A bypass stuck':(100.,90.,True,False),
    'B bypass stuck':(90.,100.,False,True),
    'both bypasses stuck':(100.,100.,True,True),
}
PROFILES=tuple(product(MODES,(1,4)))
DET=283.
TRIP_LIMIT=300.
BANK_LIMIT=325.
DWELL=8*PERIOD
LOW_BUS=16.


def limiter(mode,valid=True):
    ra,rb,a,b=MODES[mode]
    # Local latches do not depend on the main trip observer. At transfer the
    # independent qualification timers must have been cleared and verified.
    # A missing valid input leaves its shunt open. No retry during a record.
    parts=['* EXTERNAL TRANSFER MODEL. Behavioral study, no physical part ratings.',
           'RlimA out mid '+str(ra),'RlimB mid protect '+str(rb),
           '.model bypass sw (Ron=.01 Roff=1e10 Vt=.5 Vh=.01)']
    for tag,weld,left,right in [('A',a,'out','mid'),('B',b,'mid','protect')]:
        parts.extend([
            f'Vvalid{tag} valid{tag} 0 {int(valid)}',
            f'Bsense{tag} raw{tag} 0 V=max(0,v(y)*i(Vmeter))',
            f'Rsense{tag} raw{tag} sense{tag} 1k',
            f'Csense{tag} sense{tag} 0 100p ic=0',
            f'Btrip{tag} 0 latch{tag} I=(1-v(latch{tag}))*0.5*(1+tanh(max(v(sense{tag})-{DET},0.5-v(valid{tag}))/.005))',
            f'Clatch{tag} latch{tag} 0 5n ic=0',
            f'Rkeep{tag} latch{tag} 0 1e10',
            f'Rqual{tag} valid{tag} qual{tag} {DWELL/np.log(2)*1e9:.12g}',
            f'Cqual{tag} qual{tag} 0 1n ic=0',
            (f'Vstuck{tag} gate{tag} 0 1' if weld else
             f'Bpermit{tag} gate{tag} 0 V=(v(qual{tag})>.5)*(v(latch{tag})<.5)*(v(valid{tag})>.5)*(v(memory)<.5)'),
            f'Sbypass{tag} {left} {right} gate{tag} 0 bypass'])
    return '\n'.join(parts)


def circuit(key,delay,mode,*,step=20,watts=300.,valid=True,duration=80):
    vi,r,l,v=key
    current=np.sqrt(watts/r)
    deck=model('on','on',delay)
    require(deck.count('Spath out load')==1,'Original path missing')
    deck=deck.replace('Spath out load',limiter(mode,valid)+'\nSpath protect load')
    deck=deck.replace('Bfly 0 load',network(3,330000)+'\nBfly 0 load')
    # Request earlier isolation on a falling bus. The historical threshold is
    # retained in the unmodified R4Q control and in the delay comparison.
    require('3.5-v(out)' in deck,'Missing low bus detector')
    deck=deck.replace('3.5-v(out)',f'max({LOW_BUS}-v(out),.5-min(v(valida),v(validb)))')
    # Load-side connection has no shunt C. Let KCL set this algebraic node.
    deck=deck.replace(' v(load)=@V@','').replace('4m 0 @STEP@n',f'{duration}u 0 @STEP@n')
    for k,value in dict(V=v,RS=1/(G-1/495000),BIAS=B,SOURCE=vi*3.5*.87,LH=l*.001*3.18/3.2,
                        CURRENT=current,VR=current*r,R=r,DELAY=4.,STEP=step).items():
        deck=deck.replace('@'+k+'@',str(value))
    require('@' not in deck and 'Spath protect load' in deck and 'R161 load 0' in deck,'Deck expansion')
    return deck


def replay(engine,key,delay,mode,*,step=20,watts=300.,trace=None,**opts):
    deck=circuit(key,delay,mode,step=step,watts=watts,**opts)
    tap='action' if delay==4 else 'fast'
    names=f'time lload#branch v(out) v(store) v(load) v({tap}) v(memory) v(mid) v(protect) v(gatea) v(gateb) l1#branch'
    t,j,b,c,x,s,m,mid,prot,ga,gb,i=engine.run(deck,names)
    require(t[-1]>=opts.get('duration',80)*1e-6-1e-12 and t[-1]>DWELL and
            np.isfinite(t+j+b+c+x+s+m+mid+prot+ga+gb+i).all(),'Incomplete trace')
    def event(a):
        k=np.flatnonzero(a>.5)
        if not len(k):
            return ''
        require(min(a[k[0]:])>.5,'Latch or trip chatter')
        return round(float(t[k[0]]*1e6),7)
    ra,rb,wa,wb=MODES[mode]
    require((max(ga)>.5)==wa and (max(gb)>.5)==wb,'Bypass enabled under preload')
    w=key[1]*j*j
    pa=(b-mid)**2/ra
    pb=(mid-prot)**2/rb
    post,mixed,crest=measure(t,w,watts)
    def joules(p):
        return float((np.diff(t)*(p[1:]+p[:-1])*.5).sum()+t[0]*p[0])
    if trace is not None:
        trace.mkdir(exist_ok=True)
        (trace/'survivor.cir').write_text(deck)
        # Retain adaptive samples at the break, plus decimated series and all extrema.
        indices=set(range(0,len(t),10))|{len(t)-1}
        for a in (w,b,c,x,pa,pb,prot-x,s,m):
            indices.update([int(np.argmax(a)),int(np.argmin(a)),int(np.argmax(abs(np.diff(a))))])
        save(trace/'survivor.csv',[dict(time_us=round(float(t[n])*1e6,9),**{
            k:round(float(arr[n]),9) for k,arr in [('load_A',j),('load_W',w),('out_V',b),('store_V',c),
            ('land_V',x),('limiter_A_W',pa),('limiter_B_W',pb),('break_V',prot-x),('break_signal',s)]})
            for n in sorted(indices)])
    # The untouched pre-fault cycle itself is also a valid window. Do not
    # advertise a positive margin based on the first post-fault time increment.
    mixed=max(mixed,watts)
    result=dict(mode=mode,delay_us=delay,detected_us=event(m),break_us=event(s),
            post_over=int(post>300),history_over=int(mixed>300),crest_over=int(crest>300),
            bank_over=int(max(max(b),max(c))>325 or min(min(b),min(c))<0),
            current_over=int(max(abs(i))>4 or max(abs(j))>3.2))
    metrics=dict(post_W=post,including_history_W=mixed,instantaneous_W=crest,
             stored_peak_V=max(max(b),max(c)),land_min_V=min(x),break_peak_V=max(abs(prot-x)),
             max_amps=max(abs(j)),filter_A=max(abs(i)),limiter_peak_W=max(max(pa),max(pb)),
             limiter_A_mJ=joules(pa)*1000,limiter_B_mJ=joules(pb)*1000,load_mJ=joules(w)*1000,
             residual_load_W=w[-1])
    return dict(result,**{k:round(float(v),8) for k,v in metrics.items()})


def batch(key):
    engine=Engine()
    return key,[replay(engine,key,d,mode) for mode,d in PROFILES]


def trial(out,work):
    keys=[(vi,r,l,v) for vi,r,l,delay,v in INPUT]
    require(len(keys)==648 and len(set(keys))==216,'Original matrix required')
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:
        observations=dict(pool.map(batch,sorted(set(keys))))
    before={(int(r['case']),int(r['delay_us'])):r for r in rows(PRIOR/'power-window.csv') if r['preload_W']=='300'}
    data=[]
    for i,(key,src) in enumerate(zip(keys,MATRIX),1):
        for obs in observations[key]:
            ref=before[i,obs['delay_us']]
            require((ref['bank'],ref['source_row'])==(src['bank'],src['source_row']) and
                    tuple(float(ref[n]) for n in ('input_V','ohms','mH','start_V'))==key and
                    float(ref['delay_cycles'])==INPUT[i-1,3],'Row mismatch')
            data.append(dict(case=i,bank=src['bank'],source_row=src['source_row'],input_V=key[0],
                ohms=key[1],mH=key[2],start_V=key[3],delay_cycles=INPUT[i-1,3],preload_W=300,
                prior_over=int(ref['history_over']),prior_W=ref['including_history_W'],**obs))
    save(out/'matrix.csv',data)
    results=[]
    for mode,d in PROFILES:
        a=[r for r in data if r['mode']==mode and r['delay_us']==d]
        require(len(a)==648 and sum(r['prior_over'] for r in a)==234,'Baseline drift')
        summary=dict(mode=mode,delay_us=d,rows=len(a),unique_states=len(observations),
            prior_over=234,corrected=sum(r['prior_over'] and not r['history_over'] for r in a),
            new_failures=sum(not r['prior_over'] and r['history_over'] for r in a),
            missing_trip=sum(r['break_us']=='' for r in a),
            **{k:sum(r[k] for r in a) for k in ('post_over','history_over','crest_over','bank_over','current_over')},
            **{k:max(r[k] for r in a) for k in ('post_W','including_history_W','instantaneous_W',
                'stored_peak_V','break_peak_V','filter_A','max_amps','limiter_peak_W','limiter_A_mJ','limiter_B_mJ')})
        results.append(summary)
        print(summary,flush=True)
    save(out/'summary.csv',results)
    worst=max((r for r in data if r['mode']=='A bypass stuck' and r['delay_us']==4),key=lambda r:r['limiter_B_mJ'])
    replay(Engine(),keys[worst['case']-1],4,'A bypass stuck',step=5,trace=out)
    for r in results:
        if r['mode']=='both bypasses stuck':
            require(r['history_over']==234 and not r['corrected'] and not r['new_failures'],'Lost positive control')
        else:
            require(r['corrected']==234 and not any(r[k] for k in ('history_over','post_over','crest_over',
                    'missing_trip','current_over','bank_over')),'Protection screen '+r['mode'])


if __name__=='__main__':
    verify(trial,OUT)
