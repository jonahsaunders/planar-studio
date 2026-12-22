from final import *
import itertools,sys,json
from concurrent.futures import ThreadPoolExecutor
def go(tag,**k):
    res={}
    ds=[.05,.1,.2,.3];taus=[5e-6,20e-6,60e-6];It=[.3,.5,.8];tt=[5e-6,20e-6,100e-6]
    L=[(Vc,d,ta,i,t) for Vc in(277,370,460) for d in ds for ta in taus for i in It for t in tt]
    f=lambda c: run(gap=1,pre=6000,xc=1050,vcc0=1180,Vbd=20000,tfire=100e-6,tstop=450e-6,dt=5e-9,Vc=c[0],d=c[1],tau=c[2],Itr=c[3],ttr=c[4],**k)['gap']
    with ThreadPoolExecutor(2) as ex:r=list(ex.map(f,L))
    out={Vc:f"{sum(1 for c,x in zip(L,r) if c[0]==Vc and x==2)}/108" for Vc in(277,370,460)}
    bad=[c for c,x in zip(L,r) if x!=2]; print(tag,out,'fail d:',{d:sum(1 for c in bad if c[1]==d) for d in ds},flush=True)
go('Vin120 1.0A');go('Vin120 1.5A',Iset=1.5);go('Vin110 1.5A',Iset=1.5,Vin=110);go('Vin120 0.5A',Iset=0.5)
