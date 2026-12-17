"""S4 candidate. Run from a clean checkout with KiCad 10 Python. Generates the S4 source only."""
from pathlib import Path
import csv, json, uuid, re, hashlib, math, shutil
import pcbnew as k
from aux import parts, make_sheet, rules, ID, local_lib

root=Path(__file__).resolve().parents[1]
src=root.parent/'PA300ONE-S2'
old=src/'PA300ONE_S2.kicad_pcb'
name='PA300ONE_S4'
W,H=390,370
assert hashlib.sha256(old.read_bytes().replace(b'\r\n',b'\n')).hexdigest()=='c976c038daa5eb8c2273c5df4e5c7ec34fb54141637f61b0092aeafde5760acb'
for d in ('review','simulation','control','magnetics','models','Aux.pretty'):
    (root/d).mkdir(exist_ok=True)
for f in [*src.glob('*.pretty'),*src.glob('*.kicad_sym'),src/'USB4110-envelope.step',*sorted((src/'models').glob('*'))]:
    if f.name.startswith('PS'):continue
    if f.is_dir():shutil.copytree(f,root/f.name,dirs_exist_ok=True)
    else:shutil.copyfile(f,root/f.relative_to(src))
for ext in ['pro','dru']:
    data=(src/('PA300ONE_S2.kicad_'+ext)).read_text(encoding='utf8').replace('PA300ONE_S2',name)
    if ext=='dru':data+=rules
    (root/(name+'.kicad_'+ext)).write_text(data,encoding='utf8')
(root/'.backplane.json').write_text(json.dumps({key:name+'.kicad_'+ext for key,ext in zip(['project','schematic','pcb'],['pro','sch','pcb'])},indent=2)+'\n')
spec=json.loads((src/'additions.json').read_text())
for i in (1,2,3):del spec[f'PS{i}']
for i,r,val,pat,x,y,nets,usd,mpn in parts:
    spec[r]=dict(mpn=mpn,value=val,footprint='Aux:'+pat,nets=[n or f'unconnected-({r}-'+('NTC' if r[0]=='U' else ('PJ','AJ','SJ')[j-7])+f'-Pad{j})' for j,n in enumerate(nets,1)])
(root/'additions.json').write_text(json.dumps(spec,indent=2)+'\n')
local_lib(root,src)
make_sheet(root,src)
out=root/(name+'.kicad_pcb')
shutil.copyfile(old,out)
b=k.LoadBoard(str(out))
b.GetTitleBlock().SetTitle('PA300ONE S4   |   Engineering hold')
b.GetTitleBlock().SetRevision('S4')
mm=k.ToMM
pt=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6))
xy=lambda p:tuple(round(v,6) for v in mm(p))
F,B,I,J=k.F_Cu,k.B_Cu,k.In1_Cu,k.In2_Cu
def net(n):
    v=b.FindNet('/'+n)
    if v is None:
        v=k.NETINFO_ITEM(b,'/'+n)
        b.Add(v)
    return v
def route(n,l,w,*points):
    for a,c in zip(points,points[1:]):
        if a==c:continue
        t=k.PCB_TRACK(b)
        t.SetLayer(l)
        t.SetStart(pt(*a)); t.SetEnd(pt(*c)); t.SetWidth(k.FromMM(w));t.SetNet(net(n))
        b.Add(t)
def via(n,x,y,size=.85,hole=.4):
    v=k.PCB_VIA(b); v.SetPosition(pt(x,y));v.SetWidth(k.FromMM(size));v.SetDrill(k.FromMM(hole))
    v.SetNet(net(n));b.Add(v)
def zone(n,l,pts,priority=8,clear=.27):
    z=k.ZONE(b);z.SetLayer(l);z.SetNet(net(n));z.SetLocalClearance(k.FromMM(clear));z.SetMinThickness(k.FromMM(.25))
    z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetAssignedPriority(priority)
    z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
    poly=k.SHAPE_POLY_SET(); poly.NewOutline()
    for a,c in pts:poly.Append(pt(a,c))
    z.SetOutline(poly);poly.thisown=False
    b.Add(z)
def rect(n,l,x,y,u,v,**kw):
    zone(n,l,[(x,y),(u,y),(u,v),(x,v)],**kw)
def line(l,w,*points):
    for a,c in zip(points,points[1:]):
        d=k.PCB_SHAPE(b);d.SetShape(k.SHAPE_T_SEGMENT);d.SetLayer(l);d.SetWidth(k.FromMM(w))
        d.SetStart(pt(*a));d.SetEnd(pt(*c));b.Add(d)
