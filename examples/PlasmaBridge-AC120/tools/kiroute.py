#!/usr/bin/env python3
"""Routes the signal nets with KiStack Backplane's own router (SketchRoute, KiCad's collision rules) over KiCad IPC.
Tracks go on F.Cu and B.Cu only; In1 and In2 stay whole. Hand-laid copper comes from pcb.py. The result goes to routes.json."""
import json,math,os,subprocess,sys,tempfile,time,shutil
import pynng
from google.protobuf import descriptor_pb2,descriptor_pool,message_factory
from shapely.geometry import Point,Polygon,LineString,box
from shapely.affinity import rotate
from shapely.ops import unary_union
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE);N='PlasmaBridge_AC120'
KB=os.environ['KB']
OUT={'seg':[],'via':[]}
def stage(path): json.dump(OUT,open(HERE+'/routes.json','w'));subprocess.run([sys.executable,HERE+'/pcb.py','--stage',path],check=True,cwd=HERE)
t=tempfile.mkdtemp();pcbf=f'{t}/{N}.kicad_pcb';stage(pcbf)
_a=sys.argv;sys.argv=[_a[0],'--bare'];import pcb;sys.argv=_a
from sx import parse,dump,find,one,Q
import parts
from proj import cls
INV,IN,DOM=pcb.INV,pcb.IN,pcb.DOM
SEC,PRI=Polygon(DOM['SEC']),Polygon(DOM['PRI']);PLANE={'SGND':SEC,'PGND':PRI}
HOLES=unary_union([Point(*pcb.PL[f'H{k}'][:2]).buffer(6.4) for k in(1,2,3,4)])
GAP={'MAINS':2.55,'EARTH':2.55,'PRI_170V':.45,'HIGH_SIDE':.45,'SEC_600V':1.35,'OUTPUT':.45}
gap=lambda n,m:max(GAP.get(cls(INV.get(n,n)),.22),GAP.get(cls(INV.get(m,m)),.22))
WID={'+12V_P':0.5,'+12V':0.6,'+12V_SAFE':0.5,'+5V':0.4,'VREF':0.3,'+120V_OUT':0.5,'BUS_LED':0.4}
def padpoly(p):
    if p['shape']=='circle': return Point(p['x'],p['y']).buffer(p['sx']/2)
    return rotate(box(p['x']-p['sx']/2,p['y']-p['sy']/2,p['x']+p['sx']/2,p['y']+p['sy']/2),-p['a'],origin=(p['x'],p['y']))
def shapes(s):
    o=[]
    for p in pcb.b.pads: o.append((padpoly(p),p['net'],True if p['kind']!='smd' else 'F.Cu','pad'))
    for i in s:
        if i[0]=='segment':
            a,q=one(i,'start')[1:3],one(i,'end')[1:3];o.append((LineString([list(map(float,a)),list(map(float,q))]).buffer(float(one(i,'width')[1])/2),str(one(i,'net')[1]),str(one(i,'layer')[1]),'seg'))
        if i[0]=='via': a=one(i,'at');o.append((Point(float(a[1]),float(a[2])).buffer(float(one(i,'size')[1])/2),str(one(i,'net')[1]),True,'via'))
    return o
S=shapes(parse(open(pcbf).read()))
# ---- power shapes as they will fill: cut back from everything on another net
SHAPE=[]
for n,l,p in pcb.POUR:
    n=IN[n];g=Polygon(p).buffer(0)
    for q,m,k,_ in S:
        if m!=n and k in(True,l) and q.distance(g)<3: g=g.difference(q.buffer(gap(n,m or '')))
    for m,l2,p2 in pcb.POUR:
        if IN[m]!=n and l2==l: pass
    SHAPE.append((n,l,g))
