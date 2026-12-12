"""Sensitivity studies only. Recovery term represents primary MOSFET body diodes only. No specific recovery charge or stray capacitance is guaranteed."""
import csv,os,math,json,itertools
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
f=130000;vbus=125;vsec=vbus*3.5;I=11.32
L=next(q['Lsigma_H'] for q in json.load(open('magnetics.json')) if q['hz']==f)
def write(name,rows):
 with open(name+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
out=[]
for n,qr in itertools.product([2,4],[0,100,250,500,1000,2520]):
 watts=n*qr*1e-9*vbus*f
 out.append(dict(hard_events=n,nC=qr,recovery_W=watts,upper_heat_screen_W=177.94+watts))
write('recovery',out)
out=[]
for m,c,g in itertools.product([1,2,3],[50,100,200,500],[.1,.5,1]):
 # fraction g of primary leakage energy to a single effective differential secondary capacitance
 # (u^2-u0^2)*C == fraction * L * I^2. Excludes cable energy and source injection.
 peak=math.sqrt(vsec*vsec+g*m*L*I**2/(c*1e-12))
 out.append(dict(leakX=m,pF=c,transfer=g,Vpeak=round(peak,3),exceeds_900V=int(peak>900),exceeds_1200V=int(peak>1200)))
write('ringing',out)
print('Possible >1.2 kV cases',sum(q['exceeds_1200V'] for q in out),'of',len(out))
out=[]
for t,q,C in itertools.product([80,160,260],[180,270,350],[.35,.6,1]):
 # ideal source plus 1.2 V boot diode and a fully replenished bootstrap reservoir
 out.append(dict(ns_transition=t,Qg_nC=q,effective_uF=C,gate_W_each=12*q*1e-9*f,bootstrap_low_V=12-1.2-q/(1000*C),Vds_screen_V=125+50e-9*I/(t*.5e-9)))
write('drive-stress',out)
# Incremental ringing into Cpar and a series RC. Ideal 437.5 V equilibrium is maintained.
# This source-fed small-signal screen differs from the no-drive energy transfer screen.
import numpy as np
from scipy.linalg import expm
out=[]
for m,c,q,r in itertools.product([1,2,3],[50,100,200,500],[100,220,470,1000],[47,100,150,220,330]):
 lk=L*m*3.5**2;cp=c*1e-12;cs=q*1e-12
 # instantaneous current, node delta-v, RC capacitor delta-v
 mat=np.array([[0,-1/lk,0],[1/cp,-1/(r*cp),1/(r*cp)],[0,1/(r*cs),-1/(r*cs)]])
 tr=expm(mat*1e-9)
 u=np.array([I/3.5,0,0]);mx=0.;e=0
 for i in range(1800):
  u=tr@u;mx=max(mx,u[1]);e+=(u[1]-u[2])**2/r*1e-9
 out.append(dict(leakX=m,parasitic_pF=c,trial_pF=q,R=r,peak_V=vsec+mx,ring_uJ=e*1e6,step_loss_W=2*f*cs*vsec**2))
write('rc-study',out)
for q in [100,220,470,1000]:
 o=[v for v in out if v['trial_pF']==q]
 print('Trial',q,'pF (worst V, ohms)',min((max(v['peak_V'] for v in o if v['R']==rr),rr) for rr in [47,100,150,220,330]),'step dissipation W',o[0]['step_loss_W'])
