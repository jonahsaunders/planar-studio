"""Continuity, nonlocal copper distance, and projected target sweep. No field solver."""
from collections import defaultdict
from math import ceil,dist,pi,hypot,log,sqrt
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from encoder import routes,feeds
import json
d=json.load(open('build/checked.json'))
pads={(ref,int(i)):(round(x,6),round(-y,6)) for ref,i,x,y,w,h in json.load(open('build/lands.json')) if ref=='U6'}
def xy(p):return tuple(round(v,6) for v in p)
def check(net,pins):
    paths=[(w,l,pts) for n,w,l,pts in routes() if n==net]
    holes={xy(p) for _,l,p in paths if l=='via'}
    def node(p,l):return xy(p) if xy(p) in holes else (*xy(p),l)
    edges=defaultdict(list)
    for w,l,pts in paths:
        if l=='via':continue
        for p,q in zip(pts,pts[1:]):
            a,b=node(p,l),node(q,l)
            assert a!=b
            edges[a].append((b,l,w));edges[b].append((a,l,w))
    a,b=(node(pads['U6',i],'F.Cu') for i in pins)
    assert {k for k,v in edges.items() if len(v)!=2}=={a,b}
    assert len(edges[a])==len(edges[b])==1
    length=0;seen=set();lines=defaultdict(list);via_pos={}
    while True:
        assert a not in seen
        seen.add(a)
        if len(a)==2:via_pos[a]=length
        if a==b:break
        q,l,w=next(v for v in edges[a] if v[0] not in seen)
        step=dist(a[:2],q[:2]);parts=ceil(step/.38)
        s=np.linspace(a[:2],q[:2],parts+1)
        for j in range(parts):
            lines[l].append((*s[j],*s[j+1],w/2,length+(j+.5)*step/parts))
        length+=step;a=q
    assert len(seen)==len(edges) and holes==set(via_pos)
    closest=10
    for layer,ls in lines.items():
        # A through via has copper on every crossing layer.
        for (x,y),at in via_pos.items():ls.append((x,y,x,y,.275,at))
        v=np.array(ls);a=v[:,:2];b=v[:,2:4]
        i,j=cKDTree((a+b)/2).query_pairs(1.6,output_type='ndarray').T
        far=abs(v[i,5]-v[j,5])>1.5
        i=i[far];j=j[far]
        if not len(i):continue
        def gap(u,h,t):
            r=t-h
            k=np.clip(((u-h)*r).sum(1)/np.maximum((r*r).sum(1),1e-20),0,1)
            return np.linalg.norm(u-h-k[:,None]*r,axis=1)
        def straddle(a,b,c,d):
            def cross(u,v):return u[:,0]*v[:,1]-u[:,1]*v[:,0]
            return cross(b-a,c-a)*cross(b-a,d-a)<0
        m=np.minimum.reduce([gap(p[k],a[g],b[g]) for p in (a,b) for k,g in ((i,j),(j,i))])
        m[straddle(a[i],b[i],a[j],b[j])&straddle(a[j],b[j],a[i],b[i])]=0
        m-=v[i,4]+v[j,4]
        k=m.argmin()
        assert m[k]>.14999,(net,layer,m[k],ls[i[k]],ls[j[k]])
        closest=min(closest,m[k])
    return dict(pins=pins,track_mm=round(length,3),vias=len(holes),min_nonlocal_track_via_gap_mm=round(float(closest),4))
checks={n:check(n,p) for n,p in [('EXC',[1,2]),('RX0',[4,6]),('RX1',[5,7])]}
# Confirm all new phase legs are outside the existing back feed arcs.
for t in d['tracks']:
    if t['layer']=='B.Cu':
        for x,y in t['pts']:
            if abs(x)<5:assert y>-42
    if t['layer']=='F.Cu':
        for x,y in t['pts']:
            if abs(x)<5:assert y>-35
for p in d['pads']+d['vias']:
    if p.get('number') not in ('A','B','C') and abs(p['x'])<5:assert p['y']>-35
# Circular spiral current-sheet approximation in free space. No nearby metal.
di=.10251;do=.10925;rho=(do-di)/(do+di)
L=4*pi*1e-7*36*(do+di)/4*(log(2.46/rho)+.2*rho**2)
f=1/(2*pi*sqrt(L*330e-12/2))
assert 2.4e6<f<5e6
# Signed-area projection of the actual ordered receive traces. Close the
# lead-out at the IC and integrate only the part inside the half-annulus.
def project(net):
    strokes=[(p,q) for n,w,l,t in routes() if n==net and l!='via' for p,q in zip(t,t[1:])]
    adj=defaultdict(list)
    for p,q in strokes:adj[xy(p)].append(xy(q));adj[xy(q)].append(xy(p))
    path=[next(p for p in adj if len(adj[p])==1)]
    for _ in strokes:path.append(next(v for v in adj[path[-1]] if len(path)==1 or v!=path[-2]))
    assert len(set(path))==len(path)
    # Integrate r^2 / 2 dtheta, clamped to the radial extent of the metal.
    pieces=np.vstack([np.linspace(a,b,ceil(dist(a,b)/.08),endpoint=False) for a,b in zip(path,path[1:]+path[:1])])
    p=pieces;q=np.roll(p,-1,axis=0);m=(p+q)/2
    area=.5*(np.clip((m*m).sum(1),44.8**2,52.3**2)-44.8**2)*np.arctan2(p[:,0]*q[:,1]-p[:,1]*q[:,0],(p*q).sum(1))
    return np.array([area[(m@np.array([np.cos(a),np.sin(a)]))>.1].sum() for a in np.arange(360)*pi/180])
u,v=map(project,('RX0','RX1'))
def norm(x):return (x-x.mean())*2/np.ptp(x)
z=norm(u)+1j*norm(v);angle=np.unwrap(np.angle(z));slope=np.diff(angle)
assert np.all(slope>0) or np.all(slope<0)
assert abs(angle[-1]-angle[0])>6.2
r=dict(loops=checks,free_space_uH=round(L*1e6,3),ideal_MHz=round(f/1e6,3),
    area_sweep=dict(samples=360,monotone=True,normalized_min_magnitude=round(float(min(abs(z))),4),
      normalized_max_magnitude=round(float(max(abs(z))),4)),
    scope='Copper centre lines and via lands. Ignore pairs within 1.5 mm along a path. The projected signed area ignores fields, eddy currents, layer spacing, gain, noise and motor coupling. Measure L, Rp, resonance and angle error with the actual rotor.')
print(r)
Path('review/encoder.json').write_text(json.dumps(r,indent=2)+'\n')
Path('build/area.json').write_text(json.dumps([norm(x).tolist() for x in [u,v]]))