def note(x,y,s,size=1.25,l=k.F_SilkS):
    d=k.PCB_TEXT(b);d.SetLayer(l);d.SetText(s);d.SetTextSize(pt(size,size));d.SetTextThickness(k.FromMM(max(.16,.16*size)))
    d.SetPosition(pt(x,y));d.SetMirrored(l==k.B_SilkS);b.Add(d)
def put(obj,g):
    x,y=xy(obj.GetPosition())
    if g in ['R','T']:
        obj.Rotate(pt(0,0),k.EDA_ANGLE(-90 if g=='R' else 180,k.DEGREES_T))
    obj.SetPosition(pt(*trans(x,y,g)))
def trans(x,y,g):
    if g=='R':return (415-y,x-271)
    if g=='T':return (455-x,612-y)
    if g=='G':return (x-145,y-6)
    if g=='L':return (x-94,y+107)
    if g=='Q':return (x-63,y-42)
    if g=='C':return (x,y)
    raise ValueError(g)
def group(r):
    i=int(re.search(r'\d+',r)[0])
    if r in 'U201 C202 C203 R205 R206'.split():return 'C'
    if r in 'C211 C212 D204 D205'.split():return 'G'
    if i>=200:
        return 'Q' if r in 'U202 U203 U204 C204 C205 C206 C207 R207 R208 D203'.split() else 'T'
    if i>=100:return 'G'
    if r in 'D3 D4 D5 D6 D7 J7'.split():return 'R'
    if r in 'L1 C35 C36 R41 R42 R43 R44 R45 R46 D8 J5 J6'.split():return 'L'
    if r=='T2':return 'T'
    return 'C'
fs={f.GetReference():f for f in b.GetFootprints()}
for r,f in fs.items():
    if r.startswith('PS'):b.Delete(f)
    elif r.startswith('FID'):f.SetPosition(pt(*[(18,14),(W-18,14),(18,H-14)][int(r[-1])-1]))
    elif r.startswith('H'):
        i=int(r[1:])-1
        f.SetPosition(pt([9,133,257,W-9][i%4],8 if i<4 else H-8))
    elif r in ['C51','C52','C53','J9','J10','J11','J12']:continue
    elif group(r)!='C':put(f,group(r))
for d in list(b.GetDrawings()):
    x,y=xy(d.GetPosition())
    if d.GetLayer()==k.Edge_Cuts and 10<x<450 and 15<y<390:
        if x>300:put(d,'T')
        continue
    b.Delete(d)
line(k.Edge_Cuts,.1,(0,6),(6,0),(W-6,0),(W,6),(W,H-6),(W-6,H),(6,H),(0,H-6),(0,6))
for z in [v for v in b.Zones()]:
    x,y=xy(z.GetBoundingBox().GetOrigin())
    if x>=250:
        z.Move(pt(-145,-6))
        if z.GetNetname()=='/H_RET':z.SetAssignedPriority(20)
        if z.GetNetname()=='/H_5V':z.SetLayer(J)
    elif x>42 or z.GetLayer()==B or (z.GetLayer()==F and z.GetAssignedPriority() in (0,1,2,3) and x<10 or x==32 and z.GetLayer()==F):b.Delete(z)
