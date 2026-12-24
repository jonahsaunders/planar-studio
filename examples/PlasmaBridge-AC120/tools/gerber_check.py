#!/usr/bin/env python3
"""Rebuild the nets from the Gerbers and drills alone and compare them with the schematic; then drive 1 A through each
transformer winding cut from the same copper and count its turns from the current crossing the core window."""
import math,re,glob,sys,collections,warnings,zipfile,tempfile
warnings.filterwarnings('ignore')
import numpy as np,scipy.sparse as sp,scipy.sparse.linalg as sl
from gerbonara import GerberFile
from gerbonara.utils import MM
from gerbonara import graphic_primitives as gp
from shapely.geometry import Point,Polygon,LineString,box
from shapely.ops import unary_union
from shapely import affinity,contains_xy,prepare
from shapely.strtree import STRtree
import board
t=tempfile.mkdtemp();zipfile.ZipFile(board.ROOT+'/production/PlasmaBridge_AC120-gerbers.zip').extractall(t)
def prim(p):
    if isinstance(p,gp.Circle): return Point(p.x,p.y).buffer(p.r,32)
    if isinstance(p,gp.Line): return LineString([(p.x1,p.y1),(p.x2,p.y2)]).buffer(p.width/2,16) if (p.x1,p.y1)!=(p.x2,p.y2) else Point(p.x1,p.y1).buffer(p.width/2,16)
    if isinstance(p,gp.Rectangle): return affinity.rotate(box(p.x-p.w/2,p.y-p.h/2,p.x+p.w/2,p.y+p.h/2),math.degrees(p.rotation),origin=(p.x,p.y))
    if isinstance(p,gp.ArcPoly): return Polygon((p.approximate_arcs() if hasattr(p,'approximate_arcs') else p).outline).buffer(0)
    raise TypeError(type(p))
def layer(f):
    out=Polygon();dark=[]
    for o in GerberFile.open(f).objects:
        for p in o.to_primitives(unit=MM):
            s=prim(p)
            if s.is_empty: continue
            if p.polarity_dark: dark.append(s)
            else: out=unary_union([out]+dark).difference(s);dark=[]
    return unary_union([out]+dark)
LAY=['F_Cu.gtl','In1_Cu.g1','In2_Cu.g2','B_Cu.gbl'];cu={l.split('.')[0]:layer(glob.glob(f'{t}/*{l}')[0]) for l in LAY}
dr=[];pend=None
for kind in('PTH','NPTH'):
    tools={};d=None
    for line in open(glob.glob(f'{t}/*-{kind}.drl')[0]):
        line=line.strip();m=re.match(r'T(\d+)C([\d.]+)',line)
        if m: tools[m[1]]=float(m[2]);continue
        m=re.match(r'T(\d+)$',line)
        if m: d=tools.get(m[1]);continue
        m=re.match(r'(?:G00)?X([-\d.]+)Y([-\d.]+)(?:G85X([-\d.]+)Y([-\d.]+))?$',line)
        if m and d: x,y=float(m[1]),float(m[2]);x2,y2=(float(m[3]),float(m[4])) if m[3] else (x,y);dr.append((x,y,x2,y2,d,kind))
print('drill hits',collections.Counter(k[-1] for k in dr))
P=[(l,g) for l,s in cu.items() for g in getattr(s,'geoms',[s])];tree=STRtree([g for _,g in P]);par=list(range(len(P)))
def f(i):
    while par[i]!=i: par[i]=par[par[i]];i=par[i]
    return i
print('copper islands',dict(collections.Counter(l for l,_ in P)))
for x,y,x2,y2,d,k in dr:
    c=(LineString([(x,y),(x2,y2)]) if (x,y)!=(x2,y2) else Point(x,y)).buffer(d/2+.01)
    hit=[int(i) for i in tree.query(c) if P[i][1].intersects(c)]
    if k=='NPTH':
        near=min(P[i][1].distance(c) for i in tree.query(c.buffer(2))) if len(tree.query(c.buffer(2))) else 9
        if near<.2: print('NPTH close to copper',x,y,near)
        continue
    for i in hit[1:]: par[f(i)]=f(hit[0])
    if not {'F_Cu','B_Cu'}<={P[i][0] for i in hit}: print('barrel without outer pad',x,y,d)
b=board.Board();b.load(None);groups=collections.defaultdict(lambda:collections.defaultdict(list));n=0;T1={}
for p in b.pads:
    if not p['net'] or not any('Cu' in l for l in p['layers']): continue
    q=Point(p['x'],-p['y']);hit=[int(i) for i in tree.query(q.buffer(.05)) if P[i][0]=='F_Cu' and P[i][1].buffer(.02).intersects(q)]
    if not hit: # hole centre: use the annulus
        hit=[int(i) for i in tree.query(q.buffer(3)) if P[i][0]=='F_Cu' and P[i][1].distance(q)<p['sx']/2]
    n+=1;c=f(hit[0]) if hit else ('none',p['ref'],p['num']);groups[c][p['net']].append(p['ref']+'.'+p['num'])
    if p['ref']=='T1': T1.setdefault(p['num'],[]).append((p['x'],-p['y']))
