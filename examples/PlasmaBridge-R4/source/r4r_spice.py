"""Offline #39 transfer study. Keep forced entries and interlocked entries separate."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import multiprocessing
import numpy as np
from parts import ROOT, rows, save, require
from damped_study import INPUT, verify
from r4q_transfer import PERIOD, Engine, circuit, MODES, OUT as ORIGINAL
from r4q_window import measure

OUT = ROOT/'R4R'/'review'
# Sensitivity points only. These are not three interchangeable device models.
PF = (160,338,3320)
CASES = tuple(product(('established','cold','blocked','guarded'),tuple(MODES)[:3],(1,4))) + (
    ('cold','both bypasses stuck',4),('guarded','both bypasses stuck',4))
NODES = {'ENTRY':'out','LINK':'mid','EXIT':'protect'}


def build(key,state,mode,delay,pf,step):
    # In the blocked fixture an external series contact was already open.
    # No credit for opening a closed contact instantaneously at detection.
    require((state,mode,delay) in CASES,'Unknown transient profile')
    watts = 260. if state=='guarded' else 300.
    deck = circuit(key,delay,mode,step=step,watts=watts,duration=60)
    if state in ('guarded','blocked'):
        require(deck.count('-283')==3,'Threshold count')
        deck = deck.replace('-283.0','-259.5').replace('-283,','-259.5,')
    ra,rb,wa,wb = MODES[mode]
    deck = deck.replace('Ron=.01 Roff','Ron=.019 Roff')
    # Solve the static load land KCL at the imposed inductor current. Account
    # for shunts, series switch and freewheel clamp in the initial drop.
    j = np.sqrt(watts/key[1])
    eq = [1/(1/r+(1/.019 if on else 1e-10)) for r,on in [(ra,wa),(rb,wb)]]
    series = sum(eq)+.02
    land = (key[3]-series*j)/(1+series/110000)
    if land < -1.5:
        land = (key[3]-series*(j+1.5/.02))/(1+series*(1/110000+1/.02))
    i = (key[3]-land)/series if state=='established' else 0.
    for k,(name,left,right,r) in enumerate([('A','out','mid',ra),('B','mid','protect',rb)]):
        original = f'Rlim{name} {left} {right} {r}'
        require(deck.count(original)==1,'R4Q model drift')
        lines = [f'Cds{name} {left} {right} {pf}p ic={i*eq[k]:.12g}']
        for row in range(2):
            ref = 301+4*k+2*row
            node = name+str(row+1)
            lines += [f'R{ref} {left} {node} {r}',f'R{ref+1} {node} {right} {r}']
        deck = deck.replace(original,'\n'.join(lines))
    if state=='blocked':
        require('Spath protect load 0 ' in deck,'Missing external breaker')
        tap = 'action' if delay==4 else 'fast'
        deck = deck.replace(f'Spath protect load 0 {tap} series',
            '* Prior cycle was already over the trip point. Both contacts start inhibited.\n'
            'VblockA lockA 0 1\nVblockB lockB 0 1\n'
            'SblockA protect isol 0 lockA series\nSblockB isol load 0 lockB series')
    return deck, watts


def run(engine,key,profile,pf=3320,step=20,trace=None):
    state,mode,delay = profile
    deck,prior = build(key,*profile,pf,step)
    tap = 'action' if delay==4 else 'fast'
    names = f'time lload#branch v(out) v(store) v(load) v(mid) v(protect) v({tap}) l1#branch v(gatea) v(gateb)'
    t,j,v,u,x,m,h,s,i,a,b = engine.run(deck,names)
    require(t[-1]>=59.9999e-6 and np.isfinite(t+j+v+u+x+m+h+s+i+a+b).all(),'Incomplete trace')
    ra,rb,wa,wb = MODES[mode]
    require((max(a)>.5)==wa and (max(b)>.5)==wb,'Unexpected bypass')
    power = key[1]*j*j
    post,mixed,crest = measure(t,power,prior)
    # A uniform 512-point mesh can miss the first tens of ns. Integrate
    # excess energy on the native transient mesh, including slope reversals.
    dt = np.diff(np.r_[0.,t])
    d = power-prior
    prev = np.r_[0.,d[:-1]]
    e = np.r_[0.,np.cumsum(dt*(prev+d)*.5)]
    crossings = (prev>0)&(d<=0)&(t<=PERIOD)
    extrema = e[:-1][crossings]+.5*dt[crossings]*prev[crossings]**2/(prev[crossings]-d[crossings])
    edge = np.searchsorted(t,PERIOD)
    edge_energy = e[edge]+.5*(PERIOD-t[edge-1])*(d[edge-1]+np.interp(PERIOD,t,d))
    first = max(max(e[1:][t<=PERIOD]),max(extrema,default=0.),edge_energy,0.)
    rolling = max(mixed,prior+first/PERIOD)
    crest = max(crest,max(power),prior)
    pa,pb = (v-m)**2/ra,(m-h)**2/rb
    pulse = np.maximum(pa,pb)
    event = np.flatnonzero(s>.5)
    require(len(event) and min(s[event[0]:])>.5,'Missing or reset trip')
    def mj(p):
        return 500*np.sum(dt*(p+np.r_[p[0],p[:-1]]))
    if trace:
        (folder,name) = trace
        (folder/(name+'.cir')).write_text(deck)
        idx = set(range(0,len(t),100))|{len(t)-1}
        for seq in (power,v,u,x,pa,pb,h-x,s,e[1:]):
            idx.update([int(np.argmin(seq)),int(np.argmax(seq)),int(np.argmax(abs(np.diff(seq))))])
        idx.update(np.flatnonzero(t<.6e-6)[::5])
        save(folder/(name+'.csv'),[dict(time_us=round(float(t[k]*1e6),10),**{
            label:round(float(seq[k]),10) for label,seq in [('out_V',v),('store_V',u),('land_V',x),
            ('load_A',j),('load_W',power),('A_W',pa),('B_W',pb),('breaker_V',h-x),('trip',s)]})
            for k in sorted(idx)])
    return dict(state=state,mode=mode,delay_us=delay,pF=pf,preload_W=prior,
        history_over=int(rolling>300),post_over=int(post>300),crest_over=int(crest>300),
        bus_flag=int(max(max(v),max(u))>325 or min(min(v),min(u))<0),
        current_flag=int(max(abs(i))>4 or max(abs(j))>3.2),
        **{name:round(float(val),10) for name,val in dict(history_W=rolling,post_W=post,
          peak_W=crest,excess_uJ=first*1e6,max_bus_V=max(max(v),max(u)),action_us=t[event[0]]*1e6,
          peak_section_W=max(pulse),section_mJ=max(mj(pa),mj(pb)),break_V=max(abs(h-x))).items()})


def batch(key):
    engine = Engine()
    return key,[run(engine,key,profile) for profile in CASES]


def trial(out,work):
    keys = [(vi,r,l,v) for vi,r,l,_,v in INPUT]
    require(len(keys)==648 and len(set(keys))==216,'Grid changed')
    with ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('spawn')) as pool:
        samples = dict(pool.map(batch,sorted(set(keys))))
    before = {(int(x['case']),int(x['delay_us'])):x for x in rows(ORIGINAL/'matrix.csv')
              if x['mode']=='inserted'}
    # Save every solved state once. The mapping retains every original identity.
    ids = {key:i+1 for i,key in enumerate(sorted(samples))}
    links = []
    for n,key in enumerate(keys,1):
        a,b = [before[n,d] for d in (1,4)]
        require(all(tuple(float(q[k]) for k in ('input_V','ohms','mH','start_V'))==key and
                    float(q['delay_cycles'])==INPUT[n-1,3] for q in (a,b)),'Row identity')
        links.append(dict(case=n,point=ids[key],bank=a['bank'],source_row=a['source_row'],
            input_V=key[0],ohms=key[1],mH=key[2],start_V=key[3],delay_cycles=INPUT[n-1,3],
            prior_1us=int(a['prior_over']),prior_4us=int(b['prior_over'])))
    save(out/'identities.csv',links)
    table,summary,refinement = [],[],[]
    engine = Engine()
    for k,profile in enumerate(CASES):
        state,mode,delay = profile
        a = [samples[key][k] for key in keys]
        baseline = [item[f'prior_{delay}us'] for item in links]
        require(sum(baseline)==234,'Prior result changed')
        table.extend(dict(point=ids[key],**samples[key][k]) for key in sorted(samples))
        peak = max(range(648),key=lambda j:(a[j]['history_W'],a[j]['post_W']))
        entry = dict(state=state,mode=mode,delay_us=delay,rows=len(a),prior_over=sum(baseline),
            still_over=sum(v and r['history_over'] for v,r in zip(baseline,a)),
            newly_over=sum(not v and r['history_over'] for v,r in zip(baseline,a)),
            **{n:sum(r[n] for r in a) for n in ('history_over','post_over','crest_over','bus_flag','current_flag')},
            worst_case=peak+1,**{n:max(r[n] for r in a) for n in ('history_W','post_W','peak_W','max_bus_V',
                      'action_us','peak_section_W','section_mJ','break_V')})
        summary.append(entry)
        print(state,mode,delay,*[entry[q] for q in ('history_over','history_W','peak_W','bus_flag','current_flag')],flush=True)
        if delay==4 and (mode=='A bypass stuck' or (state=='guarded' and mode=='both bypasses stuck')):
            label = state if mode=='A bypass stuck' else 'forced'
            for pf in PF:
                for step in (5,1):
                    trace=(out,label) if step==1 and pf==3320 else None
                    refinement.append(dict(case=peak+1,step_ns=step,**run(engine,keys[peak],profile,pf,step,trace)))
    save(out/'transient.csv',table)
    save(out/'summary.csv',summary)
    save(out/'refinement.csv',refinement)
    for r in summary:
        forced = r['mode']=='both bypasses stuck'
        expected = (234 if forced else 216) if r['state']=='cold' else 0
        require(r['history_over']==r['still_over']==expected and not r['newly_over'] and
                not r['bus_flag'] and not r['current_flag'],'Transfer result changed')
        if r['state']=='guarded':
            require(r['peak_W']<300 and r['action_us']<=4.5,'Guard exceeded')


if __name__=='__main__':
    verify(trial,OUT)
