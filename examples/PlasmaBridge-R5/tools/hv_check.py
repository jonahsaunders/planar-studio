#!/usr/bin/env python3
"""High-voltage spacing on the filled board: copper gaps on all six layers, through the board, T1 core, screws and lugs.
Voltages come from the simulator, node pair by node pair (volts.py). Two limits, the larger applies:
  sustained, IPC-2221B: outer layers coated (B4) 0.8 mm at 500 V plus 3.05 mm per kV; inner layers (B1) 0.25 mm at 500 V plus 2.5 mm per kV
  surge of microseconds, when the gap breaks down: IEC 60664-1 clearance in air for an uneven field; 10 kV/mm inside the board"""
import sys,math
import numpy as np
from shapely.geometry import Point,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
import copper
from volts import dv2,PRI
G=copper.load(sys.argv[1]) if len(sys.argv)>1 else copper.load();CU=['F','In1','In2','In3','In4','B']
B4=lambda v:.13 if v<=100 else .4 if v<=300 else .8 if v<=500 else .8+.00305*(v-500)
B1=lambda v:.1 if v<=100 else .2 if v<=300 else .25 if v<=500 else .25+.0025*(v-500)
AIR=lambda v:float(np.interp(v,[0,330,500,800,1500,2500,4000,6000,8000,12000],[0,.01,.04,.1,.5,1.5,3,5.5,8,14]))
SAME=[{'T1P','LX2','XF_P1','nc:T1.PM'},{'T1S','SEC_A','SEC_B','nc:T1.SA','nc:T1.SB','nc:T1.SC'}]      # one winding; t1_check.py takes it turn by turn
bad={}
for li in range(6):
    it=[(n,g,k,r) for l,n,g,k,r in G['cu'] if l==li];t=STRtree([i[1] for i in it]);nets={i[0] for i in it};o=li in(0,5);f=B4 if o else B1
    lim=lambda a,b:(lambda s,w,u:(max(f(s),AIR(u) if o else u/1e4),s,w,u))(*dv2(a,b))
    hot={n for n in nets if max(dv2(n,'SGND')[0],dv2(n,'PGND')[0],dv2(n,'SGND')[2])>100};reach={n:max(lim(n,m)[0] for m in nets) for n in hot}
    for a,(n,g,k,r) in enumerate(it):
        if n not in hot: continue
        for b in t.query(g.buffer(reach[n])):
            m,h,k2,r2=it[b]
            if m==n or (m in hot and b<a) or any({n,m}<=s for s in SAME): continue
            need,s,w,u=lim(n,m)
            if max(s,u)<=50: continue
            q=g.distance(h);part=k==k2=='pad' and r==r2;key=(CU[li],*sorted((n,m)),part)
            if q<need-1e-3 and (key not in bad or q<bad[key][0]): bad[key]=(q,need,s,u,w,f'{k} {r}'.strip(),f'{k2} {r2}'.strip(),[round(c,1) for c in g.centroid.coords[0]])
own={k[:3]:v[0] for k,v in bad.items() if k[3]}      # a gap no tighter than the part's own pads is the part's
lay={k:v for k,v in bad.items() if not k[3] and v[0]<own.get(k[:3],9e9)*.99-1e-3 and not(k[:3] in own and v[0]>=own[k[:3]]-.03)}
show=lambda k,v:f'  {k[0]:3} {k[1]} - {k[2]}: {v[0]:.2f} mm, limit {v[1]:.2f}; sustained {v[2]:.0f} V ({v[4]}), surge {v[3]:.0f} V; {v[5]} / {v[6]} near {v[7]}'
print('layout gaps below the limit:',len(lay))
for k,v in sorted(lay.items(),key=lambda t:t[1][0]/t[1][1]): print(show(k,v))
P=[(k,v) for k,v in bad.items() if k[3]];print('set by the part itself, pad to pad:',len(P))
for k,v in sorted(P,key=lambda t:t[1][0]/t[1][1]): print(show(k,v))
U={}
for l,n,g,k,r in G['cu']: U.setdefault((l,n),[]).append(g)
U={q:unary_union(v) for q,v in U.items()}
print('through the board, outside T1, worst:');DI=[.3555,.30,.325,.30,.3555];W=[]
for (l,a),ga in U.items():
    for (m,b),gb in U.items():
        if m<=l or a==b or any({a,b}<=s for s in SAME) or {a[:2],b[:2]}=={'T1'}: continue
        s,w,u=dv2(a,b);t=sum(DI[l:m]);v=max(s,u)
        if v/1000/t>1.5 and ga.intersects(gb):
            x=ga.intersection(gb)
            if x.area>.01: W.append((v/1000/t,f'  {v/1000/t:.1f} kV/mm: {v:.0f} V over {t:.2f} mm, {CU[l]} {a} - {CU[m]} {b} near {[round(c) for c in x.representative_point().coords[0]]}'))
for w in sorted(W,reverse=True)[:5]: print(w[1])
prim=set(PRI)|{'T1P'};best={}
for (l,a),ga in U.items():
    for (m,b),gb in U.items():
        if m==l and a in prim and b not in prim and b[:2]!='nc' and b[:6]!='unconn': best[CU[l]]=min(best.get(CU[l],(9e9,)),(ga.distance(gb),a,b))
print('primary to secondary, smallest per layer:',', '.join(f'{k} {v[0]:.2f} mm ({v[1]}-{v[2]})' for k,v in best.items()))
sl=[box(84.8,33,114,42),box(84.8,54.5,114,59.9),box(84.8,15.2,114,20.4)]
print('T1 copper to the core slot walls: secondary, buried,',round(min(min(g.distance(s) for s in sl) for (l,n),g in U.items() if n=='T1S'),2),'mm; primary, outer faces,',round(min(min(g.distance(s) for s in sl) for (l,n),g in U.items() if n=='T1P'),2),'mm')
for ref,x,y,d in G['holes']:
    if ref[0]!='H': continue
    c=Point(x,y).buffer(3.5);L=[(g.distance(c),B4(v),n,v) for (l,n),g in U.items() if l in(0,5) for v in[max(dv2(n,'SGND')[0],dv2(n,'PGND')[0])] if v>150];q=min(L,key=lambda t:t[0]/t[1]);print(f'screw {ref}, 7 mm head: {q[0]:.1f} mm to {q[2]} at {q[3]:.0f} V, limit {q[1]:.1f}'+('  -> nylon hardware here' if q[0]<q[1] else ''))
j={p[0]:p[4] for p in G['pads'] if p[0] in('J2','J3')};L=sorted((g.distance(j['J2']),n) for (l,n),g in U.items() if l in(0,5) and n!='HV_OUT' and dv2('HV_OUT',n)[0]>3000);print(f'HV OUT lug: {L[0][0]:.1f} mm to {L[0][1]}, limit {B4(dv2("HV_OUT",L[0][1])[0]):.1f} coated; {j["J2"].distance(j["J3"]):.0f} mm to ARC RETURN')
e=box(0,0,254,152).exterior;print('closest 7.8 kV copper to the board edge:',round(min(g.distance(e) for (l,n),g in U.items() if dv2(n,'SGND')[0]>7000),1),'mm')
