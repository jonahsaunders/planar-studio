from final import *
for V in(285,100):
  for I in (0.3,0.5,0.7,1.0,1.5,2,3):
    if V==285 and I>1.75: continue
    d=run(Rl=V/I,Iset=I,Nlad=0,trel=0,tstop=3000e-6,tm=2800e-6,dt=2.5e-9,xc=300,vcc0=1000)
    print(V,I,{k:round(d[k],3) for k in('Vo','Io','Ipp','Imin','D','Vrect_pk','Ipri_rms','eff')},flush=True)
