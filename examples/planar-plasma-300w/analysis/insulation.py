"""2D electrostatic slice of the routed upper winding window, linear dielectrics.
KiCad y=80-r. All distances in mm. Grounded side limbs; top/bottom truncated at 3 mm of air.
No mask, space charge, discharge chemistry, surface resistivity, contamination or board defects.
"""
from pathlib import Path
import numpy as np,os,json,csv
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
os.chdir(Path(__file__).resolve().parent)
geom=json.load(open('winding.json'))
# One active bridge polarity. For this polarity S_B is positive, S_A negative (dots 1,4).
centers={'SW_A':.035,'SW_B':.345,'SEC_B':1.655,'SEC_A':1.965}
def solve(dx):
 x=np.linspace(7,43,round(36/dx)+1);z=np.linspace(-3,5,round(8/dx)+1)
 X,Z=np.meshgrid(x,z);shape=X.shape;ids=np.arange(X.size).reshape(shape)
 bulk=(Z>=0)&(Z<=2)&(X>=8.5)&(X<=41)
 eps=np.where(bulk,4.2,1.)
 fixed=(X==7)|(X==43);copper=fixed.copy()
 phi=np.zeros((*shape,4))
 cuts=[]
 for n,g in geom.items():
  p=g['points']
  rr=[80-a[1] for a,b in zip(p,p[1:]) if min(a[0],b[0])<224<max(a[0],b[0]) and a[1]<80]
  for j,r in enumerate(rr):
   high=n in ('SW_A','SEC_B');secondary=n.startswith('SEC')
   count=14 if secondary else 4
   # A layer begins on the upper side, the mirrored half crosses this slice later in each revolution.
   frac=(j+(.75 if n.endswith('B') else .25))/count
   frac=(1-frac) if high else frac
   mask=(abs(X-r)<=g['width']/2+1e-8)&(abs(Z-centers[n])<=.03500001)
   assert mask.any() and not np.any(fixed&mask)
   fixed|=mask;copper|=mask
   phi[mask]=([437.5*(frac-.5)+cm for cm in [0,500,-500,6000]] if secondary else [125*frac]*4)
   cuts.append((r,centers[n],g['width']))
 # Symmetric finite-volume Laplacian, harmonic mean across dielectric interfaces.
 ii=[];jj=[];vv=[]
 for off in [0,1]:
  aa=np.take(ids,range(shape[off]-1),axis=off).ravel();bb=np.take(ids,range(1,shape[off]),axis=off).ravel()
  a=eps.ravel()[aa];b=eps.ravel()[bb];w=2*a*b/(a+b)
  ii.extend([aa,bb,aa,bb]);jj.extend([aa,bb,bb,aa]);vv.extend([w,w,-w,-w])
 M=coo_matrix((np.concatenate(vv),(np.concatenate(ii),np.concatenate(jj))),shape=(X.size,X.size)).tocsc()
 del ii,jj,vv
 f=fixed.ravel();u=phi.reshape(-1,4)
 lu=splu(M[~f,:][:,~f]);rhs=-(M[~f,:][:,f]@u[f]);u[~f]=lu.solve(rhs)
 assert np.max(abs((M@u)[~f]))<1e-6
 out=[]
 for i,cm in enumerate([0,500,-500,6000]):
  dz,dy=np.gradient(phi[:,:,i],z,x);E=np.hypot(dz,dy)/1000
  # Exclude nodes directly touching sharp metal corners from the bulk comparison.
  mid=(Z>=.55)&(Z<=1.45)&(X>=9)&(X<=40)
  farair=(Z>=-2)&(Z<-.35)&(X>9)&(X<40)
  out.append(dict(dx_mm=dx,CM_V=cm,central_FR4_kV_mm=E[mid].max(),air_sample_kV_mm=E[farair].max(),mesh_peak_kV_mm=E[~copper].max()))
  if i==0 and dx==.04:
   fig,ax=plt.subplots(figsize=(10,2.75),layout='constrained')
   a=ax.pcolormesh(X,Z,np.where(copper,np.nan,E),cmap='viridis',norm=LogNorm(vmin=.004,vmax=1),shading='auto')
   for xx,zz,w in cuts:ax.add_patch(plt.Rectangle((xx-w/2,zz-.035),w,.07,color='#f6be57',linewidth=.4))
   ax.add_patch(plt.Rectangle((8.5,0),32.5,2,fill=False,color='white',ls='--',lw=.7))
   ax.set_ylim(4,-2);ax.set(xlabel='Distance from post center (mm)',ylabel='Depth (mm)')
   fig.colorbar(a,ax=ax,label='Field (kV/mm)',pad=.015)
   fig.savefig('../documents/window-field.png',dpi=235);plt.close()
 return out
rows=solve(.08)+solve(.04)
for row in rows:print(row)
with open('window-field.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
