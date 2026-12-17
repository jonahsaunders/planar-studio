"""R4S comparator and clamping challenge. Numerical injection only. No target or hardware interfaces."""
import argparse
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from parts import require,save,rows,ROOT
from sense_bench.engine import Engine

HERE=Path(__file__).parent/'sense_bench'
OUT=ROOT/'R4S/review'
TEMPLATE=(HERE/'transient.cir.in').read_text()
OLD='IS=100n N=1.2 RS=6 Cjo=0'
ALTERNATE='IS=3n N=1.1 RS=26 Cjo=2p'
TESTS=list(product((.001,.005,.01,.05,.1,.5,1),(230,300,320),(-1,1)))


def deck(bus,body,step=2):
    return TEMPLATE.replace('@BUS@',str(bus)).replace('@STEP@',str(step)).replace('@INPUT@',body)


def replay(engine,out):
    original=rows(HERE/'s4-sense.csv')
    replayed=[]
    for row in original:
        bus=int(row['bus_V'])
        start=bus/130
        extra=int(row['extra_pF'])
        body=f"""Vrail rail5 0 5
Rdiv bank sense 258k
Rbottom sense 0 2k
Cv sense 0 {22+extra}p ic={start}
Bx stray 0 V={row['polarity']}*(V(hot)-{bus})
Cx stray sense {row['pF']}p ic={-start}
Dlo 0 sense sch ic={-start}
Dhi sense rail5 sch ic={start-5}
.model sch D({OLD})
.ic v(sense)={start} v(rail5)=5 v(stray)=0"""
        t,v=engine.run(deck(bus,body),'time v(sense)')
        err=max(abs(v.max()-float(row['max_V'])),abs(v.min()-float(row['min_V'])))
        require(t[-1]>=20.99e-6 and err<.001 and int(row['outside_rails'])==int(v.max()>5 or v.min()<0)
                and int(row['crosses_trip'])==int(v.max()>=2.5),'S4 replay mismatch '+str(row)+' '+str(err))
        replayed.append(dict(**row,local_max_V=round(float(v.max()),6),local_min_V=round(float(v.min()),6),
                             max_difference_mV=round(float(err)*1000,6)))
    require(len(replayed)==84,'Missing S4 rows')
    save(out/'legacy-replay.csv',replayed)
    return max(r['max_difference_mV'] for r in replayed)


def simulate(engine,case,xc,bus,sign,rs=2200,cf=1000,raw_pf=22,rp=150000,
             rail=5,feed=0,model=OLD,step=2,trace=None):
    # Exact DC starting values for the two resistive nodes before diode leakage.
    rt=2000*258000/260000
    bias=(rail-bus/130)/(rp+rs+rt)
    raw=bus/130+bias*rt
    pin=raw+rs*bias
    added=f'Ce stray pin {feed}p ic={-pin}' if feed else ''
    body=f"""Vrail guard5 0 {rail}
Rtop bank raw 258k
Rbot raw 0 2k
Craw raw 0 {raw_pf}p ic={raw}
Bx stray 0 V={sign}*(V(hot)-{bus})
Cx stray raw {xc}p ic={-raw}
Dlo back raw sch ic={-raw}
Vzero 0 back 0
Dhi raw high sch ic={raw-rail}
Vhi high guard5 0
.model sch D({model})
Riso raw pin {rs}
Cf pin 0 {cf}p ic={pin}
Rp guard5 pin {rp}
{added}
.ic v(raw)={raw} v(guard5)={rail} v(high)={rail} v(back)=0 v(pin)={pin} v(stray)=0"""
    t,v,u,h,l=engine.run(deck(bus,body,step),'time v(pin) v(raw) vhi#branch vzero#branch')
    require(t[-1]>=20.99e-6 and all(np.isfinite(x).all() for x in (t,v,u,h,l)),'Incomplete transient')
    def integral(y):
        return float(np.sum((y[1:]+y[:-1])*np.diff(t)*.5))
    power=np.maximum((u-rail)*h,0)+np.maximum(-u*l,0)
    if trace is not None:
        keep=sorted(set([*range(0,len(t),12),len(t)-1,v.argmax(),v.argmin(),u.argmax(),u.argmin(),power.argmax()]))
        save(trace,[dict(time_us=round(t[j]*1e6,7),clamp_V=round(u[j],6),pin_V=round(v[j],6),
             high_mA=round(h[j]*1000,6),low_mA=round(l[j]*1000,6)) for j in keep])
    return dict(scenario=case,raw_coupling_pF=xc,bank_V=bus,polarity=sign,feedthrough_pF=feed,
                series_ohm=rs,clean_pF=cf,raw_pF=raw_pf,pull_ohm=rp,rail_V=rail,step_ns=step,
                clamp_model='S4' if model==OLD else 'sensitivity',
                minimum_V=round(float(v.min()),6),maximum_V=round(float(v.max()),6),
                raw_min_V=round(float(u.min()),6),raw_max_V=round(float(u.max()),6),
                rail_violation=int(v.min()<0 or v.max()>rail),
                outside_common_mode=int(v.min()<-.2 or v.max()>rail+.2),
                threshold_crossing=int(v.max()>=2.5),last_2us_max_deviation_mV=round(1000*float(abs(v[t>=19e-6]-pin).max()),3),
                peak_clamp_mA=round(float(max(0.,l.max(),h.max()))*1000,6),
                clamp_loss_nJ=round(integral(power)*1e9,6),
                peak_series_mA=round(float(abs((u-v)/rs).max())*1000,6))


def dc(upper,lower,series,pull,rail,ref,offset,leak,bias):
    # KCL at comparator and raw divider. Positive leakage drains the respective node.
    threshold=ref+offset
    link=(rail-threshold)/pull-bias
    sense=threshold-series*link
    return sense+upper*(sense/lower+leak-link)


