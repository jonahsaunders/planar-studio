#!/usr/bin/env python3
"""Board temperature at a load, from the real copper on all four layers.
Each layer is a sheet on a 1 mm grid: copper where the fill is, FR4 elsewhere, joined through the board by FR4 and by every via.
Air takes heat from both faces. Heat sources are the losses in LOSS. Usage: thermal.py [outer_um inner_um amps h_W_m2K]"""
import sys,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as sl
from shapely import contains_xy,prepare
from shapely.ops import unary_union
import copper,board
from place import W,H,PL,TX,TY
a=sys.argv[1:];to,ti=(float(a[0]),float(a[1])) if len(a)>1 else (35.,30.4);I=float(a[2]) if len(a)>2 else 3.;h=float(a[3]) if len(a)>3 else 25.;Ta=30.
G=copper.load();d=1.0;nx,ny=int(W),int(H);X,Y=np.meshgrid((np.arange(nx)+.5)*d,(np.arange(ny)+.5)*d);T=[to,ti,ti,to]
cov=np.zeros((4,ny,nx))
for l in range(4):
    u=unary_union([g for k,n,g,_,_ in G['cu'] if k==l]);prepare(u)
    for ox in(-.25,.25):
        for oy in(-.25,.25): cov[l]+=contains_xy(u,X+ox,Y+oy)/4
slot=np.zeros((ny,nx),bool)
for u,v in((-22.35,-17.05),(-4.45,4.45),(17.05,22.35)): slot|=(abs(X-TX)<14.55)&(Y>TY+u)&(Y<TY+v)
KC,KF=390.,.3;tf=[.10,.64,.64,.10]                         # mm of FR4 credited to each sheet
sh=np.array([(cov[l]*KC*T[l]*1e-6*.9+KF*tf[l]*1e-3)*np.where(slot,1e-3,1) for l in range(4)])
N=4*nx*ny;idx=np.arange(N).reshape(4,ny,nx);R,C,V=[],[],[]
def link(p,q,g): R.extend([p,q]);C.extend([q,p]);V.extend([g,g])
for l in range(4):
    s=sh[l];link(idx[l][:,:-1].ravel(),idx[l][:,1:].ravel(),(2*s[:,:-1]*s[:,1:]/(s[:,:-1]+s[:,1:])).ravel());link(idx[l][:-1].ravel(),idx[l][1:].ravel(),(2*s[:-1]*s[1:]/(s[:-1]+s[1:])).ravel())
DI=[.21e-3,1.065e-3,.21e-3];nv=np.zeros((ny,nx))
for n,x,y,dz,dr in G['vias']: nv[min(ny-1,int(y)),min(nx-1,int(x))]+=np.pi*dr*.02e-6*1e0
for p in G['pads']:
    if p[5]: nv[min(ny-1,int(p[7])),min(nx-1,int(p[6]))]+=np.pi*min(p[5])*.02e-6
for l in range(3): link(idx[l].ravel(),idx[l+1].ravel(),(np.where(slot,1e-9,KF*1e-6/DI[l])+nv*KC/DI[l]).ravel())
k=I/3.;P=np.zeros((4,ny,nx))
LOSS={}
for q in('Q1','Q2','Q3','Q4'): LOSS[q]=1.25*k**2+2.0*k
for q in('D4','D5','D6','D7'): LOSS[q]=I/2*(.95+.11*I)                    # 1200 V SiC, 5 A die, hot
LOSS.update(R16=.93,R17=.93,R18=.17,R57=.17,R23=.02*I*I,PS1=.9,PS2=1.2,BR1=0)
rs=.0472 if to>50 else .0615 if ti>25 else .0944;cu=3.63*k**2*rs/.0472   # winding loss scales with both layers in series
def put(ref,w):
    ps=[p for p in G['pads'] if p[0]==ref];big=max(ps,key=lambda p:p[4].area)[4] if ref[0] in 'QD' else unary_union([p[4] for p in ps])
    m=contains_xy(big.buffer(.3),X,Y);P[0][m]+=w/max(1,m.sum())
for r,w in LOSS.items():
    if w: put(r,w)
w1=[1/T[0],1/T[1],1/T[2],1/T[3]]
for l in range(4):
    u=unary_union([g for kk,n,g,kd,r in G['cu'] if kk==l and kd=='t1' and n==('T1P' if l<2 else 'T1S')]);m=contains_xy(u,X,Y);P[l][m]+=cu*w1[l]/sum(w1)/m.sum()

g=np.zeros((4,ny,nx));face=np.where(slot,0,h*1e-6);g[0]=face;g[3]=face.copy()
# --sink: a 30 x 40 mm finned heatsink, 6 C/W in the same air, on a 1 mm 1.5 W/mK insulating pad behind D4 to D7
if '--sink' in a: m=(X>150)&(X<180)&(Y>8)&(Y<48);g[3][m]=1/(m.sum()*(6+1e-3/(1.5*m.sum()*1e-6)))
# the core: one more node, joined to the windings across a 1.8 mm gap on each face, cooled on its own 43 cm2.
# The build notes call for a silicone gap pad there (1.5 W/mK). --nopad leaves still air plus radiation, 0.045 W/mK in effect.
KG=.045 if '--nopad' in a else 1.5
under=(abs(X-TX)<14)&(abs(Y-TY)<17)&~slot;gp=KG*1e-6/1.8e-3
for l in(0,3):
    q=idx[l][under];link(q,np.full(q.size,N),np.full(q.size,gp));g[l][under]=0
N+=1;P=np.append(P.ravel(),3.0);g=np.append(g.ravel(),h*43e-4)
A=sp.coo_matrix((np.concatenate(V),(np.concatenate(R),np.concatenate(C))),shape=(N,N)).tocsr();D=np.asarray(A.sum(1)).ravel()+g.ravel()
t=sl.spsolve((sp.diags(D+1e-12)-A).tocsc(),P)+Ta;core=t[-1];t=t[:-1].reshape(4,ny,nx)
print(f'{to:.0f} um outside, {ti:.0f} um inside, {I:.0f} A, h = {h:.0f} W/m2K on both faces, {Ta:.0f} C air; {P.sum():.1f} W in the board, windings {cu:.1f} W')
def at(ref):
    p=[p for p in G['pads'] if p[0]==ref];b=max(p,key=lambda p:p[4].area)[4];m=contains_xy(b.buffer(.3),X,Y);return t[0][m].max()
print('  copper under Q1-Q4 '+' '.join(f'{at(q):.0f}' for q in('Q1','Q2','Q3','Q4'))+' C, D4-D7 '+' '.join(f'{at(q):.0f}' for q in('D4','D5','D6','D7'))+f' C, T1 windings {t[:, (abs(Y-TY)<15)&(abs(X-TX)<31)&~slot].max():.0f} C, core {core:.0f} C, R16/R17 {at("R16"):.0f} C')
np.save('/tmp/t.npy',t)
if '--png' in a:
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    f,ax=plt.subplots(figsize=(9,6.2));im=ax.imshow(t[0],extent=(0,W,H,0),cmap='inferno');ax.set_title(f'Top copper, {I:.0f} A out, fan, {Ta:.0f} C air');ax.set_xlabel('mm');ax.set_ylabel('mm');f.colorbar(im,label='C',shrink=.8)
    for r in('Q1','Q2','Q3','Q4','D4','D5','D6','D7','T1'): ax.text(PL[r][0],PL[r][1],r,color='w',ha='center',va='center',fontsize=8)
    f.tight_layout();f.savefig('../review/thermal.png',dpi=130)
