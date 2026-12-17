"""Independent finite-impedance ngspice check of the hypothetical external actions."""
from itertools import product
import numpy as np
from protect_study import OUT,PRE,UNIQUE,DEFAULT,Solver,replace,verify
from damped_spice import CELLS,Engine,G,B
from parts import require,save


def circuit(engine,r,l,v,mode,step=150):
    current=(230/r)**.5
    src=140*3.5*.87 if mode=='stuck' else 0
    deck=f"""R4P conditional interruption, no hardware driver
.options method=gear maxord=2 reltol=1e-5 abstol=1n
{CELLS.replace('@V@',str(v))}
Rsense out 0 {1/(G-1/495000)}
Ibias 0 out {B}
Vdrive supply 0 PWL(0 {src} 4u {src} 4.005u 0)
Dfree supply src free
.model free D(Is=1n N=.06 Rs=.005)
L1 src f 2.2m ic=3
R1 f out .27
Vtrip signal 0 PWL(0 0 4u 0 4.005u 1)
Spath out load 0 signal series
.model series sw (Ron=.02 Roff=1e9 Vt=-.5 Vh=.01)
Sdump out resistor signal 0 drain
.model drain sw (Ron=.02 Roff=1e9 Vt=.5 Vh=.01)
Rdump resistor 0 82
Bfly 0 load I=max(0,-v(load)-1.5)/.02
Lload load z {l*.001*3.18/3.2} ic={current}
Rlead z y .8
Rload y 0 {r}
B8 0 out I=max(0,-v(out)-1)/.02
.ic v(out)={v} v(load)={v}
.tran {step}n 4m 0 {step}n uic
.end"""
    t,b,u,a,h=engine.run(deck,'time v(out) v(store) lload#branch v(resistor)')
    require(t[-1]>.003999 and np.isfinite(t+b+u+a+h).all(),'Incomplete interruption')
    mesh=np.linspace(0,.004,520*256+1)
    power=r*np.interp(mesh,np.r_[0,t],np.r_[current,a])**2
    blocks=((power[:-1]+power[1:])/2).reshape((520,256)).mean(axis=1)
    def integral(y):
        return float(np.sum((y[1:]+y[:-1])*np.diff(t)*500))
    return dict(peak_W=max(blocks),bus_max_V=max(b.max(),v),C35_max_V=max(u.max(),v),
                load_mJ=integral(r*a*a),dump_mJ=integral(h*h/82))


def trial(out,work):
    engine=Engine()
    solver=Solver(work)
    data=[]
    for mode in ['off','stuck']:
        compare=solver.run(replace(PRE,mode=mode),256,UNIQUE,port=DEFAULT)
        for j,(_,r,l,_,v) in enumerate(UNIQUE):
            obs=circuit(engine,r,l,v,mode)
            data.append(dict(mode=mode,ohm=r,Lseries_mH=l,initial_V=v,
                      **{k:round(float(a),6) for k,a in obs.items()},
                      **{'delta_'+k:round(float(a-compare[k][j]),6) for k,a in obs.items()}))
        print(len(data),'SPICE screens',flush=True)
    errors={k:max(abs(row['delta_'+k]) for row in data) for k in obs}
    print(errors,flush=True)
    require(len(data)==216 and errors['peak_W']<1 and errors['bus_max_V']<1 and
            errors['C35_max_V']<1 and errors['load_mJ']<.5 and errors['dump_mJ']<.5,'SPICE divergence')
    save(out/'port-spice.csv',data)


if __name__=='__main__':
    verify(trial,OUT)
