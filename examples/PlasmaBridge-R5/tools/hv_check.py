#!/usr/bin/env python3
"""Copper spacing against voltage on all six layers, from the filled board, plus the stress through the dielectric between layers.
Voltages: unloaded strike at 125 V input from sim/ (VX 1.33 kV, output 7.7 kV, rectifier 1.51 kV).
Limits, IPC-2221B: outer layers column B4 (coated) 0.8 mm at 500 V plus 3.05 mm per kV above; inner layers column B1 0.25 mm at 500 V plus 2.5 mm per kV above."""
import sys,math,re
from shapely.geometry import Point,Polygon,LineString,box
from shapely.affinity import rotate,translate
from shapely.ops import unary_union
from shapely.strtree import STRtree
from sx import parse,find,one
import board
INV=board.INV;f=sys.argv[1]
d=parse(open(f).read());VX,VO,VR=1331.0,7626.0,1523.0;S=VO/6;D=(VO-VX)/8
LV={'+120V':125,'IN_P':125,'VFUSE':125,'LX1':140,'LX2':140,'XF_P1':140,'OH1':140,'OH2':140,'GH1':140,'GH2':140,'BST1':150,'BST2':150,'BR1':150,'BR2':150}
def dc(n):      # potential during a strike, everything that rises together
    m=re.fullmatch(r'([A-Z]+)(\d+)(?:_(\d))?',n)
    T={'VX':VX,'HV_OUT':VO,'XR0':VX,'XR1':VX*2/3,'XR2':VX/3,'CXM':VX/2}
    if n in T: return T[n]
    if m:
        a,k,j=m.group(1),int(m.group(2)),m.group(3)
        if a=='S': return S*k
        if a=='RO': return VO
        if a=='Y': return VX+D*k
        if a=='B' and j: return VX+D*(k-1+int(j)/3)
        if a=='HD': return VO*(24-k)/24
        if a=='VB': return VX*(5-k)/5
AC=re.compile(r'(M\d|SEC_[AB]|RECT_[PN]|VCLAMP|K[AB]|LI|KR|CLM|M5|LP\d|LN\d|VC\d)$')
# element peaks read from the simulator (sim/pbsim ... vmax=1)
SIM={('KA','LI'):200,('KB','KR'):680,('LI','U0'):715,('KA','U0'):915,('RECT_P','VX'):565,('RECT_P','VCLAMP'):1110,('M5','RECT_P'):665,('M5','VCLAMP'):665}
def stage(n):   # ladder node = a + k*u, u is the drive swing 0..S that every upper node shares; t is the sharing tolerance of a diode pair
    m=re.fullmatch(r'(U|LA|LB|S)(\d)',n)
    if not m: return (0,0,0) if n in('OUT_RTN','SGND') else (dc(n),0,0) if dc(n) is not None else None
    k=int(m[2]);return {'S':(S*k,0,0),'U':(S*k,1,0),'LA':(S*k,.5,.1*S),'LB':(S*(k+.5),.5,.1*S)}[m[1]]
def dv(a,b):
    if a>b: a,b=b,a
    if (a,b) in SIM: return SIM[(a,b)]
    A,B=stage(a),stage(b);stg=re.match(r'(U|LA|LB)\d$',a) or re.match(r'(U|LA|LB)\d$',b)
    if A and B and not(AC.match(a) or AC.match(b)): return max(abs(A[0]-B[0]+(A[1]-B[1])*u) for u in(0,S))+A[2]+B[2]
    aa,bb=AC.match(a),AC.match(b)
    if aa and bb:
        P={a,b}
        if all(re.match(r'(VC\d|VCLAMP)$',n) for n in P): return 60
        if all(re.match(r'(LP\d|RECT_P)$',n) for n in P) or all(re.match(r'(LN\d|RECT_N)$',n) for n in P): return 565
        if 'CLM' in P and P&{'VCLAMP','RECT_N'}: return VR/2*1.1      # equal capacitors, 10 percent parts
        near={'M1':('SEC_A','RECT_P'),'M2':('SEC_B','RECT_P'),'M3':('SEC_A','RECT_N'),'M4':('SEC_B','RECT_N')}
        for m,q in near.items():
            if m in P and P&set(q): return VR/2*1.2
        return VR
    if aa or bb:
        n,o=(a,b) if aa else (b,a);w=B if aa else A;w=w if w else (LV.get(o,15),0,0)
        lo,hi=(-540,540) if re.match(r'RECT_N|LN\d',n) else (-650,650) if n=='KR' else (VX,VR) if n.startswith('VC') and w[0]>100 else (0,VR)
        return max(abs(hi-w[0]),abs(w[0]+w[1]*S-lo))
    return max((stage(n) or (LV.get(n,15),0,0))[0]+(stage(n) or (0,0,0))[1]*S for n in(a,b))