def sector(n,l,x,y,u,v,isvia):
    if n.startswith(('CASE','AUX')):return
    if n in ('SEC_A','SEC_B'):
        if max(x,u)<=281:return 'C'
        if min(x,u)>=300:return 'R'
        return
    if n=='RECT_P':return 'R' if max(x,u)<=383 else None
    if n in ('OUT_P','SEC_GND'):
        if min(y,v)>=160 and max(x,u)<=440:return 'G'
        if min(x,u)>=400 and max(y,v)<=121 and max(x,u)<=470:return 'L'
        if max(x,u)<=395 and max(y,v)<=121:return 'R'
        return
    if n=='P_DIFF':return 'C' if max(y,v)<138 else None
    if n=='FIRE_LINE':return 'T' if min(x,u)>=285 else None
    if n in ('EXT_EN','SOURCE_OK'):
        if max(x,u)<100 and max(y,v)<=140:return 'C'
        if l==F and min(x,u)>=301:return 'G'
        if l==F and max(x,u)<235:return 'Q'
        return
    if n=='P_12V':
        if l==F and min(y,v)>=310:return 'T'
        if l==F and min(y,v)>=190 and max(y,v)<210:return 'G'
        return
    if n=='BIAS':return 'C' if max(y,v)<141 else None
    if n=='VHOT':
        if max(y,v)<=153 and max(x,u)<90 and (min(x,u)<62 or l==J or isvia or y<138):return 'C'
        if min(y,v)>=159 and min(x,u)>270:return 'G'
        if min(y,v)>=263 and max(x,u)<245 and min(x,u)>=223 and min(y,v)>263 and (l==F or min(y,v)>=275.7):return 'Q'
        return
    if n=='PRI_GND':
        if isvia and y==155 and x in (287,290,293):return
        if max(y,v)<138:return 'C'
        if min(x,u)>=255 and max(y,v)<234 and min(y,v)>=153:return 'G'
        if min(x,u)>=210 and max(x,u)<245 and min(y,v)>=270 and max(y,v)<300:return 'Q'
        if min(x,u)>245 and min(y,v)>260:return 'T'
        return
    if min(x,u)>250 and 150<=min(y,v)<245:return 'G'
    if max(y,v)<140:
        if min(x,u)>395:return 'L'
        return 'C'
    if min(y,v)>250:return 'T' if max(x,u)>245 else 'Q'
    raise ValueError((n,l,x,y,u,v))
for t in list(b.GetTracks()):
    start,end=xy(t.GetStart()),xy(t.GetEnd())
    g=sector(t.GetNetname().lstrip('/'),t.GetLayer(),*start,*end,isinstance(t,k.PCB_VIA))
    if not g:b.Delete(t)
    elif g!='C':
        if isinstance(t,k.PCB_VIA):t.SetPosition(pt(*trans(*start,g)))
        else:
            t.SetStart(pt(*trans(*start,g)));t.SetEnd(pt(*trans(*end,g)))
for n in list(b.GetNetInfo().NetsByNetcode().values()):
    if 'unconnected-(PS' in n.GetNetname():b.Delete(n)
# Independent north and south case rails. External plating only on the six marked spans.
edges=[]
for rail,y,sign in [('CASE_N',0,1),('CASE_S',H,-1)]:
    for l in (F,B):
        route(rail,l,1.8,(105,y+1.7*sign),(121,y+1.7*sign))
        route(rail,l,1.8,(W-121,y+1.7*sign),(W-105,y+1.7*sign))
        for x in [9,133,257,W-9]:
            route(rail,l,3.3,(x,y+8*sign),(x,y+3*sign),(x+1 if x==9 else x-1,y+2*sign))
    for x in range(18,W-11,10):via(rail,x,y+1.8*sign)
    for x,u in [(10,105),(121,W-121),(W-105,W-10)]:
        for l in [F,B]:route(rail,l,3.4,(x,y+1.7*sign),(u,y+1.7*sign))
        for l in [k.F_Mask,k.B_Mask]:line(l,3.1,(x,y+1.55*sign),(u,y+1.55*sign))
        line(k.User_1,.42,(x,y),(u,y)); edges.append([rail,H-y,x,u,'ENIG sidewall','HOLD'])
def table(path,header,rows):
    with (root/path).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split('|'));w.writerows(rows)
table('edge-map.csv','Rail|Y mm|X1 mm|X2 mm|Finish|State',edges)
# Secondary exits from T1, orthogonal diode block and two bank terminals.
route('SEC_A',B,2.25,(281,68),(291,68),(291,39),(311,19),(337,19),(347,29))
route('SEC_B',J,2.25,(281,92),(297,76),(297,44),(312,29),(323,29))
route('RECT_P',B,2.6,(355,112),(355,124),(339,140),(322,140),(315,147),(315,167))
route('SEC_GND',F,2.6,(295,122.88),(295,127),(300,132),(376,132),(385,141),(385,218),(376,227),(318.06,227))
route('SEC_GND',I,.7,(267,190),(267,203),(291,227),(318.06,227))
route('OUT_P',B,.7,(289,185),(294,190),(313,190),(336,167),(376,167))
route('OUT_P',F,.7,(293,190.5),(295.5,188),(317,188),(338,167),(361,167))
# Dedicated internal references. No split rails beneath the printed windings.
for t in list(b.GetTracks()):
    n=t.GetNetname().lstrip('/')
    if isinstance(t,k.PCB_VIA):
        if n=='VHOT' and xy(t.GetPosition())==(62.015,153):b.Delete(t)
        continue
    if t.GetLayer()==I and n in ('BIAS','VHOT','EXT_EN') or n=='BIAS' and xy(t.GetEnd())==(78.6,139.5):b.Delete(t);continue
    if n=='SHOT_REQ' and t.GetLayer()==I and xy(t.GetStart())[1]<45.42:b.Delete(t);continue
    if n in ('SHOT_REQ','H_QB','H_SENSE') and t.GetLayer() in (I,J):t.SetLayer(B)
