from final import *
import numpy as np
r=run(tstop=12e-3,dt=10e-9,w='oc.txt',dec=200);a=np.loadtxt('oc.txt')
for t in(1000,2000,2830,3000,4000,6000,8000,10000,11900): i=np.searchsorted(a[:,0],t);print(t,'us Vout',a[min(i,len(a)-1),1].round(0))
print({k:r[k] for k in r if k!='raw'})