# ---- a via beside every ground pad
miss=[];body={}
for p in pcb.b.pads: body.setdefault(p['ref'],[]).append((p['x'],p['y']))
pads=[p for p in pcb.b.pads if INV.get(p['net']) in PLANE and p['kind']=='smd' and PLANE[INV[p['net']]].contains(Point(p['x'],p['y'])) and p['ref'][0]!='Q' and p['ref']!='R23' ]
for p in sorted(pads,key=lambda p:(p['ref'][0]!='U',p['ref'],p['num'])):
    net=p['net'];me=padpoly(p);dom=PLANE[INV[net]]
    if any(n==net and k=='via' and g.distance(me)<.02 for g,n,l,k in S): continue
    cx=sum(x for x,_ in body[p['ref']])/len(body[p['ref']]);cy=sum(y for _,y in body[p['ref']])/len(body[p['ref']])
    best=None;w=min(.4,p['sx'],p['sy']);near=[q for q in S if q[0].distance(me)<7];pw=[(n,l,g) for n,l,g in SHAPE if g.distance(me)<7]
    for r in [x*.1 for x in range(5,34)]:
        for a in range(0,360,15):
            x,y=round(p['x']+r*math.cos(math.radians(a)),2),round(p['y']+r*math.sin(math.radians(a)),2);c=Point(x,y);v=c.buffer(.3)
            if v.distance(me)<.1 or not dom.buffer(-.45).contains(c) or HOLES.contains(c): continue
            tk=LineString([(p['x'],p['y']),(x,y)]).buffer(w/2)
            if any(n!=net and (g.distance(v)<gap(net,n or '') or (l in(True,'F.Cu') and g.distance(tk)<gap(net,n or ''))) for g,n,l,k in near): continue
            if any(n==net and ((k=='via' and g.distance(v)<.25) or (k=='pad' and g.distance(v)<.1 and not g.equals(me))) for g,n,l,k in near): continue
            if any(n!=net and (g.distance(v)<.6 or (l=='F.Cu' and g.distance(tk)<.5)) for n,l,g in pw): continue
            out=((x-p['x'])*(p['x']-cx)+(y-p['y'])*(p['y']-cy))/(r*(math.hypot(p['x']-cx,p['y']-cy) or 1));sc=r-.35*out+(0 if a%90==0 else .12 if a%45==0 else .4)
            if best is None or sc<best[0]: best=(sc,x,y,tk,v)
    if not best: miss.append((p['ref'],p['num'],INV[net]));continue
    _,x,y,tk,v=best;OUT['seg'].append([net,'F.Cu',round(w,3),[p['x'],p['y']],[x,y]]);OUT['via'].append([net,x,y,.6,.3]);S+=[(tk,net,'F.Cu','seg'),(v,net,True,'via')]
print(len(OUT['via']),'ground vias; no site for',miss)
stage(pcbf)
# ---- staging board: pours drawn as hatched tracks so the router treats them as copper; nothing may leave its side of the barrier
s=parse(open(pcbf).read());s[:]=[i for i in s if not(isinstance(i,list) and i[0]=='zone')];kid=0
def keep(layers,poly,vias=False):
    r=pcb.Board();r.items=[];r.n=5000+len(s);r.keep(layers,[(x,y) for x,y in list(poly.exterior.coords)[:-1]],name='route');k=r.items[0]
    one(one(k,'keepout'),'vias')[1]='allowed' if vias else 'not_allowed';s.append(k)
W,H=pcb.W,pcb.H;ALL=['F.Cu','In1.Cu','In2.Cu','B.Cu']
keep(['In1.Cu','In2.Cu'],box(-1,-1,W+1,H+1),True)
def split(g):
    for q in getattr(g,'geoms',[g]):
        if q.geom_type!='Polygon' or q.area<1e-3: continue
        if q.interiors:
            x0,y0,x1,y1=q.bounds;c=Polygon(q.interiors[0]).centroid;split(q.intersection(box(x0-1,y0-1,c.x,y1+1)));split(q.intersection(box(c.x,y0-1,x1+1,y1+1)))
        else: keep(ALL,q)
split(box(-1,-1,W+1,H+1).difference(PRI.union(SEC).difference(HOLES)))
for n,l,g in SHAPE:
    g=g.buffer(-.3)
    if g.is_empty: continue
    x0,y0,x1,y1=g.bounds;y=y0+.02
    while y<=y1+1e-6:
        h=g.intersection(LineString([(x0-1,y),(x1+1,y)]))
        for q in getattr(h,'geoms',[h]):
            if q.geom_type=='LineString' and q.length>.05: r=pcb.Board();r.items=[];r.n=90000+len(s);r.seg(n,l,.6,*[tuple(c) for c in q.coords]);s+=r.items
        y+=.5
open(pcbf,'w').write(dump(s)+'\n')
for f in os.listdir(ROOT):
    if f.endswith(('.kicad_pro','.kicad_dru')): shutil.copy(f'{ROOT}/{f}',t)
# ---- KiCad IPC
fs=descriptor_pb2.FileDescriptorSet();fs.ParseFromString(open(KB+'/share/backplane/api.desc','rb').read())
pool=descriptor_pool.DescriptorPool();todo=list(fs.file);have=set()
while todo:
    n=len(todo)
    for f in list(todo):
        if all(d in have for d in f.dependency): pool.Add(f);have.add(f.name);todo.remove(f)
    if len(todo)==n: raise SystemExit('descriptor order '+str([f.name for f in todo][:4]))
