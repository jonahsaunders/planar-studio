"""Every piece of copper on the filled board as shapes: pads, tracks, vias, zones and the T1 windings."""
import math,re,os
T=os.path.dirname(os.path.abspath(__file__))
from sx import parse,find,one
import board
from shapely.geometry import Point,Polygon,LineString,box
from shapely.affinity import rotate,translate
from shapely.ops import unary_union
CU=['F.Cu','In1.Cu','In2.Cu','B.Cu'];INV=board.INV
def load(f=T+'/../PlasmaBridge_AC120.kicad_pcb'):
    d=parse(open(f).read());num=lambda e:[float(x) for x in e[1:3]]
    cu=[];pads=[];vias=[];holes=[];mask=[]   # cu: (layer idx, net, geom, kind, ref)
    nn=lambda n:INV.get(str(n),str(n))
    for fp in find(d,'footprint'):
        ref=[p[2] for p in find(fp,'property') if p[1]=='Reference'][0];a=[float(x) for x in one(fp,'at')[1:]];x0,y0=a[:2];r0=a[2] if len(a)>2 else 0
        for p in find(fp,'pad'):
            L=[str(q) for q in one(p,'layers')[1:]];n=one(p,'net');at=[float(x) for x in one(p,'at')[1:]];x,y=board.rot(at[0],at[1],r0);sx,sy=[float(q) for q in one(p,'size')[1:]];pa=at[2] if len(at)>2 else 0
            if p[3]=='circle': g=Point(0,0).buffer(sx/2,32)
            elif p[3]=='oval':
                r=min(sx,sy)/2;g=LineString([(-(sx/2-r),-(sy/2-r)),((sx/2-r),(sy/2-r))]).buffer(r,32) if sx!=sy else Point(0,0).buffer(r,32)
            else: g=box(-sx/2,-sy/2,sx/2,sy/2)
            g=translate(rotate(g,-pa,origin=(0,0)),x0+x,y0+y)
            dr=one(p,'drill');dd=None
            if dr:
                q=[float(v) for v in dr[1:] if not isinstance(v,list) and re.match(r'[\d.]+$',str(v))];dd=q
            net=nn(n[1]) if n else 'nc:'+ref+'.'+str(p[1])
            if p[2]=='np_thru_hole': holes.append((ref,x0+x,y0+y,dd));continue
            ls=[i for i,l in enumerate(CU) if l in L or '*.Cu' in L]
            if not ls: continue
            pads.append((ref,str(p[1]),net,ls,g,dd,x0+x,y0+y,-pa))
            for i in ls: cu.append((i,net,g,'pad',ref))
        if ref=='T1':
            for s in find(fp,'fp_line'):
                l=str(one(s,'layer')[1])
                if l in CU:
                    q=[board.rot(*num(one(s,k)),r0) for k in('start','end')];w=float(one(one(s,'stroke'),'width')[1])
                    cu.append((CU.index(l),'T1P' if (float(one(s,'start')[2])<-34 or (l in('F.Cu','In1.Cu') and float(one(s,'start')[2])<34)) else 'T1S',LineString([(x0+u[0],y0+u[1]) for u in q]).buffer(w/2),'t1',ref))
    for s in find(d,'segment'): cu.append((CU.index(str(one(s,'layer')[1])),nn(one(s,'net')[1]),LineString([num(one(s,'start')),num(one(s,'end'))]).buffer(float(one(s,'width')[1])/2),'trk',''))
    for v in find(d,'via'):
        x,y=num(one(v,'at'));dz=float(one(v,'size')[1]);dr=float(one(v,'drill')[1]);n=nn(one(v,'net')[1]);vias.append((n,x,y,dz,dr))
        for i in range(4): cu.append((i,n,Point(x,y).buffer(dz/2,16),'via',''))
    for z in find(d,'zone'):
        for fl in find(z,'filled_polygon'): cu.append((CU.index(str(one(fl,'layer')[1])),nn(one(z,'net')[1]),Polygon([num(q) for q in find(one(fl,'pts'),'xy')]).buffer(0),'zone',''))
    edge=[]
    for t in('gr_line','gr_arc'):
        for s in find(d,t):
            if str(one(s,'layer')[1])=='Edge.Cuts':
                P=[num(one(s,k)) for k in('start','mid','end') if one(s,k)];edge.append(P)
    for fp in find(d,'footprint'):
        a=[float(x) for x in one(fp,'at')[1:]];r0=a[2] if len(a)>2 else 0
        for t in('fp_line','fp_arc'):
            for s in find(fp,t):
                if str(one(s,'layer')[1])=='Edge.Cuts': edge.append([[a[0]+u,a[1]+w] for u,w in(board.rot(*num(one(s,k)),r0) for k in('start','mid','end') if one(s,k))])
    return dict(cu=cu,pads=pads,vias=vias,holes=holes,edge=edge)