N=lambda s:board.INV.get(s,s)
print(n,'pads located;',len(groups),'copper groups')
for c,ns in groups.items():
    if len(ns)>1: print('  joined:',{N(k):len(v) for k,v in ns.items()})
w=collections.defaultdict(set)
for c,ns in groups.items():
    for k in ns: w[k].add(c)
print('nets split:',{N(k):[groups[c][k][:3] for c in v] for k,v in w.items() if len(v)>1} or 'none')
print('nets seen',len(w),'of',len(board.INV))
fl=[(P[i][0],round(P[i][1].area,2),[round(v,1) for v in P[i][1].centroid.coords[0]]) for i in range(len(P)) if f(i) not in groups and f(i)==i]
print('copper with no pad on it:',fl or 'none')
# ---- windings
h=0.1;x0,x1,y0,y1=69.,154.,-44.,-8.;nx=int((x1-x0)/h);ny=int((y1-y0)/h);X=x0+(np.arange(nx)+.5)*h;Y=y0+(np.arange(ny)+.5)*h;GX,GY=np.meshgrid(X,Y);rho=1.72e-5
def wind(a,bn):
    comp=f(next(int(i) for i in tree.query(Point(T1[a][0]).buffer(.9)) if P[i][0]=='F_Cu' and P[i][1].distance(Point(T1[a][0]))<.8))
    M=[]
    for l in cu:
        s=unary_union([P[i][1] for i in range(len(P)) if P[i][0]==l and f(i)==comp]).intersection(box(x0,y0,x1,y1));prepare(s);M.append(contains_xy(s,GX,GY) if not s.is_empty else np.zeros(GX.shape,bool))
    M=np.array(M);idx=-np.ones(M.shape,int);idx[M]=np.arange(M.sum());m=M.sum();A=[];B=[];G=[];THK=[.035,.0304,.0304,.035]
    for k in range(4):
        for q,r in((idx[k][:,:-1],idx[k][:,1:]),(idx[k][:-1],idx[k][1:])): z=(q>=0)&(r>=0);A.append(q[z]);B.append(r[z]);G.append(np.full(z.sum(),THK[k]/rho))
    for x,y,_,_,d,k in dr:
        if k!='PTH' or not(x0+1<x<x1-1 and y0+1<y<y1-1): continue
        z=(GX-x)**2+(GY-y)**2<(d/2+.05)**2;hub=None
        for k in range(4):
            q=idx[k][z];q=q[q>=0]
            if not len(q): continue
            A.append(np.full(len(q)-1,q[0]));B.append(q[1:]);G.append(np.full(len(q)-1,1e6))
            if hub is not None: A.append([hub]);B.append([q[0]]);G.append([math.pi*d*.02/rho/([.21,1.065,.21][k-1])])
            hub=q[0]
    A=np.concatenate(A).astype(int);B=np.concatenate(B).astype(int);G=np.concatenate(G);W=sp.coo_matrix((np.r_[G,G],(np.r_[A,B],np.r_[B,A])),shape=(m,m)).tocsr()
    nc,lab=sp.csgraph.connected_components(W,False)
    L=(sp.diags(np.asarray(W.sum(1)).ravel())-W).tocsr();I=np.zeros(m)
    def cells(num):
        o=[]
        for x,y in T1[num]:
            z=(GX-x)**2+(GY-y)**2<.45**2;o.append(idx[0][z][idx[0][z]>=0])
        return np.concatenate(o)
    ca,cb=cells(a),cells(bn);assert len(set(lab[ca])|set(lab[cb]))==1,'winding open';I[ca]=1/len(ca);I[cb]=-1/len(cb);keep=np.where(lab==lab[ca[0]])[0];gnd=cb[0];keep=keep[keep!=gnd]
    V=np.zeros(m);V[keep]=sl.spsolve(L[keep][:,keep].tocsc(),I[keep]);R=V[ca].mean()-V[cb].mean()
    # current crossing the window: vertical cut at mid core, above and below the core centre
    j=int((111.0-x0)/h);out=[]
    for half in(Y>-26,Y<-26):
        s=0;per=[]
        for k in range(4):
            q,r=idx[k][:,j],idx[k][:,j+1];z=(q>=0)&(r>=0)&half;c=((V[q[z]]-V[r[z]])*THK[k]/rho).sum();per.append(round(float(c),2));s+=c
        out.append((round(float(s),2),per))
    return R,out
for nm,a,c in(('primary','1','2'),('secondary','3','4')):
    R,o=wind(a,c);print(f'{nm}: {abs(o[0][0]):.2f} turns through one window, {abs(o[1][0]):.2f} through the other, per layer {o[0][1]}, {R*1e3:.0f} mOhm at 25 C with 35 um outer and 30 um inner copper')
