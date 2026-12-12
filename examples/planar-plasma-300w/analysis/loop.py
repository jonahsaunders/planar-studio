"""Small-signal averaged loop test. Not hardware firmware. The load characteristic is hypothetical."""
import csv,os
from pathlib import Path
import numpy as np
from scipy.linalg import expm
os.chdir(Path(__file__).resolve().parent)
# State perturbations: L1 current, bypass voltage, electrode current, delayed current
# x' = A*x + B*u. Steady dV/di = -Rneg, instantaneous dV/di = +12.
Ts=1/130000; rows=[];trace=[]
for Kp,Ki in [(12,6000),(32,14000)]:
 for Ln in [.8,1.,1.2]:
  for lag in [50e-6,200e-6,1e-3]:
   for rn in [3,8,16,25,40]:
    L=2.2e-3*Ln;C=47e-9;H=.0015;Rf=12
    M=np.array([[-1.6/L,-1/L,0,0,1/L],[1/C,-1/(5e4*C),-1/C,0,0],[0,1/H,-(Rf+.5)/H,(Rf+rn)/H,0],[0,0,1/lag,-1/lag,0],[0,0,0,0,0]])
    Z=expm(M*Ts)
    # One update of actuation delay. PI sees the choke current at the start of each update.
    G=np.zeros((6,6));G[:4,:4]=Z[:4,:4];G[:4,5]=Z[:4,4]
    G[4,4]=1;G[4,0]=-Ki*Ts;G[5,0]=-Kp;G[5,4]=1
    r=max(abs(np.linalg.eigvals(G)))
    rows.append(dict(Kp=Kp,Ki=Ki,L_factor=Ln,tau_us=1e6*lag,neg_slope=-rn,rho=float(r),stable=int(r<1)))
    if Ln==1 and lag==200e-6 and rn in [8,25]:
     x=np.zeros(6)
     for j in range(2600):
      target=-.10 if j>=65 else 0.
      if j%5==0:trace.append(dict(Kp=Kp,neg_slope=-rn,ms=j*Ts*1000,IL_A=1.803+x[0],request_A=1.803+target))
      x=G@x+np.array([0,0,0,0,Ki*Ts,Kp])*target
      if abs(x[0])>1:break
for fn,rr in [('stability',rows),('loop-response',trace)]:
 with open(fn+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
for k in [12,32]:
 for rn in [3,8,16,25,40]:
  print(k,rn,sum(x['stable'] for x in rows if x['Kp']==k and x['neg_slope']==-rn),'of 9 stable')
