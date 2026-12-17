"""Build S6 from the immutable S5 board. Run with the KiCad 10 Python interpreter."""
from pathlib import Path
import json,hashlib,shutil,re,os
import pcbnew as k
import legend,sys
root=Path(__file__).resolve().parents[1]
src=root.parent/'PA300ONE-S5'
old=src/'PA300ONE_S5.kicad_pcb'
def canonical_sha(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
assert canonical_sha(old)=='f98a3f9fb8a649a54863805a03b7bb186b17eb08ff51f851a2b7980f38577ba9'
assert canonical_sha(old.with_suffix('.kicad_sch'))=='ed2ad60d7ee4ef181151bb3bea06d94fa475f644b36efdcb003635cbe7f285ec'
name='PA300ONE_S6'
for d in ('review','review/assembly','review/layers','tools','magnetics','control','simulation'):
    (root/d).mkdir(exist_ok=True)
for path in [*src.glob('*.pretty'),*src.glob('*.kicad_sym'),src/'models',src/'USB4110-envelope.step',src/'edge-map.csv',src/'fences.csv']:
    if '--quick' in sys.argv:continue
    if path.is_dir():shutil.copytree(path,root/path.name,dirs_exist_ok=True)
    else:shutil.copyfile(path,root/path.name)
for ext in ('pro','dru'):
    path=root/(name+'.kicad_'+ext)
    data=old.with_suffix('.kicad_'+ext).read_text(encoding='utf8').replace('PA300ONE_S5',name)
    path.write_text(data,encoding='utf8')
cfg={key:name+'.kicad_'+ext for key,ext in zip(['project','schematic','pcb'],['pro','sch','pcb'])}
(root/'.backplane.json').write_text(json.dumps(cfg,indent=2)+'\n')
cfg=json.loads((root/'.backplane.json').read_text())

out=root/cfg['pcb']
shutil.copyfile(old,out)
b=k.LoadBoard(str(out))
b.GetTitleBlock().SetTitle('PA300ONE S6   /   DFM review   /   Engineering hold')
b.GetTitleBlock().SetRevision('S6')
fs={f.GetReference():f for f in b.GetFootprints()}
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


sch=old.with_suffix('.kicad_sch').read_text(encoding='utf8').replace('PA300ONE_S5',name).replace('(rev "S5")','(rev "S6")')
sch=re.sub(r'(\(text "[^"\n]*)\bS5\b',r'\g<1>S6',sch)
records=json.loads((src/'additions.json').read_text())
parts={}
lib=Path(os.environ.get('KICAD10_FOOTPRINT_DIR','C:/Program Files/KiCad/10.0/share/kicad/footprints'))
shutil.copyfile(src/'sym-lib-table',root/'sym-lib-table')
table=(src/'fp-lib-table').read_text(encoding='utf8').rstrip()[:-1]
smd=root/'SMD6.pretty';smd.mkdir(exist_ok=True)
table+='(lib (name "SMD6")(type "KiCad")(uri "${KIPRJMOD}/SMD6.pretty")(options "")(descr "S6 SMT conversion"))\n)\n'
(root/'fp-lib-table').write_text(table,encoding='utf8')
def change(r,kind,part,mpn,x,y,a,maker):
    global sch
    initial=fs[r]
    path=smd/(part+'.kicad_mod')
    data=(lib/(kind+'.pretty')/path.name).read_text(encoding='utf8')
    def adjust(match):
        s=match.group()
        return s.replace('(width 0.12)','(width 0.15)') if '(layer "F.SilkS")' in s else s
    data=re.sub(r'(?ms)^\s*\(fp_(?:line|poly|rect|arc|circle)\b.*?\(layer "[^"]+"\)',adjust,data)
    if r=='J120':
        # The KiCad 10 distribution does not include this vertical SMT body.
        # Use the true board pads, and a simplified housing for visual checking.
        def mm3(*xyz):return ' '.join(f'{q/2.54:.7f}' for q in xyz)
        plastic='.88 .86 .75';metal='.63 .64 .64'
        model=['#VRML V2.0 utf8']
        def box(x,y,z,l,w,h,col=plastic):
            model.append('Transform { translation '+mm3(x,y,z)+' children [ Shape { appearance Appearance { material Material { diffuseColor '+col+' } } geometry Box { size '+mm3(l,w,h)+' } } ] }')
        box(0,1.75,.85,11.95,5,1.3)
        for dx in (-5.25,5.25):
            box(dx,1.75,3.9,1.45,5,5.4)
            box(dx,1.75,.125,1.25,2.8,.25,metal)
        box(0,3.95,3.9,9.1,.6,5.4)
        box(0,-.45,3,9.1,.6,3.5)
        for dx in (-3.6,3.6):box(dx,-.45,5.6,1.9,.6,2)
        for dx in (-3,-1,1,3):
            box(dx,1.68,2.87,.5,.5,5.5,metal)
            box(dx,-.5,.125,.5,4.88,.25,metal)
        (root/'models'/'PH4-SMT-envelope.wrl').write_text('\n'.join(model)+'\n')
        data=re.sub(r'\(model "[^"]+"','(model "${KIPRJMOD}/models/PH4-SMT-envelope.wrl"',data)
    # Unnumbered mechanical clips retain paste and copper.
    path.write_text(data.replace('(pad "MP" smd','(pad "" smd'),encoding='utf8')
    f=k.FootprintLoad(str(smd),part)
    f.SetFPID(k.LIB_ID('SMD6',part));f.SetReference(r);f.SetValue(initial.GetValue())
    f.SetPosition(pt(x,y));f.SetOrientationDegrees(a);f.SetPath(initial.GetPath())
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
    for key,v in [('MPN',mpn),('Manufacturer',maker)]:
        if initial.HasField(key):f.SetField(key,v);f.GetField(key).SetVisible(False)
    b.Add(f)
    for p in f.Pads():
        if not p.GetNumber():continue
        op=initial.FindPadByNumber(p.GetNumber())
        assert op,(r,p.GetNumber())
        p.SetNet(op.GetNet());p.SetPinType(op.GetPinType());p.SetPinFunction(op.GetPinFunction())
    ident=f.GetFPIDAsString()
    parts[r]=dict(old=initial.GetFPIDAsString(),new=ident,mpn=mpn,manufacturer=maker)
    start=sch.index('(property "Reference" "'+r+'"')
    end=sch.index('(pin "',start)
    chunk=sch[start:end]
    for key,val in [('Footprint',ident),('MPN',mpn),('Manufacturer',maker)]:
        chunk,count=re.subn(r'(\(property "'+key+r'" ")[^"]*"',lambda m:m[1]+val+'"',chunk)
        if key!='Manufacturer':assert count==1,(r,key,count)
    sch=sch[:start]+chunk+sch[end:]
    if r in records:records[r].update(footprint=ident,mpn=mpn)
    b.Delete(initial);fs[r]=f
def discard(n,where=lambda *args:True):
    for t in list(b.GetTracks()):
        if t.GetNetname()=='/'+n and where(t.GetLayer(),xy(t.GetStart()),xy(t.GetEnd())):b.Delete(t)
def unlink(n,point,layer=None):
    discard(n,lambda l,a,c:point in (a,c) and (layer is None or layer==l))
def pair(n,x,y,dx=2.3,w=1.15):
    route(n,F,w,(x-dx,y),(x+dx,y))
    for u in (x-dx,x+dx):via(n,u,y,.95,.4)
def bleeder(r,x,y,angle):
    change('R'+str(r),'Resistor_SMD','R_4020_10251Metric','HVC4020V3303FET',x,y,angle,'Ohmite')
for j,x in enumerate((302.4,323.7)):
    end=x+9.625
    bleeder(41+3*j,x,204.3125,-90)
    bleeder(42+3*j,x+4.8125,213.25,0)
    bleeder(43+3*j,end,222.1875,-90)
    for i,u,a,c in [(1,x,209.125,213.25),(2,end,213.25,217.375)]:
        n='BL_'+'AB'[j]+str(i)
        discard(n)
        route(n,F,.8,(u,a),(u,c))
unlink('OUT_P',(325.6,199.5))
route('OUT_P',F,1.6,(302.4,199.5),(323.7,199.5))
route('OUT_P',F,2.6,(323.7,199.5),(344.75,199.5))
unlink('SEC_GND',(318.06,227.))
route('SEC_GND',F,2.6,(309.9,227),(376,227))
route('SEC_GND',I,.7,(291,227),(309.9,227))
via('SEC_GND',309.9,227,1.25,.55)
bleeder(203,138.1875,334,180)
bleeder(204,118.6525,334,180)
discard('BLEED_MID')
route('BLEED_MID',F,.9,(133.375,334),(123.465,334))
route('PRI_GND',F,1.1,(113.84,334),(111.75,334))
via('PRI_GND',111.75,334,1,.4)
# Local ground returns and transitions outside the paste openings.
for i,(x,y) in enumerate([(250,326),(10,210),(317,326)],1):
    def cap(idx,fp,mpn,u,v,a=0):
        change('C'+str(300+20*i+idx),'Capacitor_SMD','CP_Elec_'+fp,mpn,u,v,a,'Nichicon' if idx==1 else 'Panasonic')
    cap(1,'10x10','UUX2D100MNL1GS',x,y)
    route('AUX_RET',F,1.2,(x+4,y-2.25),(x+4,y+2.25))
    for off in [-2.25,2.25]:via('AUX_RET',x+4,y+off,.95,.4)
    cap(2,'5x5.8','EEE-FK1V220R',x+25,y-4)
    route('AUX_RET',F,.75,(x+27.2,y-4),(x+27.2,y-2.2))
    via('AUX_RET',x+27.2,y-2.2)
    vdd='FX%d_VDD'%i
    unlink(vdd,(x+23.25,y-4),B)
    route(vdd,B,.5,(x+23.25,y-2),(x+23.25,y+4.25))
    via(vdd,x+23.25,y-2)
    ox,oy,n=[(229,248,'VHOT'),(76,201,'BIAS'),(357,248,'P_12V')][i-1]
    for ix,u in enumerate((ox,ox+12.5)):
        center_y=oy+(1.2 if i!=3 else -2.5)
        cap(4+ix,'10x12.5','EEH-ZU1E471P',u+2.5,center_y,-90)
        unlink(n,(u,oy),F)
        pair('PRI_GND',u+2.5,center_y+4.2)
    bridge=ox+12.5 if i==2 else ox
    if i==3:
        unlink(n,(357.,248.),B)
        route(n,B,.95,(350,255),(359.5,245.5))
        bridge=359.5
    yb=center_y if i==3 else oy
    pair(n,bridge,yb,1.15,1.35)
    route(n,B,1.35,(bridge-1.15,yb),(bridge,yb),(bridge+1.15,yb))
    route(n,F,1.7,(bridge,yb-3),(bridge,yb))
unlink('BIAS',(76.,198.),F)
# Preserve the mating direction and order on the stop/arm port.
change('J120','Connector_JST','JST_PH_B4B-PH-SM4-TB_1x04-1MP_P2.00mm_Vertical','B4B-PH-SM4-TB(LF)(SN)',215,158.5,180,'JST')
unlink('VHOT',(218.,158.),F)
route('VHOT',F,1.05,(218,151),(218,152.9),(218,158))
via('VHOT',218,152.9,1.0,.45)
via('VHOT',215,152.9,1.0,.45)
route('VHOT',F,.78,(218,152.9),(215,152.9),(214,153.9),(214,158))
unlink('ARM_IN',(212.,158.))
route('ARM_IN',F,.32,(209,155),(210.5,155),(212,156.5),(212,158))
unlink('STOP_OK',(216.,160.))
unlink('STOP_OK',(214.,162.))
route('STOP_OK',F,.32,(216,158),(216,161.5),(214.5,163),(204,163),(203,162))

# Route the two enable inputs over uninterrupted In1 ground.
discard('PERMIT')
route('PERMIT',F,.32,(77.1375,35.75),(79.2,35.75),(82.1,38.65),(82.1,41.9),(86.15,45.95),(89.45,45.95),(90.25,46.75),(90.25,50.4),(89.65,51),(88.525,51))
for delta in (0,58):
    route('PERMIT',F,.35,(88.525,51+delta),(84.9,51+delta),(84.3,50.4+delta),(82.1125,50.4+delta))
route('PERMIT',F,.31,(82.1125,50.4),(82.1125,49.6),(81.5625,49.05),(79.6,49.05),(77.3,51.35),(77.3,85),(82.1,89.8),(82.1,99.9),(86.15,103.95),(89.45,103.95),(90.25,104.75),(90.25,108.4),(89.65,109),(88.525,109))
route('PERMIT',F,.32,(47.65,83.175),(52.175,83.175),(59,90),(70.5,90),(72,91.5),(72,100.5),(78.75,107.25),(81.5625,107.25),(82.1125,107.8),(82.1125,108.4))
# Put the long horizontal leg of EXT_EN directly over its In2 return corridor.
for loc in [(67.8,38.2),(67.8,49.),(71.65,52.85)]:
    unlink('EXT_EN',loc,B)
route('EXT_EN',B,.38,(70,36),(71.65,37.65),(71.65,140))
# Limit the two bottom crossovers to the READY line and input fanout.
for n,x,y,w in [('EXT_OK',197.5,169.5,.22),('STOP_OK',200.75,164.75,.22)]:
    unlink(n,(x,y))
    route(n,F,w,(191 if n=='EXT_OK' else 199,163),(x,y),(x,183.75))
    via(n,x,183.75,.8,.35)
    route(n,B,w,(x,183.75),(x,186 if n=='EXT_OK' else 191.5))
# Non-functional layers on the wire takeoffs. Keep both external lands and the original drills.
for r in ('J108','J110','J114','J115','J116','J4'):
    for pad in fs[r].Pads():
        if pad.GetNetname() in ('/EXT_EN','/SOURCE_OK','/ARM_IN','/STOP_OK','/EXT_OK'):
            pad.SetRemoveUnconnected(True);pad.SetKeepTopBottom(True)
    # Separate local source entries keep the rule limited to the identified signals.
    inst=fs[r];old_id=inst.GetFPIDAsString();group,fp=old_id.split(':')
    entry=fp if r=='J4' else fp+'_Signal'
    raw=(src/(group+'.pretty')/(fp+'.kicad_mod')).read_text(encoding='utf8').replace('(footprint "'+fp+'"','(footprint "'+entry+'"')
    num='3' if r=='J4' else '1'
    raw,count=re.subn(r'(\(pad "'+num+r'" thru_hole.*?)\(remove_unused_layers no\)',r'\g<1>(remove_unused_layers yes)\n\t\t(keep_end_layers yes)',raw,flags=re.S)
    assert count==1
    (root/(group+'.pretty')/(entry+'.kicad_mod')).write_text(raw,encoding='utf8')
    inst.SetFPID(k.LIB_ID(group,entry))
    pos=sch.index('(property "Reference" "'+r+'"')
    sch=sch[:pos]+sch[pos:].replace('"'+old_id+'"','"'+group+':'+entry+'"',1)
    if r in records:records[r]['footprint']=group+':'+entry
legend.apply(b,fs,pt,xy,root)
(root/cfg['schematic']).write_text(sch,encoding='utf8')
(root/'additions.json').write_text(json.dumps(records,indent=2)+'\n')
(root/'review'/'changes.json').write_text(json.dumps(parts,indent=2)+'\n')
k.SaveBoard(str(out),b)
b2=k.LoadBoard(str(out));b2.BuildConnectivity()
fill=k.ZONE_FILLER(b2);fill.Fill(b2.Zones())
k.SaveBoard(str(out),b2)
print(cfg['pcb'],len(b2.GetFootprints()),len(b2.GetTracks()),len(b2.Zones()))