M=lambda n:message_factory.GetMessageClass(pool.FindMessageTypeByName(n))
E=lambda n,v:pool.FindEnumTypeByName(n).values_by_name[v].number
from google.protobuf import any_pb2
class Ipc:
    def __init__(k):
        k.sock=t+'/api.sock';e=dict(os.environ)
        for v,d in(('HOME','home'),('XDG_CONFIG_HOME','cfg'),('XDG_CACHE_HOME','cache'),('XDG_DATA_HOME','data')): os.makedirs(f'{t}/{d}',exist_ok=True);e[v]=f'{t}/{d}'
        k.p=subprocess.Popen(['kicad-cli','api-server','--socket',k.sock],env=e,stdout=open(t+'/log','w'),stderr=subprocess.STDOUT)
        for _ in range(600):
            if os.path.exists(k.sock): break
            time.sleep(.1)
        k.c=pynng.Req0(dial='ipc://'+k.sock,block_on_dial=True,send_timeout=600000,recv_timeout=600000);k.tok=''
    def req(k,cmd,ty=None):
        r=M('kiapi.common.ApiRequest')();r.header.client_name='plasmabridge.ac120.route';r.header.kicad_token=k.tok
        r.message.type_url='type.googleapis.com/'+cmd.DESCRIPTOR.full_name;r.message.value=cmd.SerializeToString()
        k.c.send(r.SerializeToString());a=M('kiapi.common.ApiResponse').FromString(k.c.recv());k.tok=a.header.kicad_token
        if a.status.status!=1: raise RuntimeError(cmd.DESCRIPTOR.name+': '+str(a.status))
        return M(ty).FromString(a.message.value) if ty else None
k=Ipc()
try:
    doc=k.req(M('kiapi.common.commands.OpenDocument')(type=E('kiapi.common.types.DocumentType','DOCTYPE_PCB'),path=pcbf),'kiapi.common.commands.OpenDocumentResponse').document
    def ids():
        o={}
        for kind,msg in(('KOT_PCB_PAD','Pad'),('KOT_PCB_TRACE','Track'),('KOT_PCB_VIA','Via')):
            g=M('kiapi.common.commands.GetItems')();g.header.document.CopyFrom(doc);g.types.append(E('kiapi.common.types.KiCadObjectType',kind))
            for a in k.req(g,'kiapi.common.commands.GetItemsResponse').items:
                it=M('kiapi.board.types.'+msg).FromString(a.value);o.setdefault(it.net.name,[]).append(it.id)
        return o
    SKIP={'SGND','PGND','+170V','LX1','LX2','XF_P1','L_IN','L_F','N_IN','L_R','PE','XD1','SEC_A','SEC_B','RECT_P','SNUB','VCLAMP','VCL_M','AOUT','BOUT'}|{f'{a}{q}' for a in('OH','OL','GH','GL','BST','BR') for q in(1,2)}
    I=ids();todo=[]
    for n,ps in parts.NET.items():
        P=[p for p in pcb.b.pads if p['net']==IN[n]]
        if n in SKIP or len(P)<2: continue
        xs=[p['x'] for p in P];ys=[p['y'] for p in P];todo.append((max(xs)-min(xs)+max(ys)-min(ys),n))
    pri={'CS_P':-4,'CS_RAW':-3,'SH_P':-4,'SH_N':-4,'CT_A':-3,'CT_B':-3,'CT_OSC':-4,'RT_OSC':-4,'PWM_A':-2,'PWM_B':-2,'VFB':-1,'CV_N':-1,'OV_REF':-1};only=sys.argv[1:]
    todo.sort(key=lambda q:(pri.get(q[1],0),q[0]));log={}
    for L,n in todo:
        r=M('kiapi.backplane.SketchRoute')();r.board.CopyFrom(doc)
        for i in I.get(IN[n],[]): r.items.add().CopyFrom(i)
        r.track_width.value_nm=int(WID.get(n,.25)*1e6);r.min_track_width.value_nm=200000;r.time_limit_ms=20000
        a=k.req(r,'kiapi.backplane.SketchRouteResponse')
        if a.connections: print(f'{n:10s} {a.routed}/{a.connections} vias {a.vias} length {a.length_nm/1e6:.1f} span {L:.1f}',*(f.reason for f in a.failures))
        log[n]=(a.routed,a.connections,a.vias,round(a.length_nm/1e6,1))
    k.req(M('kiapi.common.commands.SaveDocument')(document=doc))
finally:
    k.c.close();k.p.terminate();k.p.wait(20)
print('routed',sum(v[0] for v in log.values()),'of',sum(v[1] for v in log.values()),'vias',sum(v[2] for v in log.values()),'length',round(sum(v[3] for v in log.values())))
key=lambda i:(i[0],str(one(i,'net')[1]) if one(i,'net') else '',*(tuple(round(float(v),3) for v in one(i,f)[1:3]) for f in('start','end','at') if one(i,f)),str(one(i,'layer')[1]) if one(i,'layer') else '')
old={key(i) for i in s if isinstance(i,list) and i[0] in('segment','via')}
for i in parse(open(pcbf).read()):
    if isinstance(i,list) and i[0] in('segment','via') and key(i) not in old:
        f=lambda k:[float(v) for v in one(i,k)[1:3]]
        if i[0]=='segment': OUT['seg'].append([str(one(i,'net')[1]),str(one(i,'layer')[1]),float(one(i,'width')[1]),f('start'),f('end')])
        else: OUT['via'].append([str(one(i,'net')[1]),*f('at'),.6,.3])
json.dump(OUT,open(HERE+'/routes.json','w'));print(len(OUT['seg']),'segments',len(OUT['via']),'vias');shutil.rmtree(t)