route('SHOT_REQ',B,.18,(28.55,41.8),(29.8,41.8),(30.5,42.5),(30.5,44.79),(29.87,45.42))
# Short dedicated C16 feed. Keep the regulator's switching copper intact.
for z in list(b.Zones()):
    if z.GetNetname()=='/VLOGIC' and xy(z.GetBoundingBox().GetOrigin())==(19.15,42.3):b.Delete(z)
route('VLOGIC',F,.18,(19.16,42.515),(19.275,42.515),(19.39,42.4),(21.3,42.4))
# Compact VBUS landing clear of the C11 and USB returns.
rect("VBUS",F,3.85,28.6,7.22,31.5,priority=2,clear=.18)
from digital import digital
digital(b,route,via,rect,xy)
# Dedicated ground and power regions, with a separate arm reaching the pulse stage.
rect('PRI_GND',I,47.5,25,118,139,priority=15)
rect('PRI_GND',I,47.5,134,207,144.75,priority=16)
rect('PRI_GND',I,80,143,207,151,priority=23)
rect('PRI_GND',I,80,140,103,239,priority=17)
rect('PRI_GND',I,54,192.5,96,213,priority=18)
rect('PRI_GND',I,150,146,167,227,priority=11)
rect('PRI_GND',I,170,151,221,165,priority=12)
rect('PRI_GND',I,100,232,217,263,priority=12)
rect('PRI_GND',I,150,222,216,233,priority=16)
rect('PRI_GND',I,110,262,216,340,priority=17)
rect('PRI_GND',I,215,236,386,255,priority=18)
rect('PRI_GND',I,205,246,218,291,priority=19)
rect('PRI_GND',I,380,249,388,293,priority=19)
rect('PRI_GND',J,81,25,118,144,priority=8)
rect('PRI_GND',J,149,147,167,228,priority=12)
rect('PRI_GND',J,105,232,218,263,priority=12)
zone('PRI_GND',J,[(110,262),(216,262),(216,266),(210,272),(210,288),(216,294),(216,340),(110,340)],priority=11)
rect('PRI_GND',J,150,224,216,233,priority=11)
rect('PRI_GND',J,219,236,386,255,priority=13)
rect('PRI_GND',J,91,139,103,238,priority=9)

rect('VHOT',J,47.5,25,71,143,priority=13)

rect('VHOT',J,208,143,220,163,priority=15)
zone('BIAS',J,[(69,37),(81,37),(81,132),(89,140),(89,150),(83,150),(74,136),(74,41),(69,41)],priority=17)
rect('DGND',J,20,91,39.55,133,priority=12,clear=.2)
rect('H_RET',I,110,155,142,227,priority=21,clear=.28)
rect('H_5V',J,110,155,141,227,priority=22,clear=.28)
# Support the two divided secondary sense inputs up to the resistor pads.
for y in [170,211]:rect('SEC_GND',I,270,y-3,273.6,y+3,priority=26)
rect('PRI_GND',J,74,25,84,36.8,priority=22)
via('PRI_GND',80.5,35.1)
# BIAS reaches both drivers from its own inner copper.

route("VHOT",F,1.05,(70,141),(208,141),(218,151),(218,158))
via("VHOT",70,141)
via("BIAS",86,148,1.15,.55)
route('BIAS',B,1.2,(86,148),(91.5,153.5),(91.5,198),(88.5,201))
via('BIAS',64.9,198,1.15,.55)
route('BIAS',B,1.6,(64.9,198),(85.5,198),(88.5,201))
route('P_DIFF',F,.32,(58.5,137.5),(62,141),(66,141),(69,144),(94,144),(96,146),(96,229),(104,237),(147.05,237))
route('FIRE_LINE',F,.34,(179.9125,237.95),(182,237.95),(182,250),(184,252),(184,276.95),(169.85,291.1),(169.05,291.1))
for t in list(b.GetTracks()):
    if isinstance(t,k.PCB_VIA) and t.GetNetname() in ('/EXT_EN','/SOURCE_OK','/PERMIT'):
        t.SetWidth(k.FromMM(.85));t.SetDrill(k.FromMM(.4))
    if t.GetNetname()=='/PERMIT' and xy(t.GetStart()) in [(83.7,50.6),(83.7,108.6),(83.7,46.6)]:b.Delete(t)