hot=lambda n:dc(n) is not None or AC.match(n) or re.match(r'(U|LA|LB)\d$',n)
def need(v,outer): 
    if outer: return 0.13 if v<=100 else 0.4 if v<=300 else 0.8 if v<=500 else 0.8+0.00305*(v-500)
    return 0.1 if v<=100 else 0.2 if v<=300 else 0.25 if v<=500 else 0.25+0.0025*(v-500)
CU=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'];DIEL=[0.20,0.35,0.12,0.35,0.20]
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
        g=translate(g,x0+x,y0+y)
        for l in CU:
            if l in L or '*.Cu' in L: add(l,str(n[1]) if n else 'T1 winding' if ref=='T1' else 'nc',g,ref)
    if ref=='T1':
        for s in find(fp,'fp_line'):
            l=str(one(s,'layer')[1])
            if l in CU:
                p=[board.rot(*num(one(s,k)),r0) for k in('start','end')];add(l,'LX1' if l in('F.Cu','B.Cu') else 'SEC_A',LineString([(x0+q[0],y0+q[1]) for q in p]).buffer(float(one(one(s,'stroke'),'width')[1])/2),'T1')
for s in find(d,'segment'): add(str(one(s,'layer')[1]),str(one(s,'net')[1]),LineString([num(one(s,'start')),num(one(s,'end'))]).buffer(float(one(s,'width')[1])/2),'')
for s in find(d,'via'):
    for l in CU: add(l,str(one(s,'net')[1]),Point(num(one(s,'at'))).buffer(float(one(s,'size')[1])/2),'')
for z in find(d,'zone'):
    n=one(z,'net')
    for fl in find(z,'filled_polygon'): add(str(one(fl,'layer')[1]),str(n[1]),Polygon([num(q) for q in find(one(fl,'pts'),'xy')]).buffer(0),'')
bad={}
for li,l in enumerate(CU):
    items=[i for i in cu.get(l,[]) if i[0]!='nc' and not i[0].startswith('unconn')];g=[i[1] for i in items];t=STRtree(g)
    for k,i in enumerate(items):
        if not hot(i[0]): continue
        for j in t.query(g[k].buffer(24)):
            n1,n2=i[0],items[j][0]
            if n1==n2 or 'T1 winding' in(n1,n2) or (i[2]=='T1' and items[j][2]=='T1'): continue
            v=dv(n1,n2);q=g[k].distance(g[j]);w=need(v,li in(0,5))
            if q<w-1e-3:
                same=i[2] and i[2]==items[j][2];key=(l,*sorted((n1,n2)),bool(same))
                if key not in bad or q<bad[key][0]: bad[key]=(q,w,v,i[2],items[j][2],g[k].centroid.coords[0])
lim=[(k,v) for k,v in bad.items() if not k[3]];comp=[(k,v) for k,v in bad.items() if k[3]]
print('layout spacings below the limit:',len(lim))
for k,v in sorted(lim,key=lambda t:t[1][0]/t[1][1])[:60]: print(f'  {k[0]} {k[1]} - {k[2]}: {v[0]:.2f} mm, limit {v[1]:.2f} at {v[2]:.0f} V  {v[3]} {v[4]} ({v[5][0]:.1f},{v[5][1]:.1f})')
print('set by the part itself (pad to pad inside one footprint):',len(comp))
P={}
for k,v in comp: P.setdefault(re.match('[A-Z]*',v[3])[0],[]).append((round(v[0],2),round(v[1],2),round(v[2]),v[3]))
for a,L in sorted(P.items()): print('  ',a,min(L))
print('through the board, outside T1 (worst per layer pair):')
T1={}
U=[]
for l in CU:
    m={}
    for n,gg,ref in cu.get(l,[]):
        if ref!='T1' and n!='nc': m.setdefault(n,[]).append(gg)
    U.append({k:unary_union(v) for k,v in m.items()})
W=[]
for i in range(6):
    for j in range(i+1,6):
        t=sum(DIEL[i:j])
        for na,ga in U[i].items():
            for nb,gb in U[j].items():
                if na!=nb and(hot(na) or hot(nb)) and ga.intersects(gb):
                    ar=ga.intersection(gb)
                    if ar.area>0.02: W.append((dv(na,nb)/1000/t,dv(na,nb),t,CU[i],na,CU[j],nb,[round(x) for x in ar.representative_point().coords[0]]))
W.sort(reverse=True)
for w in W[:8]: print(f'   {w[0]:.1f} kV/mm: {w[1]:.0f} V over {w[2]:.2f} mm, {w[3]} {w[4]} - {w[5]} {w[6]} near {w[7]}')
