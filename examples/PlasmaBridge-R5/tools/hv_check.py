#!/usr/bin/env python3
"""Copper spacing against voltage, from the filled board. Voltages are the open-circuit strike case from sim/ (VX 1.27 kV, output 7.6 kV).
Limit: IPC-2221B column B4 (external, coated): 0.8 mm at 500 V, plus 3.05 mm per kV above."""
import sys,math,re
from shapely.geometry import Point,Polygon,LineString,box
from shapely.affinity import rotate
from shapely.ops import unary_union
from shapely.strtree import STRtree
from sx import parse,find,one
import board
INV=board.INV;f=sys.argv[1]
d=parse(open(f).read());S=1267.0
def volt(n):
    m=re.fullmatch(r'([A-Z]+)(\d+)(?:_(\d))?',n)
    T={'RECT_P':(0,1430),'VCLAMP':(0,1430),'M5':(0,1430),'VX':(0,1270),'RECT_N':(-300,300),'SEC_A':(-300,1430),'SEC_B':(-300,1430),'KA':(-300,1430),'KB':(-300,1430),'LI':(-300,1430),'KR':(-300,300),'HV_OUT':(0,7600),'XR0':(0,1270),'XR1':(0,820),'XR2':(0,410),'+120V':(0,125),'IN_P':(0,125),'VFUSE':(0,125),'LX1':(0,140),'LX2':(0,140),'XF_P1':(0,140)}
    if n in T: return T[n]
    if m:
        a,k,j=m.group(1),int(m.group(2)),m.group(3)
        if a=='S': return (0,S*k)
        if a in('U','LA','LB'): return (0,S*(k+1))
        if a=='RO': return (0,7600)
        if a=='Y': return (0,1270+1583*k)
        if a=='YM': return (0,1270+1583*(k-.5))
        if a in('BA','BB'): return (0,1270+1583*(k-1+(int(j) if a=='BA' else 3+int(j))/6))
        if a=='HD': return (0,7600*(24-k)/24)
        if a=='M': return (-300,1430)
        if a=='VC': return (0,1430-40*k)
        if a=='VB': return (0,1270*(5-k)/5)
        if a in('LP','LN'): return (0,1430) if a=='LP' else (-300,300)
    return (0,15)
def dv(a,b):
    A,B=volt(a),volt(b)
    s=lambda n:re.fullmatch(r'M\d|SEC_[AB]|RECT_[PN]|VCLAMP|K[AB]|LI|KR',n)
    if s(a) and s(b): return 900 if re.fullmatch(r'M[1-5]',a) or re.fullmatch(r'M[1-5]',b) else 1430
    r=lambda n:re.fullmatch(r'(S|U|LA|LB|RO|Y|YM|BA|BB|HD|VC|VB|XR|VX|VCLAMP|HV_OUT)(\d*)(?:_(\d))?',n)
    if r(a) and r(b): # these ride up together: compare same-instant values
        lo=S if any(x[0] in'UL' and x[:2]!='LP' for x in(a,b)) else 0
        v=abs(A[1]-B[1]);return max(v,lo)
    return max(A[1]-B[0],B[1]-A[0])
def need(v): return 0.13 if v<=100 else 0.4 if v<=300 else 0.8 if v<=500 else 0.8+0.00305*(v-500)
cu={}
def add(l,net,g,ref): cu.setdefault(l,[]).append((INV.get(net,net),g,ref))
num=lambda e:[float(x) for x in e[1:3]]
for fp in find(d,'footprint'):
    ref=[p[2] for p in find(fp,'property') if p[1]=='Reference'][0];a=[float(x) for x in one(fp,'at')[1:]];x0,y0=a[:2];r0=a[2] if len(a)>2 else 0
    for p in find(fp,'pad'):
        L=[str(q) for q in one(p,'layers')[1:]];n=one(p,'net')
        if not any('Cu' in q for q in L) or p[2]=='np_thru_hole': continue
        at=[float(x) for x in one(p,'at')[1:]];x,y=board.rot(at[0],at[1],r0);sx,sy=[float(q) for q in one(p,'size')[1:]];pa=at[2] if len(at)>2 else 0
        g=Point(0,0).buffer(sx/2) if p[3]=='circle' else box(-sx/2,-sy/2,sx/2,sy/2);g=rotate(g,-pa,origin=(0,0))
        from shapely.affinity import translate
        g=translate(g,x0+x,y0+y)
        for l in('F.Cu','B.Cu'):
            if l in L or '*.Cu' in L: add(l,str(n[1]) if n else 'T1 winding' if ref=='T1' else 'nc',g,ref)
    if ref=='T1':
        for s in find(fp,'fp_line'):
            l=str(one(s,'layer')[1])
            if l in('F.Cu','B.Cu'):
                p=[board.rot(*num(one(s,k)),r0) for k in('start','end')];add(l,'LX1',LineString([(x0+q[0],y0+q[1]) for q in p]).buffer(float(one(one(s,'stroke'),'width')[1])/2),'T1')
for s in find(d,'segment'): add(str(one(s,'layer')[1]),str(one(s,'net')[1]),LineString([num(one(s,'start')),num(one(s,'end'))]).buffer(float(one(s,'width')[1])/2),'')
for s in find(d,'via'):
    for l in('F.Cu','B.Cu'): add(l,str(one(s,'net')[1]),Point(num(one(s,'at'))).buffer(float(one(s,'size')[1])/2),'')
for z in find(d,'zone'):
    n=one(z,'net')
    for fl in find(z,'filled_polygon'): add(str(one(fl,'layer')[1]),str(n[1]),Polygon([num(q) for q in find(one(fl,'pts'),'xy')]).buffer(0),'')
bad={}
for l in('F.Cu','B.Cu'):
    items=cu[l];g=[i[1] for i in items];t=STRtree(g);hv=[k for k,i in enumerate(items) if max(map(abs,volt(i[0])))>100]
    for k in hv:
        n1=items[k][0]
        for j in t.query(g[k].buffer(26)):
            n2=items[j][0]
            if n1==n2 or 'nc' in(n1,n2) or 'T1 winding' in (n1,n2): continue
            if n2.startswith('unconn') or n1.startswith('unconn'): continue
            v=dv(n1,n2);q=g[k].distance(g[j])
            if q<need(v)-1e-3:
                same=items[k][2] and items[k][2]==items[j][2];key=(l,*sorted((n1,n2)),bool(same))
                if key not in bad or q<bad[key][0]: bad[key]=(q,need(v),v,items[k][2],items[j][2],g[k].centroid.coords[0])
lim=[(k,v) for k,v in bad.items() if not k[3]];comp=[(k,v) for k,v in bad.items() if k[3]]
print('layout spacings below the limit:',len(lim))
for k,v in sorted(lim,key=lambda t:t[1][0]/t[1][1]): print(f'  {k[0]} {k[1]} - {k[2]}: {v[0]:.2f} mm, limit {v[1]:.2f} at {v[2]:.0f} V  {v[3]} {v[4]} ({v[5][0]:.1f},{v[5][1]:.1f})')
print('set by the part itself (pad to pad inside one footprint):',len(comp))
P={}
for k,v in comp: P.setdefault(v[3][:2] if v[3] else '',[]).append((round(v[0],2),round(v[1],2),v[3]))
for a,L in P.items(): print('  ',a,min(L))
