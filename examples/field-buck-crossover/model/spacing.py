# Winding edge gaps from nonlocal, same-plane segments and through-via discs.
import json, numpy as np
def check(name):
 o=json.load(open(name+'.json'))
 p=np.array(o['path']); a,b=p[:-1,:2],p[1:,:2]; v=b-a
 arcs=np.linalg.norm(v,axis=1); mask=arcs<1e-8
 s=np.r_[0,np.cumsum(arcs)]; mid=(s[:-1]+s[1:])/2
 w=np.where(mask,.85,o['w'])/2
 # The bounded distance from either endpoint to another centerline segment
 sep=np.abs(mid[:,None]-mid[None,:])-(arcs[:,None]+arcs[None,:])/2
 sel=(sep>1.7)&((p[:-1,None,2]==p[None,:-1,2])|mask[:,None]|mask[None,:])
 i,j=np.where(sel); gap=np.inf
 for pt in [a,b]:
  r=pt[i]-a[j]; t=np.clip((r*v[j]).sum(axis=1)/np.maximum(arcs[j]**2,1e-12),0,1)
  diff=np.linalg.norm(r-t[:,None]*v[j],axis=1)-w[i]-w[j]
  k=diff.argmin()
  if diff[k]<gap:gap=diff[k];pair=(i[k],j[k])
 # Signed intersection test
 def cross(x,y):return x[:,0]*y[:,1]-x[:,1]*y[:,0]
 assert not np.any((cross(v[i],a[j]-a[i])*cross(v[i],b[j]-a[i])<0)&(cross(v[j],a[i]-a[j])*cross(v[j],b[i]-a[j])<0))
 print(name,'nonlocal min gap (mm)',round(gap,5),pair, 'nonlocal test excludes <1.7 mm path neighbors')
 for k in pair:print(p[k:k+2])
 assert gap>.25
for name in ['A','B','S']:check(name)

