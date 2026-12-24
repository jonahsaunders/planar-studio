"""Check segment-to-segment distance even on KiCad's one stator net."""
from collections import Counter,defaultdict
from math import hypot,ceil,dist
import json
import numpy as np
from scipy.spatial import cKDTree
d=json.load(open('build/winding.json'))
ts=d['tracks']
def xy(p):return tuple(round(v,6) for v in p)
def key(p):return xy([p['x'],p['y']])
nodes={key(p):p for p in d['pads']+d['vias']}
# Explicitly land the intermediate star junction on the back arc.
star=next(t for t in ts if t['role']=='star')
star_v=[t['pts'][-1] for t in ts if t['role']=='star-return']
for pt in star_v:
    i=min(range(len(star['pts'])),key=lambda i:dist(pt,star['pts'][i]))
    star['pts'][i]=pt
segments=defaultdict(list)
adj=defaultdict(list)
lengths=defaultdict(float)
for j,t in enumerate(ts):
    layer=t['layer']
    points=list(map(xy,t['pts']))
    length=0
    for a,b in zip(points,points[1:]):
        l=dist(a,b)
        if l==0:continue
        ka=a if a in nodes else (*a,layer)
        kb=b if b in nodes else (*b,layer)
        adj[ka].append((kb,j));adj[kb].append((ka,j))
        count=ceil(l/.55)
        for i in range(count):
            def lerp(k):return [a[u]+(b[u]-a[u])*k/count for u in (0,1)]
            segments[layer].append((lerp(i),lerp(i+1),.15,j,length+l*(i+.5)/count))
        length+=l
    lengths[layer]+=length
degrees=Counter(map(len,adj.values()))
assert degrees[1]==3 and degrees[3]==1 and len(adj)==sum(len(t['pts'])-1 for t in ts)+1,degrees
assert all(len(adj[k])==(1 if p.get('number') in ('A','B','C') else (3 if k in map(xy,star_v) and len(adj[k])==3 else 2)) for k,p in nodes.items())
assert all(len({ts[j]['layer'] for _,j in adj[k]})==1 for k in adj if k not in nodes)
foils={p['name']:p['thicknessMm'] for p in d['cfg']['physicalStack']}
phase={}
visited=set()
for port in 'ABC':
    k=next(k for k,p in nodes.items() if p.get('number')==port)
    prev=None
    path=set()
    resistance=0.
    while len(adj[k])<3:
        assert k not in visited
        visited.add(k)
        nxt,j=next((b,j) for b,j in adj[k] if b!=prev)
        t=ts[j]
        if t['role']=='winding':path.add(j)
        resistance+=dist(k[:2],nxt[:2])*1.724e-5/(.3*foils[t['layer']])
        k,prev=nxt,k
    coils=[ts[j]['coilIndex'] for j in path]
    assert Counter(coils)==Counter({i:6 for i in range('ABC'.index(port),12,3)})
    phase[port]=round(resistance,3)
assert len(visited)+1==len(adj)
# Split long chords before culling candidates. All nearest non-local segments
# are within 3 mm midpoint distance, including terminal pads.
gaps={}
for layer,items in segments.items():
    for k,p in nodes.items():
        radius=1 if p.get('number') in ('A','B','C') else .35
        items.append((k,k,radius,-1,0))
    a,b,r,j,s=map(np.array,zip(*items))
    mid=(a+b)*.5
    h,i=cKDTree(mid).query_pairs(3.0,output_type='ndarray').T
    # Exclude local neighbours along continuous paths and intentional joins.
    keep=(j[h]!=j[i])|(abs(s[h]-s[i])>1.5)|(j[h]<0)
    h,i=h[keep],i[keep]
    # Do not compare a via to its connected local copper or one branch to
    # another at their actual junction. Keep other turns on the same track.
    valid=np.ones(len(h),bool)
    for k in nodes:
        touch=[t for _,t in adj[k] if ts[t]['layer']==layer]
        if not touch: continue
        sel=np.flatnonzero(((mid[h,0]-k[0])**2+(mid[h,1]-k[1])**2<2.25)&
                           ((mid[i,0]-k[0])**2+(mid[i,1]-k[1])**2<2.25))
        for z in sel:
            def joined(n):
                if j[n]<0:return tuple(a[n])==k
                if j[n] not in touch:return False
                t=ts[j[n]]['pts']
                if xy(t[0])==k and s[n]<1.5:return True
                if xy(t[-1])==k and sum(map(dist,t,t[1:]))-s[n]<1.5:return True
                return ts[j[n]]['role']=='star' and k in map(xy,star_v)
            if joined(h[z]) and joined(i[z]):valid[z]=False
    h,i=h[valid],i[valid]
    def separation(p,q,v):
        delta=v-q
        u=np.clip(np.sum((p-q)*delta,axis=1)/np.maximum(1e-16,np.sum(delta**2,axis=1)),0,1)
        return np.linalg.norm(p-q-delta*u[:,None],axis=1)
    def cross(x,y):return x[:,0]*y[:,1]-x[:,1]*y[:,0]
    def straddle(h,i):
        return cross(b[h]-a[h],a[i]-a[h])*cross(b[h]-a[h],b[i]-a[h])<0
    assert not np.any(straddle(h,i)&straddle(i,h))
    gap=np.minimum.reduce([separation(p[x],a[y],b[y]) for x,y in [(h,i),(i,h)] for p in [a,b]])-r[h]-r[i]
    z=gap.argmin()
    print(layer,round(gap[z],5),[(mid[n],j[n],s[n]) for n in (h[z],i[z])])
    gaps[layer]=round(float(gap.min()),5)
print('tracks only at 20 C, ohms',phase)
assert min(gaps.values())>=.25
json.dump(d,open('build/checked.json','w'))
report={'minimum_gap_mm':gaps,'track_ohms_to_star_20C_excluding_barrels':phase,
        'length_mm':{k:round(v,3) for k,v in lengths.items()},'planar_estimates':{k:d[k] for k in ['kt','phaseR','L','B']},'connections':d['groups']}
open('review/winding.json','w').write(json.dumps(report,indent=2)+'\n')
