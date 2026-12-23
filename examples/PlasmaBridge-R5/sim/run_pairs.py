"""Peak voltage between every pair of nodes, for tools/hv_check.py. Writes pairs.json. About 5 minutes."""
from final import *
import json
from multiprocessing import Pool
b=dict(pairs=1,str=1,Vin=125,dt=5e-9);lost=dict(b,tstop=6e-3,tstepR=3e-3,Rl2=1e7,Iset=3);gap=dict(b,gap=1,tau=20e-6,Itr=.5,ttr=20e-6,tstop=6e-3,trel=5e-3,dt=2.5e-9)
J={'open strike':dict(b,tstop=5e-3,Iset=1.5),                                   # ladder on, no spark
 'arc 0.3 A':dict(b,Nlad=0,trel=0,tstop=3e-3,dt=2.5e-9,Rl=950,Iset=.3,xc=300,vcc0=1000),
 'arc lost 3 A 167 V':dict(lost,Nlad=0,trel=0,Rl=55.6),'arc lost 3 A 30 V':dict(lost,Nlad=0,trel=0,Rl=10),   # the chokes empty into VX
 'arc lost, ladder on':dict(lost,Rl=55.6),
 'spark 7.6 kV':dict(gap,Vbd=7600,Vc=370,d=.1,Iset=1.5),'spark 6 kV':dict(gap,Vbd=6000,Vc=460,d=.2,Iset=3,Vin=120)}
def f(k): return k,run(**J[k])
if __name__=='__main__':
    o={}
    with Pool() as p:
        for k,r in p.imap(f,J):
            o[k]={' '.join(sorted(q[1:3])):float(q[3]) for q in(l.split() for l in r['raw']) if q[:1]==['PAIR'] and float(q[3])>20}
            print(k,'VX',r['Vx_max'],'output',r['Vout_max'],'rectifier',r['Vrect_pk'],flush=True)
    json.dump(o,open('pairs.json','w'),separators=(',',':'))
