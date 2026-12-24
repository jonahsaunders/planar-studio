#!/usr/bin/env python3
"""How much the signal tracks cut into the ground copper: track length and vias per net and layer, how much ground is left on each layer,
and for every signal track the length that crosses a gap in the plane next to it."""
import sys,json
from collections import defaultdict
import copper,board
from proj import cls
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union
from pcb import DOM,HERE
G=copper.load(sys.argv[1]) if len(sys.argv)>1 else copper.load();CU=['F.Cu','In1.Cu','In2.Cu','B.Cu']
R=json.load(open(HERE+'/routes.json')) if len(sys.argv)<3 else json.load(open(sys.argv[2]));inv=board.INV
L=defaultdict(lambda:defaultdict(float));V=defaultdict(int)
for n,l,w,p,q in R['seg']: L[inv.get(n,n)][l]+=LineString([p,q]).length
for n,x,y,s,d in R['via']: V[inv.get(n,n)]+=1
rows=sorted(((sum(v.values()),n,v) for n,v in L.items() if n not in('PGND','SGND')),reverse=True,key=lambda t:t[0])
print('net          F.Cu   B.Cu  vias (mm)')
for t,n,v in rows[:int(sys.argv[3]) if len(sys.argv)>3 else 16]: print(f"{n:11s} {v['F.Cu']:6.1f} {v['B.Cu']:6.1f}  {V[n]}")
sig=[r for r in rows];print('all signals: F.Cu %.0f mm, B.Cu %.0f mm, %d vias'%(sum(v['F.Cu'] for _,_,v in sig),sum(v['B.Cu'] for _,_,v in sig),sum(V[n] for _,n,_ in sig)))
for side,net in(('PRI','PGND'),('SEC','SGND')):
    dom=Polygon(DOM[side])
    for i,l in enumerate(CU):
        g=[p for k,n,p,kd,_ in G['cu'] if k==i and n==net and kd=='zone'];u=unary_union(g).intersection(dom) if g else Polygon();big=max((q.area for q in getattr(u,'geoms',[u])),default=0)
        print(f'{net} {l:6s} covers {100*u.area/dom.area:3.0f} % of its side in {len(getattr(u,"geoms",[u]))} piece(s), largest {100*big/dom.area:3.0f} %')
