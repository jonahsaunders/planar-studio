"""Explore extra PI gains and feedback latency. Uses the same hypothetical averaged arc model as loop.py.
rho below one means local discrete-time stability only. No saturation, quantization or sensor model.
"""
import csv,itertools,os
from pathlib import Path
import numpy as np
from scipy.linalg import expm
os.chdir(Path(__file__).resolve().parent)
Ts=1/130000
def plant(ln,cn,hn,lag,rn):
 L=.0022*ln;C=47e-9*cn;H=.0015*hn
 M=np.array([[-1.6/L,-1/L,0,0,1/L],[1/C,-1/(5e4*C),-1/C,0,0],[0,1/H,-12.5/H,(12+rn)/H,0],[0,0,1/lag,-1/lag,0],[0,0,0,0,0]])
 return expm(M*Ts)
def screen(Z,kp,ki,delay):
 # Shift commands towards position 5. The state at position 4 is the integral.
 G=np.zeros((5+delay,5+delay))
 G[:4,:4]=Z[:4,:4];G[:4,5]=Z[:4,4]
 G[4,4]=1;G[4,0]=-ki*Ts;G[-1,0]=-kp;G[-1,4]=1
 for p in range(5,len(G)-1):G[p,p+1]=1.
 return float(max(abs(np.linalg.eigvals(G))))
out=[]
for ln,cn,hn,lag,rn in itertools.product([.8,1,1.2],[.9,1,1.1],[.75,1,1.25],[50e-6,200e-6,1e-3],[3,8,16,25,40]):
 z=plant(ln,cn,hn,lag,rn)
 for kp,ki in [(32,14000),(48,25000),(55,40000),(64,60000),(80,80000),(100,100000)]:
  for d in [1,2,3]:
   r=screen(z,kp,ki,d)
   out.append(dict(kp=kp,ki=ki,delay=d,L_factor=ln,C_factor=cn,H_factor=hn,tau_us=lag*1e6,neg_slope=-rn,rho=r,stable=int(r<1)))
with open('delay.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for k in sorted(set(q['kp'] for q in out)):
 for d in (1,2,3):
  a=[q for q in out if q['kp']==k and q['delay']==d]
  small=[q for q in a if q['C_factor']==1 and q['H_factor']==1]
  print(k,d,'stable',sum(q['stable'] for q in small),'of',len(small),';',sum(q['stable'] for q in a),'of',len(a),'worst',max(q['rho'] for q in a))