for y in [50.6,108.6]:
    via('PERMIT',83.7,y-1.15,.85,.4)
    route('PERMIT',F,.31,(83.7,y-1.15),(83.7,y))
route('PERMIT',B,.33,(83.7,46.6),(81.3,49.0),(81.3,49.45),(81.3,97.3),(83.7,99.7),(83.7,107.45))
route('PERMIT',B,.33,(81.3,49.45),(83.7,49.45))
rect('PRI_GND',J,71,43,73.9,140,priority=24)
for y in (59,94.3,100,128):via('PRI_GND',73.05,y)
rect('PRI_GND',J,92,139,154,147,priority=25)
for t in list(b.GetTracks()):
    if t.GetNetname()=='/EXT_OK' and t.GetLayer()==B and xy(t.GetStart())[0]<156:b.Delete(t)
route('EXT_OK',B,.32,(156,155),(154,157),(154,161))
via('EXT_OK',154,161)
route('EXT_OK',F,.25,(154,161),(152,163),(152,204.5),(150.81,205.69),(150.81,208.35),(152,209.54))
# Move the PERMIT via to the far side of the enable route.
for t in list(b.GetTracks()):
    if t.GetNetname()=='/PERMIT' and ((66,90) in (xy(t.GetStart()),xy(t.GetEnd())) or xy(t.GetStart())==(74,90)):b.Delete(t)
route('PERMIT',F,.33,(62,90),(70.85,90),(72.85,92))
via('PERMIT',72.85,92,.85,.4)
route('PERMIT',B,.33,(72.85,92),(76,92),(81.3,97.3))
route('EXT_EN',B,.38,(70,36),(67.8,38.2),(67.8,49),(71.65,52.85),(71.65,140),(74.65,143),(146,143),(151.9,148.9),(151.9,162),(154,164.1),(154,206),(156,206))

route('EXT_EN',B,.33,(154,206),(154,223),(154.5,223.5),(154.5,244.55),(156,246.05))
route('SOURCE_OK',B,.34,(156,173),(156,187),(155.4,187.6),(155.4,194),(159.5,198.1),(159.5,246.5),(159,247))
route('VHOT',B,.6,(161.6,233.7),(161.6,231),(165.6,227),(184,227),(184,220))
route('VHOT',B,1.05,(176.6,233.7),(176.6,227))
route('VHOT',B,1.05,(213,221),(229,237),(229,248))
route('P_12V',B,.95,(163.2,298.7),(184,298.7),(219.7,263),(219.7,259),(223.7,255),(350,255),(357,248))
route('P_12V',B,.85,(161.54,192),(163,193.46),(163,207),(168,212),(168,224))
# Input return rail stays on the auxiliary side of the isolation boundary.
for layer in (I,J):
    zone("AUX_RET",layer,[(1.2,152),(14 if layer==J else 1.9,152),(14 if layer==J else 1.9,191),(49,191),(49,235),(11,235),(11,346),(216,346),(216,333),(240,309),(280,309),(280,301),(294 if layer==J else 298.7,301),(294 if layer==J else 298.7,271),(304 if layer==J else 299.3,271),(304 if layer==J else 299.3,301),(314,301),(314,306),(370,306),(370,352),(1.2,352)],priority=26,clear=.36)
via("P_12V",168,224)
via("P_12V",183,232)
route("P_12V",F,.85,(168,224),(175,224),(183,232))
route("P_12V",B,.85,(183,232),(185,234),(185,265),(182,268),(182,298.7))
# Dedicated via fences along the request corridor and the pulse-cell boundary.
fences=[]
for row in list(csv.reader((src/'fences.csv').read_text().splitlines()))[1:]:
    ident,n,x,y,sz,dr=row
    x,y=float(x),410-float(y)
    if ident in ('P6','P7','P8','P9'):continue
    if x>250:x,y=trans(x,y,'G')
    fences.append([ident,n,round(x,4),round(H-y,4),sz,dr])