def delay(upper,lower,rs,rp,rail,threshold,raw_pf,clean_pf,leak,bias):
    # Linear monitor for a 300 -> 340 V step, before propagation and switch delay.
    c=np.array([raw_pf,clean_pf])*1e-12
    g=np.array([[1/upper+1/lower+1/rs,-1/rs],[-1/rs,1/rs+1/rp]])
    def voltage(bank):
        return np.linalg.solve(g,[bank/upper-leak,rail/rp-bias])
    start,stop=voltage(300),voltage(340)
    require(start[1]<threshold<stop[1],'Step misses trip or starts tripped')
    d,w=np.linalg.eig(-g/c[:,None])
    a=w[1]*np.linalg.solve(w,start-stop)
    lo,hi=0,50e-6
    for _ in range(42):
        mid=(lo+hi)/2
        if stop[1]+np.dot(a,np.exp(d*mid))<threshold:
            lo=mid
        else:
            hi=mid
    require(hi<49e-6,'Unresolved delay')
    return hi*1e6


def tolerance(out,clean=1000,revision="R4S"):
    checks=[]
    # Opposing endpoint allowances include an illustrative 75 K temperature shift.
    for old in [True,False]:
        for signs in product((-1,1),repeat=9):
            a,b,c,d,e,f,g,h,j=signs
            top=258000*(1+a*.002875)
            low=2000*(1+b*.002875)
            rs=2200*(1+c*.0175)
            rp=150000*(1+d*.0175)
            rail=5+e*.25
            ref=2.5*(1+f*.003125)
            offset=g*.006
            leak=h*1e-6
            bias=j*5e-9
            if old:
                v=dc(top,low,0,float('inf'),rail,ref,offset,leak,bias)
                durations=[top*low/(top+low)*242*scale*1e-6*np.log(40/(340-v)) for scale in (.95,1.05)]
            else:
                v=dc(top,low,rs,rp,rail,ref,offset,leak,bias)
                durations=[delay(top,low,rs,rp,rail,ref+offset,22*scale,clean*scale,leak,bias) for scale in (.95,1.05)]
            checks.append(dict(model='R4G' if old else revision,corner=''.join('H' if i>0 else 'L' for i in signs),
                               trip_V=round(v,6),above_325=int(v>325),delay_fast_us=round(float(min(durations)),6),
                               delay_slow_us=round(float(max(durations)),6)))
    save(out/'thresholds.csv',checks)
    metrics={}
    for model in ('R4G',revision):
        data=[r for r in checks if r['model']==model]
        metrics[model]=dict(min_V=min(r['trip_V'] for r in data),max_V=max(r['trip_V'] for r in data),
                            above_325=sum(r['above_325'] for r in data),fast_us=min(r['delay_fast_us'] for r in data),
                            slow_us=max(r['delay_slow_us'] for r in data))
    return metrics


def run(out):
    engine=Engine()
    error=replay(engine,out)
    print('84 reference rows within',error,'mV',flush=True)
    data=[simulate(engine,'R4S',*case) for case in TESTS]
    for case,options in [('diode sensitivity',dict(model=ALTERNATE)),('direct 0.05 pF',dict(feed=.05)),
                         ('direct 0.1 pF',dict(feed=.1)),
                         ('direct 0.2 pF',dict(feed=.2)),
                         ('first draft 0.1 pF',dict(rs=4700,cf=470,rp=330000,feed=.1)),('clean capacitor open',dict(cf=2)),
                         ('series short',dict(rs=1)),('bias open',dict(rp=1e12)),
                         ('fast corner',dict(rs=2161.5,cf=950,rp=152625,raw_pf=20.9,rail=4.75,feed=.1,model=ALTERNATE)),
                         ('slow corner',dict(rs=2238.5,cf=1050,rp=147375,raw_pf=23.1,rail=5.25,feed=.1,model=ALTERNATE))]:
        for xc,bus,sgn in TESTS:
            if case!='diode sensitivity' and xc not in (.1,.5,1):
                continue
            data.append(simulate(engine,case,xc,bus,sgn,**options))
    for polarity in (-1,1):
        for step in (1,.5):
            data.append(simulate(engine,'refinement',1,320,polarity,step=step,
                        trace=out/'clamp-trace.csv' if step==.5 and polarity==1 else None))
    save(out/'sense-grid.csv',data)
    compact=[]
    for case in dict.fromkeys(r['scenario'] for r in data):
        a=[r for r in data if r['scenario']==case]
        compact.append(dict(scenario=case,cases=len(a),rail_violations=sum(r['rail_violation'] for r in a),
            outside_common=sum(r['outside_common_mode'] for r in a),crossings=sum(r['threshold_crossing'] for r in a),
            minimum_V=min(r['minimum_V'] for r in a),maximum_V=max(r['maximum_V'] for r in a),
            max_clamp_mA=max(r['peak_clamp_mA'] for r in a),max_clamp_nJ=max(r['clamp_loss_nJ'] for r in a)))
    save(out/'sense-summary.csv',compact)
    stats=dict(status='HOLD - comparator input model only',solver=engine.version,legacy_rows=84,
               maximum_replay_error_mV=error,rows=len(data),dc=tolerance(out),scenarios=compact)
    (out/'monitor.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(stats['dc'],compact[0])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory() as d:
        folder=Path(d)
        run(folder)
        for p in folder.iterdir():
            if args.write:
                OUT.mkdir(parents=True,exist_ok=True)
                (OUT/p.name).write_bytes(p.read_bytes())
            else:
                require(p.read_bytes()==(OUT/p.name).read_bytes(),'Stale '+p.name)
