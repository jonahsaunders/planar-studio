"""Check actual stroke envelopes against all drawn pour polygons before clearance pullback.
Run with KiCad 10 Python. Drawings in net-tie footprints have no KiCad net assignment.
"""
import pcbnew as k
import math,collections,json,csv,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
mm=k.ToMM
def xy(v):return tuple(round(a,6) for a in mm(v))
def sub(a,b):return a[0]-b[0],a[1]-b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def gap(p,a,b):
    x,y=sub(p,a);u,v=sub(b,a)
    t=max(0,min(1,(x*u+y*v)/(u*u+v*v or 1)))
    return math.hypot(x-t*u,y-t*v)
def sep(a,b,c,d):
    ab,cd,ac=sub(b,a),sub(d,c),sub(c,a)
    den=cross(ab,cd)
    if den and 0<=cross(ac,cd)/den<=1 and 0<=cross(ac,ab)/den<=1:return 0.
    return min(gap(a,c,d),gap(b,c,d),gap(c,a,b),gap(d,a,b))
def seg(o):return xy(o.GetStart()),xy(o.GetEnd()),mm(o.GetWidth())/2
def delta(s,t):
    a,b,r=s;c,d,u=t
    return sep(a,b,c,d)-r-u
def box(s):
    (x,y),(u,v),r=s
    return min(x,u)-r,min(y,v)-r,max(x,u)+r,max(y,v)+r
def near(i,j,d=0):
    return i[0]<=j[2]+d and i[1]<=j[3]+d and i[2]>=j[0]-d and i[3]>=j[1]-d
def zones(b):
    for z in b.Zones():
        if z.GetIsRuleArea():continue
        poly=z.Outline()
        assert poly.OutlineCount()==1 and poly.HoleCount(0)==0
        pts=[xy(p) for p in poly.Outline(0).CPoints()]
        edges=list(zip(pts,pts[1:]+pts[:1]))
        bb=z.GetBoundingBox()
        yield z,(*xy(bb.GetOrigin()),*xy(bb.GetEnd())),edges
def dist(s,z,edges):
    a,b,r=s
    if z.Outline().Contains(k.VECTOR2I(*[round(t*1e6) for t in a])):return -r
    return min(sep(a,b,c,d) for c,d in edges)-r
layers=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu]
def review(rev,rows):
    p=ROOT/('PlasmaBridge_'+rev+'.kicad_pcb')
    b=k.LoadBoard(str(p))
    zs=list(zones(b))
    count=collections.Counter();bad=collections.Counter();tight=collections.Counter()
    others=[]
    for t in b.GetTracks():
        if isinstance(t,k.PCB_VIA):continue
        assert not isinstance(t,k.PCB_ARC)
        others.append((t,t.GetNetname(),'track'))
    for f in b.GetFootprints():
        for t in f.GraphicalItems():
            if t.GetLayer() in layers:
                assert t.GetShape()==k.SHAPE_T_SEGMENT
                others.append((t,f.GetReference(),'winding'))
    for t,n,kind in others:
        l=t.GetLayer();layer=b.GetLayerName(l);s=seg(t);bb=box(s)
        count[kind]+=1
        hit=False
        for z,zb,e in zs:
            if not z.IsOnLayer(l) or z.GetNetname()==n or not near(bb,zb,mm(z.GetLocalClearance())):continue
            v=dist(s,z,e)
            if v<mm(z.GetLocalClearance())-1.e-6:tight[layer+' '+kind]+=1
            if v<-1.e-6:
                rows.append([rev,layer,kind,n,*s[0],*s[1],2*s[2],z.GetNetname()])
                hit=True
        if hit:bad[layer+' '+kind]+=1
    return dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),pours=len(zs),segments=count,intersecting_segments=bad,within_local_clearance_pairs=tight)
if __name__=='__main__':
    rows=[]
    d={r:review(r,rows) for r in ('R2',)}
    with (ROOT/'review/plane-intersections.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('Board Layer Type Source X1 Y1 X2 Y2 Width Zone'.split());w.writerows(rows)
    print(d)
    (ROOT/'review/planecheck.json').write_text(json.dumps(d,indent=2)+'\n')
    assert not d['R2']['intersecting_segments']
