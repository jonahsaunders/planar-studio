from final import *
import numpy as np
for Vc,d_ in ((370,.1),(460,.2)):
    r=run(gap=1,Vbd=6000,Vc=Vc,d=d_,tau=20e-6,Itr=.5,ttr=20e-6,tstop=6e-3,dt=5e-9,w=f'strike{Vc}.txt',dec=40,trel=5e-3,Iset=1.5)
    print(Vc,{k:r[k] for k in('Vo','Io','Vout_max','gap','nbd','next','tbd_us','tarc_us','Vx_max','Ipri_pk','Vrect_pk')})
