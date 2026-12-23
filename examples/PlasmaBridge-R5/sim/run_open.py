from final import *
import numpy as np
for V in(110,125): print(V,'V in:',run(tstop=4e-3,dt=5e-9,Vin=V)['Vout_max'],'V peak')
r=run(tstop=30e-3,dt=10e-9,w='oc.txt',dec=400);a=np.loadtxt('oc.txt')
for t in(2000,4000,6000,8000,10000,15000,20000,29900): i=np.searchsorted(a[:,0],t);print(t,'us Vout',a[min(i,len(a)-1),1].round(0))
print({k:r[k] for k in r if k!='raw'})
