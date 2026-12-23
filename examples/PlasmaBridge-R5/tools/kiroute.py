#!/usr/bin/env python3
"""Routes the low-voltage nets with KiStack Backplane's own router (SketchRoute, KiCad's collision rules) over KiCad IPC.
Tracks are allowed on F.Cu and In2.Cu only, inside the control and link areas. Hand-laid tracks come from digital.py,
control.py and gate.py. The result goes to routes.json."""
import json,math,os,subprocess,sys,tempfile,time,shutil,random
import pynng
from google.protobuf import descriptor_pb2,descriptor_pool,message_factory
from shapely.geometry import Point,Polygon,LineString,box
from shapely.affinity import rotate
from shapely.strtree import STRtree
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE);N='PlasmaBridge_R5'
KB=os.environ['KB']
OUT={'seg':[],'via':[]}
def stage(path): json.dump(OUT,open(HERE+'/routes.json','w'));subprocess.run([sys.executable,HERE+'/pcb.py','--stage',path],check=True,cwd=HERE)
t=tempfile.mkdtemp();pcbf=f'{t}/{N}.kicad_pcb';stage(pcbf)
_a=sys.argv;sys.argv=[_a[0],'--bare'];import pcb;sys.argv=_a
from sx import parse,dump,find,one,Q
import parts
INV,IN,DOM=pcb.INV,pcb.IN,pcb.DOM
SEC,ISO,PRI=(Polygon(DOM[k]) for k in('SEC','ISO','PRI'))
POW=[(l,IN.get(n,n),Polygon(p)) for n,l,p in pcb.POUR if l!='F.Cu']      # power copper that a ground via must not cut
WID={'+12V':0.6,'+12V_SAFE':0.5,'+5V':0.6,'VSYS':0.6,'+5V_ISO':0.4,'FAN_N':0.5,'K_DRV':0.4}
# ---- a via beside every ground and 3.3 V pad
def padpoly(p):
    if p['shape']=='circle': return Point(p['x'],p['y']).buffer(p['sx']/2)
    return rotate(box(p['x']-p['sx']/2,p['y']-p['sy']/2,p['x']+p['sx']/2,p['y']+p['sy']/2),-p['a'],origin=(p['x'],p['y']))
def shapes(s):
    o=[]
    for p in pcb.b.pads:
        if p['ref'] not in skipref: o.append((padpoly(p),p['net'],p['kind']!='smd','pad'))
    for i in s:
        if i[0]=='segment':
            a,q=one(i,'start')[1:3],one(i,'end')[1:3];o.append((LineString([list(map(float,a)),list(map(float,q))]).buffer(float(one(i,'width')[1])/2),str(one(i,'net')[1]),str(one(i,'layer')[1]),'seg'))
        if i[0]=='via': a=one(i,'at');o.append((Point(float(a[1]),float(a[2])).buffer(float(one(i,'size')[1])/2),str(one(i,'net')[1]),True,'via'))
    return o
skipref=set()
S=shapes(parse(open(pcbf).read()))
PLANE={'SGND':SEC,'+3V3':SEC,'GND_ISO':ISO,'PGND':PRI}
pads=[p for p in pcb.b.pads if INV.get(p['net']) in PLANE and p['kind']=='smd' and PLANE[INV[p['net']]].buffer(.3).contains(Point(p['x'],p['y'])) and p['ref']!='J8' and not(p['ref']=='U6' and p['num'] in('57','19'))]
viapads=[];miss=[]
body={}
for p in pcb.b.pads: body.setdefault(p['ref'],[]).append((p['x'],p['y']))
def joined(p,q): return False
for p in sorted(pads,key=lambda p:(p['ref'][0]!='U',p['ref'],p['num'])):
    net=p['net'];me=padpoly(p);dom=PLANE[INV[net]]
    # already on a via through its own tracks
    grp=[me];ch=True
    own=[(g,l,k) for g,n,l,k in S if n==net and k!='pad' and (l is True or l=='F.Cu')]
    hit=False
    reach=me
    for _ in range(6):
        new=[g for g,l,k in own if g.intersects(reach)]
        if any(k=='via' and g.intersects(reach) for g,l,k in own): hit=True;break
        u=me
        for g in new: u=u.union(g)
        if u.equals(reach): break
        reach=u
    if hit: continue
    if p['ref']=='U6': continue                  # reaches the plane at its capacitor
    cx=sum(x for x,_ in body[p['ref']])/len(body[p['ref']]);cy=sum(y for _,y in body[p['ref']])/len(body[p['ref']])
    best=None;w=min(.4,p['sx'],p['sy']);g0=.42 if INV[net]=='PGND' else .22
    near=[(g,n,l,k) for g,n,l,k in S if g.distance(Point(p['x'],p['y']))<5]
    for r in [x*.1 for x in range(5,34)]:
        for a in range(0,360,15):
            x,y=p['x']+r*math.cos(math.radians(a)),p['y']+r*math.sin(math.radians(a));x,y=round(x,2),round(y,2);c=Point(x,y);v=c.buffer(.3)
            if v.distance(me)<.1 or not dom.buffer(-.45).contains(c): continue
            tr=LineString([(p['x'],p['y']),(x,y)]).buffer(w/2)
            if any((n!=net and (g.distance(v)<g0 or (l in(True,False,'F.Cu') and g.distance(tr)<g0))) or (n==net and k=='via' and g.distance(v)<.25) or (n==net and k=='pad' and g is not me and not g.equals(me) and l is False and g.distance(v)<.1) for g,n,l,k in near): continue
            if INV[net]=='PGND' and any(q.distance(v)<.5 for l,m,q in POW if m!=net): continue
            out=((x-p['x'])*(p['x']-cx)+(y-p['y'])*(p['y']-cy))/(r*(math.hypot(p['x']-cx,p['y']-cy) or 1))
            sc=r-.35*out+(0 if a%90==0 else .12 if a%45==0 else .4)
            if best is None or sc<best[0]: best=(sc,x,y,tr,v)
    if not best: miss.append((p['ref'],p['num'],INV[net]));continue
    _,x,y,tr,v=best;OUT['seg'].append([net,'F.Cu',round(w,3),[p['x'],p['y']],[x,y]]);OUT['via'].append([net,x,y,.6,.3]);S+=[(tr,net,'F.Cu','seg'),(v,net,True,'via')]
