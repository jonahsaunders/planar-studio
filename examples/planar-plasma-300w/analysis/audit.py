"""B2 independent checks. Sensitivity studies only. Not a switching-device model."""
import csv,itertools,math,os,json
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
os.chdir(Path(__file__).resolve().parent)
def write(f,rows):
 with open(f+'.csv','w',newline='') as h:
  w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
mag=next(r for r in json.load(open('magnetics.json')) if r['hz']==130000)
fs=130000;n=3.5;T=.5/fs;L=mag['Lsigma_H'];V=125*n
rows=[]
# Independent 4th-order integration (no matrix exponential) with explicit per-interval grid.
# Reconstruct periodic state from affine basis, then propagate that vector one more period.
for case in csv.DictReader(open('corners.csv')):
 r={k:float(v) for k,v in case.items()};D=r['d_eff'];R=r['R']
 lc=r['LmH']*.001;c=r['CnF']*1e-9;lh=r['HmH']*.001
 def advance(y,drive,dt):
  u=r['vin']*n-3.6 if drive else -1.8;z=.35+n*n*(.16+mag['RpriAC_ohm'])*r['hotX'] if drive else .42
  def slope(y):
   i,v,j=y
   return np.array([(u-z*i-v)/lc,(i-v/50000-j)/c,(v-(R+.5)*j)/lh])
  a=slope(y);b=slope(y+dt/2*a);f=slope(y+dt/2*b);e=slope(y+dt*f)
  return y+dt*(a+2*b+2*f+e)/6
 def period(y,k):
  w=0;pk=0
  for drive,seg in [(True,D),(False,1-D)]:
   for _ in range(k):
    prev=y;y=advance(y,drive,T*seg/k)
    if y.ndim==1:
     w+=seg/k*.5*(prev[2]**2+y[2]**2)*R;pk=max(pk,prev[1],y[1])
  return y,w,pk
 f=period(np.column_stack((np.eye(3),np.zeros(3))),32)[0]
 init=np.linalg.solve(np.eye(3)-f[:,:3]+f[:,3,None],f[:,3])
 end,p,v=period(init,128)
 rows.append(dict(row=len(rows)+2,vin=r['vin'],R=R,independent_W=p,difference_W=p-r['W'],head_peak_V=v,difference_V=v-r['Vhead_pk'],residual=max(abs(end-init))))
write('rk4',rows)
print('RK4 cases',len(rows),'max abs delta W, V, residual',*[max(abs(r[k]) for r in rows) for k in ['difference_W','difference_V','residual']])
assert all(abs(r['difference_W'])<.01 and abs(r['difference_V'])<.01 and r['residual']<1e-5 for r in rows)
# Series-L feeding incremental stray C with the ideal source maintained. Lossless solution is v0+I*sqrt(L/C).
ring=[]
for m,cp,I,loss in itertools.product([1,2,3],[50,100,200,500],[5.35,11.32],[0,10,50]):
 lk=L*m*n*n;cap=cp*1e-12;w=1/math.sqrt(lk*cap);a=loss/(2*lk)
 wd=math.sqrt(w*w-a*a);t=math.atan2(wd,a)/wd
 peak=V+I/n*math.exp(-a*t)*math.sin(wd*t)/(wd*cap)
 def rhs(t,x):return [(-x[1]-loss*x[0])/lk,x[0]/cap]
 o=solve_ivp(rhs,[0,t],[I/n,0],rtol=1e-9,atol=1e-11)
 assert o.success and abs(o.y[1,-1]+V-peak)<1e-4
 ring.append(dict(leakX=m,pF=cp,Ipri=I,Rseries=loss,peak_ns=t*1e9,peak_V=peak,over_rating=int(peak>1700)))
