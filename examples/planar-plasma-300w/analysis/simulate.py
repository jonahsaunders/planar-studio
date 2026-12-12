"""PA300 B2. Periodic switched circuit with reflected branch losses plus open-load surrogate.
Requires numpy and scipy. The series head, controls, clamp and parasitics need measured values.
"""
from pathlib import Path
import json,csv,itertools,os
import numpy as np
from scipy.linalg import expm
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
os.chdir(Path(__file__).parent.resolve())
t1=next(t for t in json.load(open('magnetics.json')) if t['hz']==130000)
fs=t1['hz'];Th=1/(2*fs);n=3.5
def write(name,rows):
 with open(name+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
  for r in rows:w.writerow({k:float('%.8g'%x) if isinstance(x,(float,np.floating)) else x for k,x in r.items()})
def case(v,r,lc=2.2e-3,cb=47e-9,lh=1.5e-3,leak=1,td=300e-9,hot=1):
 # linear affine state [choke current, pre-head voltage, electrode current, 1]
 # 1.8 V per conducting SiC diode. Switch, winding and source resistances lumped secondary-side.
 rp=.08*2+t1['RpriAC_ohm'];rs=.35+n*n*rp*hot
 def gen(u,rv):
  return np.array([[-rv/lc,-1/lc,0,u/lc],[1/cb,-1/(5e4*cb),-1/cb,0],[0,1/lh,-(r+.5)/lh,0],[0,0,0,0]])
 on=gen(v*n-3.6,rs);off=gen(-1.8,.42)
 def sample(d,nk):
  m1=expm(on*Th*d/nk);m0=expm(off*Th*(1-d)/nk)
  m=np.linalg.matrix_power(m0,nk)@np.linalg.matrix_power(m1,nk)
  x=np.r_[np.linalg.solve(np.eye(3)-m[:3,:3],m[:3,3]),1.]
  z=[];w=[]
  for h,s in [(m1,d),(m0,1-d)]:
   for _ in range(nk):z.append(x);x=h@x;w.append(s/nk)
  z=np.array(z)
  return r*np.dot(w,z[:,2]**2),z,np.array(w),np.max(abs(x-z[0]))
 d=brentq(lambda y:sample(y,48)[0]-300,.06,.96)
 p,z,w,res=sample(d,160)
 # Include allowance for dead-time and commutation. Lm minimum 75 percent of nominal.
 i=np.max(z[:,0])*n
 i_mag=v*d/(4*fs*t1['Lm_H']*.75)
 cmd=d+(td+2*t1['Lsigma_H']*leak*(i+i_mag)/v)/Th
 vpk=z[:,1].max()
 passed=cmd<=.98 and d<=.90 and vpk<=340 and z[:,0].min()>0 and np.dot(w,z[:,2])<=3
 assert res<1e-6 and abs(p-300)<.02
 row=dict(vin=v,R=r,LmH=lc*1000,CnF=cb*1e9,HmH=lh*1000,leakX=leak,dead_ns=td*1e9,hotX=hot,d_eff=d,d_cmd=cmd,W=p,ILpk=z[:,0].max(),ILmin=z[:,0].min(),Iavg=np.dot(w,z[:,2]),Vhead_pk=vpk,Vload_pk=z[:,2].max()*r,Ipri_pk=i+i_mag,Bpeak_mT=1e3*v*d/(4*fs*4*524.5e-6),cyclic_error=res,within_model=int(passed))
 return row,z,w
rows=[];nom=[];wave=[]
for v,r in itertools.product([115,120,125],[34,68,270,375]):
 q,z,w=case(v,r);nom.append(q)
 if v==120:
  for t,(i,e,j,_),idx in zip(np.cumsum(w)-w,z,range(len(z))):wave.append(dict(R=r,us=t*Th*1e6,drive=int(idx<160),IL=i,VH=e,Iout=j,Vout=j*r))
 for l,c,h,stress in itertools.product([.8,1.2],[.9,1.1],[.75,1.25],[0,1]):
  row,_,_=case(v,r,2.2e-3*l,47e-9*c,1.5e-3*h,3 if stress else 1,350e-9 if stress else 250e-9,1.25 if stress else 1.)
  rows.append(row)
write('rated',nom);write('corners',rows);write('waveform',wave)
print('Nominal',len(nom),'corners',len(rows))
for r in (34,68,270,375):
 q=[o for o in rows if o['R']==r]
 print(r,'pass',sum(o['within_model'] for o in q),'of',len(q),'max head, command, Ipri',*[round(max(o[y] for o in q),4) for y in ['Vhead_pk','d_cmd','Ipri_pk']])
# Load rejection stress model, combine all magnetic energy on source side as a what-if.
# A 125 V bus held at full voltage until delay. A diode path blocks negative choke current.
def reject(v0,i0,delay,protect,LL,C):
 L=LL; vbr=428.1;rd=(567-vbr)/53.4
 def state(t,z):
  i,v,E=z;it=max(0,(v-vbr)/rd) if protect else 0
  drive=437.5 if t<delay else 0
  slope=(drive-v-.9*i)/L
  return [slope if i>0 or slope>0 else 0,(max(i,0)-it-v/50000)/C,v*it]
 times=np.linspace(0,160e-6,1601)
 z=solve_ivp(state,(0,times[-1]),[i0,v0,0],rtol=1e-7,atol=1e-9,max_step=100e-9,t_eval=times).y
 return dict(V0=v0,A0=i0,delay_us=delay*1e6,D8=int(protect),mH=L*1000,nF=C*1e9,Vpk=z[1].max(),Ipk=z[0].max(),TVS_A=max(0,(z[1].max()-vbr)/rd) if protect else 0,TVS_mJ=1000*z[2,-1]),(times,z)
faults=[];waves=[]
for start,delay,protect,stress in itertools.product([(103,3.12),(339,.98),(340,3.2)],[0,2,10,50],[0,1],[0,1]):
 row,(times,z)=reject(*start,delay*1e-6,protect,4.515e-3 if stress else .0037,42.3e-9 if stress else 47e-9)
 faults.append(row)
 if not stress and start[0]==103 and delay==2:
  print('lost arc',row)
  for j in range(0,len(times),4):waves.append(dict(us=times[j]*1e6,D8=protect,v=z[1,j],a=z[0,j]))
write('extinction',faults);write('extinction-wave',waves)
# Evaluate a pessimistic full differential 6 kV ramp into the protected pair through stray coupling
# before conduction by the protective devices. This is not an ignition head circuit model.
coupling=[]
for c,dv in itertools.product([5,20,50,100,200,500],[20,100,500]):
 coupling.append(dict(pF=c,edge_ns=dv,displacement_A=c*6/dv,step_V=6000*c/(42300+c),voltage_from_335=335+6000*c/(42300+c)))
write('injection',coupling)
# Switching/sinking scenarios. 2 conducting devices, 4 commutating, independent of ZVS.
therm=[]
for im,tr,oss,theta in itertools.product([4,8,12],[80,160,260],[4,12],[.18,.35]):
 pcond=2*.08*im**2;ps=4*.5*125*im*tr*1e-9*fs;po=4*oss*1e-6*fs
 pF=pcond+ps+po
 # 12 W allowance for D3-D7, 14 W for other board parts and choke.
 heat=pF+12+14+t1['iron_W']+t1['Cu_10p5_3_W']
 plate=40+(pF+12)*theta
 therm.append(dict(I_A=im,overlap_ns=tr,Eoss_uJ=oss,plate_K_W=theta,FET_W=pF,board_W=heat,plate_C=plate,Tj_C=plate+pF/4*1.45,source_W=300+heat))
write('heat',therm)
print('heat',*[o for o in therm if o['I_A']==12 and o['plate_K_W']==.18 and o['Eoss_uJ']==12])
