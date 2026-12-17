"""Independent ngspice checks against the split-bank analysis and the R4S sensing grid."""
from itertools import product
import numpy as np
from parts import require,save,rows
from damped_study import verify,INPUT,Solver,DESIGN,replace,G,B
from sense_bench.engine import Engine
from sense_study import simulate,TESTS

CELLS="""R156 out store 220
R157 out store 220
R158 out store 220
RbleedA out 0 990k
RbleedB store 0 990k
C36 out 0 220n ic=@V@
C35 store 0 1u ic=@V@
B206 out store I=max(0,v(out,store)-1.5)/.02
.ic v(store)=@V@"""


def passive(engine,v,r,l,i,j,step=200):
    # Independent circuit, no source or duty pattern. Finite slope at both
    # clamps and a low-drop blocking diode at the origin of L1.
    deck=f"""R4D passive transfer comparison
.options method=gear maxord=2 reltol=5e-6 abstol=1n
{CELLS.replace('@V@',str(v))}
Rsense out 0 {1/(G-1/495000)}
Ibias 0 out {B}
Dfree 0 src free
.model free D(Is=1n N=.06 Rs=.005)
L1 src f 2.2m ic={i}
R1 f out .27
Lload out z {l*.001*3.18/3.2} ic={j}
Rlead z y .8
Rload y 0 {r}
B8 0 out I=max(0,-v(out)-1)/.02
.ic v(out)={v}
.tran {step}n 4m 0 {step}n uic
.end"""
    t,b,u,a=engine.run(deck,'time v(out) v(store) lload#branch')
    require(t[-1]>0.003999 and np.isfinite(t+b+u+a).all(),'Incomplete SPICE case')
    # Interpolate the adaptive mesh onto 256 substeps per cycle. Include t=0 explicitly.
    times=np.linspace(0,.004,520*256+1)
    power=r*np.interp(times,np.r_[0,t],np.r_[j,a])**2
    cycles=((power[:-1]+power[1:])/2).reshape((520,256)).mean(axis=1)
    return float(max(cycles)),max(v,float(b.max())),float(b.min()),max(v,float(u.max()))


class Monitor:
    def __init__(self,engine):
        self.engine=engine

    def run(self,deck,names):
        # Preserve the prior injection bench and monitored leg. Add the second
        # leg's Thevenin equivalent, both bleeders and separate capacitor nodes.
        import re
        pattern=r'Cbank bank 0 4\.4u ic=(\d+)\nRbleed bank 0 495k'
        match=re.search(pattern,deck)
        require(match,'Missing legacy bank in deck')
        change=CELLS.replace('@V@',match[1]).replace('out','bank')
        change+=f'\nRsecond bank 0 {2/(G-1/495000)}\nIsecond 0 bank {B/2}'
        return self.engine.run(re.sub(pattern,change,deck),names)


def trial(out,work):
    engine=Engine()
    impl=Solver(work)
    states=np.unique(INPUT[:,[1,2,4]],axis=0)
    inp=np.array([[125,r,l,0,v] for r,l,v in states])
    data=[]
    for i,pre in [(3,230),(0,0)]:
        reference=impl.run(replace(DESIGN,mode='off',initial=i,preload=pre),128,inp)
        for index,(r,l,v) in enumerate(states):
            w,hi,lo,stored=passive(engine,v,r,l,i,np.sqrt(pre/r))
            ref=reference['peak_W'][index]
            data.append(dict(preload_W=pre,initial_A=i,ohm=r,series_input_mH=l,bank_V=v,
                     spice_W=round(w,6),midpoint_W=round(ref,6),difference_W=round(abs(w-ref),6),
                     over_300=int(w>300),classification_change=int((w>300)!=(ref>300)),bus_max_V=round(hi,6),
                     maximum_delta_V=round(abs(hi-reference['bus_max_V'][index]),6),
                     bus_min_V=round(lo,6),C35_max_V=round(stored,6)))
        a=[row for row in data if row['initial_A']==i]
        print(engine.version,pre,len(a),sum(j['over_300'] for j in a),'over 300 W,',
              sum(j['classification_change'] for j in a),'changed. Max delta',max(j['difference_W'] for j in a),flush=True)
    save(out/'passive-spice.csv',data)
    monitor=Monitor(engine)
    results=[]
    for feed in (0,.1,.2):
        runs=[simulate(monitor,'R4D',x,v,p,feed=feed) for x,v,p in TESTS if not feed or x in (.1,.5,1)]
        results.extend(runs)
        print(feed,len(runs),sum(a['rail_violation'] for a in runs),sum(a['threshold_crossing'] for a in runs),
              min(a['minimum_V'] for a in runs),max(a['maximum_V'] for a in runs),flush=True)
    save(out/'sense-replay.csv',results)


if __name__=='__main__':
    verify(trial)
