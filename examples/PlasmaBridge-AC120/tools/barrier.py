#!/usr/bin/env python3
"""Insulation distances measured on the filled board: mains side to output side on every layer, through the board, to the T1 core,
to earth, to the screws and to the board edge. Includes the T1 windings, which carry no net name for KiCad to check.
Targets (IEC 62368-1 / 61010-1 practice, 132 Vac line, pollution degree 2, material group III):
  mains to output, reinforced   creepage 5.0 mm (250 V row), clearance 4.0 mm, solid insulation 0.4 mm
  mains to earth or core, basic creepage 2.5 mm
These are design targets, not a certification."""
import copper,board
from proj import cls
from place import TX,TY,W,H,PL
from shapely.geometry import box,Point
from shapely.ops import unary_union
G=copper.load();CU=['F.Cu','In1.Cu','In2.Cu','B.Cu']
def side(n):
    if n in('T1P','nc:T1.PM'): return 'P'
    if n in('T1S','nc:T1.SM'): return 'S'
    if n.startswith('nc:') or n.startswith('unconnected'):
        r=n[3:].split('.')[0] if n.startswith('nc:') else n.split('(')[1].split('-')[0]
        return 'P' if r in('U1','U2','U3','T2') else 'S' if r=='J2' else '?'
    c=cls(n);return 'E' if c=='EARTH' else 'P' if c in('MAINS','PRI_170V','HIGH_SIDE','PRIMARY') else 'S'
def merge(f): 
    o={}
    for l,n,g,k,r in G['cu']:
        if f(side(n)): o.setdefault(l,[]).append((g,n,k,r))
    return o
P,S,E=merge(lambda s:s=='P'),merge(lambda s:s=='S'),merge(lambda s:s=='E');bad=0
print('unclassified copper:',sorted({n for _,n,_,_,_ in G['cu'] if side(n)=='?'}) or 'none')
def near(A,B): return min(((a[0].distance(b[0]),a,b) for a in A for b in B),key=lambda t:t[0])
def row(t,d,lim,x=''):
    global bad;ok=d>=lim-1e-3;bad+=not ok;print(f"  {t:44s} {d:5.2f} mm, target {lim:.1f}  {'ok' if ok else 'BELOW'}  {x}")
nm=lambda a:f'{a[1]} {a[2]} {a[3]}'.strip()
print('Mains side to output side, along the board')
for l in range(4):
    if l in P and l in S: d,a,b=near(P[l],S[l]);row(CU[l],d,5.0,f'{nm(a)} - {nm(b)}')
print('Mains side to output side, through the board');D=[.2104,1.065,.2104];worst=9
for l in range(4):
    for m in range(4):
        if l==m or l not in P or m not in S: continue
        x=unary_union([g[0] for g in P[l]]).intersection(unary_union([g[0] for g in S[m]]))
        if x.area>.01: worst=min(worst,sum(D[min(l,m):max(l,m)])) ;print(f'  {CU[l]} over {CU[m]}: {x.area:.0f} mm2 through {sum(D[min(l,m):max(l,m)]):.2f} mm')
row('thinnest board material between the two sides',worst,0.4)
print('Earth')
for A,t in((P,'mains side'),(S,'output side')):
    d=min(near(E[l],A[l])[0] for l in range(4) if l in E and l in A);row('PE to '+t,d,2.5)
R=lambda x0,y0,x1,y1:box(x0,y0,x1,y1)
print('T1 core. It touches nothing, so each side needs basic insulation to it')
slots=[R(TX-14.55,TY+a,TX+14.55,TY+b) for a,b in((-22.35,-17.05),(-4.45,4.45),(17.05,22.35))];body=R(TX-13.95,TY-21.6,TX+13.95,TY+21.6)
for A,t in((P,'mains side'),(S,'output side')):
    row('slot walls to '+t+' copper',min(g[0].distance(s) for l in range(4) for g in A.get(l,[]) for s in slots),2.5)
    row('core outline to other '+t+' copper, outer faces',min(g[0].distance(body) for l in(0,3) for g in A.get(l,[]) if g[2]!='t1' and not g[1].startswith('nc:T1')),2.5)
print('Screws and edge')
for h in('H1','H2','H3','H4'):
    c=Point(*PL[h][:2]).buffer(3.5);A=S if h in('H2','H4') else P;d,a=min(((g[0].distance(c),g) for l in range(4) for g in A[l]),key=lambda t:t[0]);row(f'{h}, 7 mm screw head',d,2.5,nm(a))
e=box(0,0,W,H).exterior;d,a=min(((g[0].distance(e),g) for l in range(4) for g in P[l]),key=lambda t:t[0]);print(f'  mains-side copper to the board edge {d:.2f} mm ({nm(a)}); keep metal 5 mm away from the edge')
print('below target:',bad)
