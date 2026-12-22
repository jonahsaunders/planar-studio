from final import *
import numpy as np
def tr(name,**k):
    d=run(w=f'{name}.txt',dec=20,**k); a=np.loadtxt(f'{name}.txt'); return d,a
# load step 285->100 ohm at .7 ms and to a short
for nm,r1,r2,I in (('step_285_100',271,95,1.05),('step_short',271,.5,1.05),('step_short3A',95,.5,3.0),('step_up',95,271,1.05)):
    d,a=tr(nm,Rl=r1,Rl2=r2,tstepR=700e-6,Iset=I,Nlad=0,trel=0,tstop=1400e-6,dt=2.5e-9,xc=300,vcc0=1000)
    m=a[:,0]>700; m2=a[:,0]>1200
    print(nm,'I before',a[(a[:,0]>600)&~m,3].mean().round(3),'choke pk',a[m,3].max().round(2),'min',a[m,3].min().round(2),'final',a[m2,3].mean().round(3),'cable pk',a[m,4].max().round(2),'Ipri pk',abs(a[m,6]).max().round(1),'Vout max',a[m,1].max().round(0))
d,a=tr('oc',tstop=3e-3,dt=10e-9); print('open 3 ms: Vout',a[-1,1],'Vx',d['Vx_max'],'B',d['Bpk'],'Vrect',d['Vrect_pk'])
