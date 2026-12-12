"""Test supplemental current feedback against the PI-only result. No code for real-time control.
The setpoint is an incremental change in nominal choke current. Integral action uses choke current.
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
def screen(Z,kp,ki,kv,ko,delay):
 G=np.zeros((5+delay,5+delay))
 G[:4,:4]=Z[:4,:4];G[:4,5]=Z[:4,4]
 G[4,4]=1;G[4,0]=-ki*Ts;G[-1,0]=-kp;G[-1,1]=-kv;G[-1,2]=-ko;G[-1,4]=1
 for p in range(5,len(G)-1):G[p,p+1]=1.
 return G
out=[]
for ln,cn,hn,lag,rn in itertools.product([.8,1,1.2],[.9,1,1.1],[.75,1,1.25],[50e-6,200e-6,1e-3],[3,8,16,25,40]):
 z=plant(ln,cn,hn,lag,rn)
 for kp,ki,kv,ko in [(25,150000,-.08,27),(25,150000,0,27)]:
  for d in [1,2,3]:
   g=screen(z,kp,ki,kv,ko,d);r=float(max(abs(np.linalg.eigvals(g))))
   out.append(dict(kp=kp,ki=ki,kv=kv,ko=ko,delay=d,L_factor=ln,C_factor=cn,H_factor=hn,tau_us=lag*1e6,neg_slope=-rn,rho=r,stable=int(r<1)))
with open('feedback.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for k in sorted(set(q['kv'] for q in out)):
 for d in (1,2,3):
  a=[q for q in out if q['kv']==k and q['delay']==d]
  print(k,d,'stable',sum(q['stable'] for q in a),'of',len(a),'worst',max(q['rho'] for q in a))
# Continuous identical single-pole sensors. Sample at t=0 and apply after 1, 1.5, 2, 2.5 or 3 ticks.
# Compare an ideal sensor case at integer latency against screen() as a consistency check.
sensor=[];grid=list(itertools.product([.8,1,1.2],[.9,1,1.1],[.75,1,1.25],[50e-6,200e-6,1e-3],[3,8,16,25,40]))
for sensor_us,elec_us in [(0,0)]+list(itertools.product([.5,1,2,5,10],repeat=2))+[(20,20),(30,30),(50,50),(100,100)]:
 z=[]
 for ln,cn,hn,lag,rn in grid:
  L=.0022*ln;C=47e-9*cn;H=.0015*hn
  M=np.zeros((7,7))
  M[0,[0,1,6]]=[-1.6/L,-1/L,1/L];M[1,:3]=[1/C,-1/(5e4*C),-1/C]
  M[2,1:4]=[1/H,-12.5/H,(12+rn)/H];M[3,2:4]=[1/lag,-1/lag]
  if sensor_us:
   w=1e6/sensor_us;M[4,[0,4]]=[w,-w];M[5,[2,5]]=[1e6/elec_us,-1e6/elec_us]
  z.append(expm(M*Ts/2))
 z=np.stack(z)
 for delay in (1,1.5,2,2.5,3):
  n=len(grid);d=int(np.ceil(delay));a=np.zeros((n,7+d,7+d))
  # Shift output command history towards index 7, oldest first.
  a[:,6,6]=1;a[:,-1,6]=1
  u,v=(4,5) if sensor_us else (0,2)
  a[:,6,u]=-150000*Ts;a[:,-1,u]=-25;a[:,-1,v]=-27
  for j in range(7,6+d):a[:,j,j+1]=1.
  h=z[:,:6,:6];b=z[:,:6,6];a[:,:6,:6]=h@h
  if not sensor_us:a[:,4:6,:]=0  # unused states are reset in the ideal sensor model
  a[:,:6,7]=(h@b[:,:,None])[:,:,0]
  a[:,:6,7+(0 if d==delay else 1)]+=b
  r=abs(np.linalg.eigvals(a)).max(1)
  if sensor_us==0 and d==delay:
   check=np.array([q['rho'] for q in out if q['kv']==0 and q['delay']==d])
   assert np.max(abs(r-check))<1e-8
  row=dict(IL_tau_us=sensor_us,electrode_tau_us=elec_us,delay_cycles=delay,stable=int((r<1).sum()),cases=n,max_rho=float(max(r)),worst_case_L_C_H_lag_s_rneg=str(grid[np.argmax(r)]))
  sensor.append(row)
 print(sensor_us,elec_us,'us sensing, stable across latency bins',[x['stable'] for x in sensor[-5:]])
with open('sensors.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(sensor[0]));w.writeheader();w.writerows(sensor)