write('driven-ringing',ring)
print('Source-fed no RC, over 1700 V',sum(r['over_rating'] for r in ring),'of',len(ring),'peak',max(r['peak_V'] for r in ring))
# Estimate periodic charge balance including finite recharge time and diode drop.
boot=[]
for supply,charge,C,rt,t in itertools.product([11.4,12,12.6],[180,270],[.35,.6,1],[2,5,10],[1,2,3.5]):
 # TI UCC27714 HB maximum operating bias + leakage, plus a gate pull-down over half the cycle.
 q=charge*1e-9+(.00032+.0012)*T
 b=math.exp(-t*1e-6/(rt*C*1e-6))
 high=supply-1.2;drop=q/(C*1e-6)
 vmin=high-drop/(1-b);vstart=high*(1-b)
 boot.append(dict(supply_V=supply,Q_nC=charge,Ceff_uF=C,Rpath=rt,recharge_us=t,first_charge_V=vstart,steady_low_V=vmin,below_uvlo=int(vmin<=8.05),below_10V=int(vmin<10)))
write('bootstrap',boot)
print('HB steady low at/below 8.05 V',sum(r['below_uvlo'] for r in boot),'of',len(boot),'below 10 V',sum(r['below_10V'] for r in boot),'range',min(r['steady_low_V'] for r in boot),max(r['steady_low_V'] for r in boot))
# No correction assumption. Screen accumulated *average winding* volt-second error.
walk=[]
for v,ns in itertools.product([115,125],[1,5,10,20,50]):
 dB=v*ns*1e-9/(4*524.5e-6);offset=.05
 walk.append(dict(V=v,net_error_ns=ns,drift_mT_cycle=dB*1000,cycles_to_extra_50mT=math.ceil(offset/dB),ms_to_extra_50mT=math.ceil(offset/dB)/fs*1000))
write('flux-error',walk)
print('10 ns imbalance at 125 V',walk[7])
# Limited first-transient fault screen. Positive source current feeds a 47 nF head bus
# and a separate 1.5 mH series element. Abruptly remove the arc leaving only stray capacitance.
# Report FIRST crossing of 340 V / 6000 V. At a limit stop, as breakdown invalidates linear behavior.
rows=[]
for cp,lh,init in itertools.product([50,200,1000,5000],[1.125,1.5,1.875],[(103,3.12),(336,.9)]):
 v0,i0=init
 def rhs(t,x):
  i,v,j,e=x
  return [(-.35*i-v)/.0022 if i>0 else 0,(max(i,0)-j-v/50000-max(0,v-428.1)/2.601)/47e-9,(v-e-.5*j)/(lh*.001),j/(cp*1e-12)]
 def peak(t,x):return x[2]
 def limit(t,x):return x[3]-6000
 def over(t,x):return x[3]-340
 peak.terminal=True;peak.direction=-1;limit.terminal=True
 ans=solve_ivp(rhs,(0,14e-6),[i0,v0,i0,v0-.5*i0],events=(peak,limit,over),rtol=1e-8,atol=1e-10,max_step=5e-9)
 assert ans.success and ans.status==1
 rows.append(dict(gap_pF=cp,head_mH=lh,initial_V=v0,initial_A=i0,prehead_peak_V=max(ans.y[1]),time340_ns=ans.t_events[2][0]*1e9 if ans.t_events[2].size else '',reached_6kV=int(ans.t_events[1].size>0),stop_ns=ans.t[-1]*1e9,gap_at_stop=ans.y[3,-1]))
write('gap-opening',rows)
print('Loss of arc with head inductance, reaches 6 kV cutoff',sum(r['reached_6kV'] for r in rows),'of',len(rows),'highest prehead V',max(r['prehead_peak_V'] for r in rows))
# Leakage and input capacitors at the DC source boundary. Nominal 2 uF isolated from remote source.
bus=[]
for cap_u,ls,ii in itertools.product([1.8,2,2.2],[.1,1,5,20],[6,12]):
 bus.append(dict(uF=cap_u,uH=ls,I=ii,frequency_kHz=1e3/(2*math.pi*math.sqrt(cap_u*ls)),max_first_swing_V=125+ii*math.sqrt(ls/cap_u),isolated_ripple_1us_V=ii/cap_u))
write('dc-link',bus)