for ident,x,y0,count in [('P6',94.5,155,28),('P7',99.5,155,28),('P8',209,295,20),('P9',211,295,20)]:
    for i in range(count):
        y=y0+i*2
        via('PRI_GND',x,y)
        fences.append([ident,'PRI_GND',x,H-y,.85,.4])
table('fences.csv','ID|Net|X mm|Y mm|Size mm|Drill mm',fences)
# Canvas. Leave room for the lab to identify a disabled card even in a fixture.
for x,y,s,size in [(53,18,'PA300ONE     /     S4',3.1),(211,17,'01    MAIN    /    PLANAR T1',2.2),
  (336,16,'02    RECTIFIER',2),(342,138,'03    DC BANK',1.7),(226,143,'04    GUARD    /    ISOLATED SENSE',1.8),
  (67,230,'05    T2    /    EXTERNAL SECONDARY',1.5),(166,228,'06    REQUEST',1.55),
  (155,339,'07    PULSE CELL    /    INHIBITED',1.8),(286,239,'08    AUXILIARY    /    THREE PROTECTED BRANCHES',1.8)]:
    note(x,y,s,size)
note(193,147,'PA300ONE    /    S4      +      ENGINEERING HOLD      +      DO NOT ENERGIZE',2.3,k.B_SilkS)
note(111,355,'HOLD     /     NO POWER    +    NO BUILD    +    NO MAINS    /    J7   R31-34   R201   R211 OPEN',1.45)
for r in 'J1 J2 J3 J4 J5 J6 J7 J8 J9 J10 J11 J12 J101 J102 J103 J104 J105 J106 J107 J108 J109 J110 J111 J112 J113 J114 J115 J116 J117 J118 J120 J121 J122 J201 J202'.split():
    fs[r].Reference().SetVisible(False)
# Tee guard feedback off the lead-ins to avoid duplicate excursions over their clearances.
for t in list(b.GetTracks()):
    if t.GetLayer()!=F or isinstance(t,k.PCB_VIA):continue
    a,c=xy(t.GetStart()),xy(t.GetEnd())
    if t.GetNetname()=='/SOURCE_OK' and (156,177.9125) in [a,c]:
        b.Delete(t)
    elif t.GetNetname()=='/EXT_EN' and (156,206) in (a,c):b.Delete(t)
route("EXT_EN",F,.32,(158,204),(156,206))
route("SOURCE_OK",F,.32,(158,171),(158.0875,171.0875),(158.0875,180))
for layer in (I,J):rect("PRI_GND",layer,85,208,106,247,priority=13)
# Connector legend and top-level assembly regions.
for x,y,label in [(132,21,'J1  +'),(133,138,'J2  -'),(68,26,'J4 TEST'),(18,22,'J8 SENSE'),(377,161,'J5  +'),(377,233,'J6  -'),
                  (335,29,'J7   OPEN'),(205,339,'J201  +'),(203,313,'J202  -'),(115,152,'J122'),(160,186,'J121'),
                  (119,254,'C204   /   EDGE'),(179,154,'J114 - 117'),(192,151,'J120'),(205,229,'J112 - 113'),
                  (270,145,'SECONDARY'),(288,178,'J102'),(288,202,'J101'),(59,138,'REQ'),(149,173,'J110'),(149,199,'J108')]:
    note(x,y,label,1)
for y in (24,135):line(k.F_SilkS,.25,(148,y),(278,y))
for x in (144,281):line(k.F_SilkS,.25,(x,29),(x,128))
for x,y in [(93,125),(150.75,175),(157,214),(157,244),(161,250),(159,248.8),(187,263),(236,251),(298,243),(360,252)]:
    via("PRI_GND",x,y)
# AUXILIARIES
from aux import install
install(root,b,fs,net,route,via,rect,note,pt)
from fanout import connect
connect(route,via,note,line)
b.GetDesignSettings().SetAuxOrigin(pt(0,H))
out=root/(name+'.kicad_pcb')
# Save then reload with the new project and rules for the fill.
k.SaveBoard(str(out),b)
b2=k.LoadBoard(str(out))
b2.BuildConnectivity()
filler=k.ZONE_FILLER(b2)
filler.Fill(b2.Zones())
k.SaveBoard(str(out),b2)
pro=out.with_suffix('.kicad_pro')
pro.write_text(pro.read_text(encoding='utf8').replace('PA300ONE_S2',name),encoding='utf8')
print(out,len(b2.GetFootprints()),len(b2.GetTracks()),len(b2.Zones()))
