"""3-D electrostatics around the output divider: how much each floating divider node follows when HV_OUT and the string collapse.
Writes ../sim/follow.json for hv_check.py. Needs pyamg."""
import re,json,numpy as np,scipy.sparse as sp,pyamg,copper
from shapely import contains_xy,prepare
from shapely.ops import unary_union
G=copper.load();X0,Y0,X1,Y1=130,62,254,120;h=.4
xs=np.arange(X0+h/2,X1,h);ys=np.arange(Y0+h/2,Y1,h);X,Y=np.meshgrid(xs,ys);ny,nx=X.shape
D=[0,.3555,.6555,.9805,1.2805,1.636]
zt=np.r_[-np.cumsum(.18*1.4**np.arange(12))[::-1],D,1.636+np.cumsum(.18*1.4**np.arange(12))]          # node planes
nz=len(zt)
nets={}
for l,n,g,k,r in G['cu']:
    b=g.bounds
    if b[2]>X0 and b[0]<X1 and b[3]>Y0 and b[1]<Y1: nets.setdefault(n,{}).setdefault(l,[]).append(g)
N=nz*ny*nx;rep=np.arange(N).reshape(nz,ny,nx);cond={}
flat=rep.reshape(-1).copy()
for n,L in nets.items():
    a=[]
    for l,gs in L.items():
        u=unary_union(gs);prepare(u);m=contains_xy(u,X,Y);a.append(((12+l)*ny*nx+np.arange(ny*nx))[m.ravel()])
    a=np.concatenate(a)
    if len(a): cond[n]=a
eps=np.where((zt[:-1]>=-1e-9)&(zt[1:]<=1.6361),4.4,1.0)
I=[];J=[];Q=[]
def add(a,b,g): I.append(a.ravel());J.append(b.ravel());Q.append(np.full(a.size,g))
for k in range(nz-1): add(rep[k],rep[k+1],eps[k]*h*h/(zt[k+1]-zt[k]))
for k in range(nz):
    t=(eps[k-1]*(zt[k]-zt[k-1])/2 if k else 0)+(eps[k]*(zt[k+1]-zt[k])/2 if k<nz-1 else 0);add(rep[k][:,:-1],rep[k][:,1:],t);add(rep[k][:-1],rep[k][1:],t)
for n,a in cond.items(): flat[a]=a.min()
un,inv=np.unique(flat,return_inverse=True);I,J,Q=map(np.concatenate,(I,J,Q));I=inv[I];J=inv[J];m=I!=J;I,J,Q=I[m],J[m],Q[m];n=len(un)
A=sp.coo_matrix((np.r_[Q,Q,-Q,-Q],(np.r_[I,J,I,J],np.r_[I,J,J,I])),(n,n)).tocsr()
# 1206 body, 0.04 pF pad to pad
f=8.854e-3  # pF/mm
B=[(f'HD{k}' if k else 'HV_OUT',f'HD{k+1}') for k in range(23)]
extra=[(inv[cond[a][0]],inv[cond[b][0]]) for a,b in B if a in cond and b in cond];ea=np.array(extra);g=np.full(len(ea),.04/f)
A=A+sp.coo_matrix((np.r_[g,g,-g,-g],(np.r_[ea[:,0],ea[:,1],ea[:,0],ea[:,1]],np.r_[ea[:,0],ea[:,1],ea[:,1],ea[:,0]])),(n,n)).tocsr()
flo=lambda q:re.match(r'HD\d+$',q);fix={q:inv[a[0]] for q,a in cond.items() if not flo(q)}
top=np.r_[inv[rep[0].ravel()],inv[rep[-1].ravel()]]
fx=np.unique(np.r_[list(fix.values()),top]);fr=np.setdiff1d(np.arange(n),fx);Aff=A[fr][:,fr].tocsr();d=1/np.sqrt(Aff.diagonal());S=(sp.diags(d)@Aff@sp.diags(d)).tocsr();ml=pyamg.ruge_stuben_solver(S,max_coarse=300);Afx=A[fr]
R={}
drv={'HV_OUT':['HV_OUT']}
for k in range(1,8): drv[f'Y{k}']=[f'Y{k}',f'B{k}_2',f'B{k+1}_1']
for q,ns in drv.items():
    v=np.zeros(n)
    for z_ in ns:
        if z_ in fix: v[fix[z_]]=1
    b=-(Afx@v)*d;y=ml.solve(b,tol=1e-9,accel='cg');v[fr]=d*y
    for k in range(1,24): R.setdefault(f'HD{k}',{})[q]=float(v[inv[cond[f'HD{k}'][0]]])
json.dump(R,open(copper.T+'/../sim/follow.json','w'))
for k in range(1,24,2): print(f'HD{k}',{q:round(v,2) for q,v in R[f'HD{k}'].items() if v>.02},'sum',round(sum(R[f"HD{k}"].values()),2))