print(len(OUT['via']),'plane vias; no site for',miss)
stage(pcbf)
# ---- staging board: no pours, tracks only on F.Cu and In2.Cu inside the two areas
s=parse(open(pcbf).read());s[:]=[i for i in s if not(isinstance(i,list) and i[0]=='zone')]
def keep(layers,poly):
    r=pcb.Board();r.items=[];r.keep(layers,[(x,y) for x,y in list(poly.exterior.coords)[:-1]],name='route');k=r.items[0]
    one(one(k,'keepout') if one(k,'keepout') else k,'vias')[1]='allowed' if len(layers)<6 else 'not_allowed';s.append(k)
W,H=pcb.W,pcb.H;ALL=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']
keep(['In1.Cu','In3.Cu','In4.Cu','B.Cu'],box(-1,-1,W+1,H+1))
rest=box(-1,-1,W+1,H+1).difference(SEC.union(ISO))
def split(g,d=0):
    if g.is_empty: return
    for q in getattr(g,'geoms',[g]):
        if q.geom_type!='Polygon' or q.area<1e-3: continue
        if q.interiors:
            x0,y0,x1,y1=q.bounds;c=Polygon(q.interiors[0]).centroid
            split(q.intersection(box(x0-1,y0-1,c.x,y1+1)));split(q.intersection(box(c.x,y0-1,x1+1,y1+1)))
        else: keep(ALL,q)
split(rest)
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
        r=M('kiapi.common.ApiRequest')();r.header.client_name='plasmabridge.route';r.header.kicad_token=k.tok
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
    PRIM={'+12V_DRV'}|{f'{a}{k}' for a in('GH','GL','OH','OL','BST','BR','LX') for k in(1,2)}
    I=ids();todo=[]
    for n,ps in parts.NET.items():
        if n in PLANE or n in PRIM or n in('+120V','PGND','IN_P','VFUSE','XF_P1','OUT_RTN','SH_P','SH_N'): continue
        P=[p for p in pcb.b.pads if p['net']==IN[n] and (SEC.buffer(.3).contains(Point(p['x'],p['y'])) or ISO.buffer(.3).contains(Point(p['x'],p['y'])))]
        if len(P)<2 and n not in('IMON','VX_SENSE','HV_SENSE'): continue
        xs=[p['x'] for p in P];ys=[p['y'] for p in P];todo.append((max(xs)-min(xs)+max(ys)-min(ys),n))
    pri={'CT_A':-3,'CT_B':-3,'CS_RAW':-2,'+5V':-1}
    todo.sort(key=lambda q:(pri.get(q[1],0),q[0]));log={}
    IT2=E('kiapi.board.types.BoardLayer','BL_In2_Cu');FT=E('kiapi.board.types.BoardLayer','BL_F_Cu')
    # guides: (net, layer, points) drawn where a bus should run; the router follows them under its own rules
    from guides import G
    for L,n in todo:
        r=M('kiapi.backplane.SketchRoute')();r.board.CopyFrom(doc)
        for i in I.get(IN[n],[]): r.items.add().CopyFrom(i)
        r.track_width.value_nm=int(WID.get(n,.25)*1e6);r.min_track_width.value_nm=200000;r.time_limit_ms=20000
        if n in G:
            for x,y in G[n]:
                q=r.guide.nodes.add();q.point.x_nm=int(x*1e6);q.point.y_nm=int(y*1e6)
        a=k.req(r,'kiapi.backplane.SketchRouteResponse')
        if a.connections: print(f'{n:12s} {a.routed}/{a.connections} vias {a.vias} length {a.length_nm/1e6:.1f} straight {L:.1f}',*(f.reason for f in a.failures))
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
