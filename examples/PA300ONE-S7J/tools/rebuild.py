"""Rebuild S7J from a clean PA300ONE-S6 sibling with KiCad 10.0.6. Does not touch S6."""
from pathlib import Path
import csv,json,hashlib,shutil,re,sys
import pcbnew as k
from connectors import ph,vh,local
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parent/'PA300ONE-S6'
assert root!=src
old=src/'PA300ONE_S6.kicad_pcb'
def digest(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
for suffix,expected in [('pcb','ccd1b0da401923243376b9d88b658e2d2821b4dd04d087f1650b5e73f1667f4b'),('sch','ef47a5dfbd0117683d6a7b1445666ee14f302597275e0de684edb3a506aff342'),('dru','fc5d83255a5bedd1fe8312d02767ddd9fc1e3bc6df9b7293e4f5371dae5c08bb'),('pro','292bb10d92e2c37c5f2c9e906fe7ec56fee525c98d0182d061c1a4421b3852d3')]:
    assert digest(old.with_suffix('.kicad_'+suffix))==expected,suffix
name='PA300ONE_S7J'
for d in ('review','review/assembly','magnetics','SMD7.pretty','baseline'):
    (root/d).mkdir(parents=True,exist_ok=True)
for path in [*src.glob('*.pretty'),*src.glob('*.kicad_sym'),src/'models',src/'USB4110-envelope.step',src/'edge-map.csv',src/'fences.csv',src/'sym-lib-table']:
    if path.is_dir():shutil.copytree(path,root/path.name,dirs_exist_ok=True)
    else:shutil.copyfile(path,root/path.name)
for p in ['review/pins.csv','review/population.csv','review/coverage.csv','review/assembly/model-inventory.csv','magnetics/planars.csv']:
    shutil.copyfile(src/p,root/'baseline'/Path(p).name)
for ext in ['dru','pro']:
    q=root/(name+'.kicad_'+ext)
    q.write_bytes(old.with_suffix('.kicad_'+ext).read_bytes().replace(b'PA300ONE_S6',name.encode()))
cfg={a:name+'.kicad_'+e for a,e in [('project','pro'),('schematic','sch'),('pcb','pcb')]}
(root/'.backplane.json').write_text(json.dumps(cfg,indent=2)+'\n')
(root/'fp-lib-table').write_text((src/'fp-lib-table').read_text().rstrip()[:-1]+'(lib (name "SMD7")(type "KiCad")(uri "$'+'{KIPRJMOD}/SMD7.pretty")(options "")(descr "S7J SMT headers"))\n)\n')
out=root/cfg['pcb']
shutil.copyfile(old,out)
b=k.LoadBoard(str(out))
b.GetTitleBlock().SetTitle('PA300ONE S7J   /   JLCPCB review   /   Engineering hold')
b.GetTitleBlock().SetRevision('S7J')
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


sch=old.with_suffix('.kicad_sch').read_text(encoding='utf8').replace('PA300ONE_S6',name).replace('(rev "S6")','(rev "S7J")')
sch=re.sub(r'(\(text "[^"\n]*)\bS6\b',r'\g<1>S7J',sch)
records=json.loads((src/'additions.json').read_text())
changes={}
def replace_package(r,part,x,y,a,group="SMD7"):
    initial=fs[r]
    f=k.FootprintLoad(str(root/(group+".pretty")),part)
    f.SetFPID(k.LIB_ID(group,part));f.SetReference(r);f.SetValue(initial.GetValue())
    f.SetPosition(pt(x,y));f.SetOrientationDegrees(a);f.SetPath(initial.GetPath())
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
    b.Add(f)
    for p in f.Pads():
        if not p.GetNumber():continue
        op=initial.FindPadByNumber(p.GetNumber())
        assert op,(r,p.GetNumber())
        p.SetNet(op.GetNet());p.SetPinType(op.GetPinType());p.SetPinFunction(op.GetPinFunction())
    b.Delete(initial);fs[r]=f
replace_package('J8',ph(3),19.1,28.05,0)
replace_package('J118',ph(6),177.75,218.5,180)
replace_package('J122',ph(8),129,162,0)
replace_package('J121',vh(),161.54,192,180)
def drop(n,*ends):
    for t in list(b.GetTracks()):
        if t.GetNetname()=='/'+n and (not ends or xy(t.GetStart()) in ends or xy(t.GetEnd()) in ends):b.Delete(t)
def shift(n,start,end):
    count=0
    for t in b.GetTracks():
        if t.GetNetname()!='/'+n:continue
        if isinstance(t,k.PCB_VIA):
            if xy(t.GetPosition())==start:t.SetPosition(pt(*end));count+=1
        else:
            if xy(t.GetStart())==start:t.SetStart(pt(*end))
            if xy(t.GetEnd())==start:t.SetEnd(pt(*end))
    assert count==1,(n,start,count)

# C30 reuses the 50 V 0805. Move both vias to the same side of the capacitor
# and bring the bypass toward U7.14. Retain the original VLOGIC trace widths.
replace_package('C30','C_0805_2012Metric',11.7,62.35,90,'Capacitor_SMD')
drop('VLOGIC',(11.125,63),(11.125,64.46),(10,63))
drop('DGND',(12.675,63),(13.8,63))
via('VLOGIC',10.5,63.3,.65,.3);via('DGND',10.5,61.4,.65,.3)
route('VLOGIC',F,.3,(10.5,63.3),(11.7,63.3))
route('VLOGIC',F,.4,(11.7,63.3),(11.7,64.3),(12.19,64.79),(12.19,65.525))
route('DGND',F,.3,(11.7,61.4),(10.5,61.4))
# J8 places the feedback contacts on the front above DGND. Keep all fence vias, offset two by 0.30 mm for clip clearance.
for x in [14.15,24.07]:shift("DGND",(x,24.4),(x,24.1))
drop('FB_I');drop('FB_V');drop('DGND',(19.1,27.42))
route('FB_I',F,.22,(17.1,28.55),(14.95,30.7),(14.95,32.275))
route('FB_V',F,.22,(21.1,28.55),(24,31.45),(24,32.625))
route('DGND',F,.3,(19.1,28.55),(19.1,31.86),(19.1,32.625))
via('DGND',19.1,31.86,.65,.3)
# J118 keep both loopback pairs and route outside the mechanical solder tabs.
drop('COOL_OK');drop('I_OK');drop('MON_OK',(171.5,220));drop('VHOT',(184,220),(184,227))
route('MON_OK',F,.32,(165,220),(167,218),(172.75,218))
route('COOL_OK',F,.32,(174.75,218),(176.75,218))
route('I_OK',F,.32,(178.75,218),(180.75,218))
route('VHOT',B,.6,(165.6,227),(182.75,227),(182.75,221.85))
via('VHOT',182.75,221.85,.95,.45)
route('VHOT',F,.6,(182.75,221.85),(182.75,218))
# J122 move sense run over adjacent H_RET, keep divider input on the front.
drop('H_5V',(121,162),(121,168),(123,170),(123,171.9125))
route('H_5V',F,.47,(122,162.5),(122,170.9125),(123,171.9125),(126,171.9125))
drop('H_RET',(119,166.5))
via('H_RET',124,166.2)
route('H_RET',F,.4,(124,162.5),(124,166.2))
via('H_RET',119,178.55)
route('H_RET',F,.32,(119,178.55),(119,195))
via('H_5V',123,171.9125)
# Feed the LED resistor locally from the same inner H_5V plane, avoiding a sense crossover.
drop('H_5V',(140.5,185))
route('H_5V',F,.37,(140.5,191),(140.5,198.5875))
route('H_5V',F,.37,(137.9125,185),(137.9125,183.25))
via('H_5V',137.9125,183.25)
drop('H_SEND');route('H_SEND',F,.34,(126,162.5),(126,170.0875))
for n,x in [('H_TEMP',128),('H_FLOW',132)]:
    drop(n);route(n,F,.32,(x,162.5),(x+2,162.5))
drop('H_SENSE',(138.5,162),(138.5,198.5875),(133,204.0875),(130.1375,206.95))
# Leave the sense input above H_RET up to the divider. The slow LED cathode
# runs around the end of the divider so it does not force the input to the rear.
drop('H_K',(136,196.0625),(136,208.04),(137.5,209.54))
route('H_K',F,.32,(133.9375,194),(133.9375,195.8125),(131.1,198.65),(131.1,212.7),(132.75,214.35),(137.03,214.35),(141.84,209.54))
route('H_SENSE',F,.32,(136,162.5),(136,178),(139.55,181.55),(139.55,195.8),(133,202.35),(133,204.0875))
route('H_SENSE',B,.32,(133,202.35),(128.4,206.95),(125,206.95))
via('H_SENSE',133,202.35,.8,.35)
# J121 and D101, adjacent straight traces for the flyback loop.
fs['D101'].SetPosition(pt(163.52,201))
drop('P_12V',(161.54,192),(163,193.46),(163,198.75),(170,196))
drop('COIL_N')
route('COIL_N',F,.65,(166.9375,183),(168,184.0625),(168,185.5),(165.5,188),(165.5,190),(165.5,201))
via('P_12V',161.54,195.4,1,.45)
route('P_12V',B,.85,(161.54,195.4),(163,196.86),(163,207))
route('P_12V',F,.85,(161.54,190),(161.54,195.4),(161.54,201))
via('PRI_GND',157.58,194.85,1,.45)
route('PRI_GND',F,.85,(157.58,190),(157.58,194.85))

# Retain drill diameters and winding copper. No ordinary via may touch a paste land.
for i,ox,oy in [(1,0,0),(2,-240,-116),(3,67,0)]:
    x,y=247.5+ox,314+oy
    n=f'AUX{i}'
    shift(n,(x,y),(x,y+2.65))
    drop(n,(x-.6,y))
    route(n,F,1,(x,y+2.65),(x,y),(x-.6,y))
    x,y=255+ox,337+oy
    shift(f'FX{i}_VDD',(x,y),(x+1.35,y-1.35))
shift('SEC_GND',(309.9,227),(308.4,227))
shift('PRI_GND',(360,252),(361.55,252.0))
# The saved schematic and board both carry the procurement keys. One source of truth.
pop={r['Reference']:r for r in csv.DictReader((root/'baseline'/'population.csv').open())}
with (root/'tools'/'choices.csv').open(encoding='utf8') as fh:
    for row in csv.DictReader(fh):
        refs=[r for r,p in pop.items() if p['MPN']==row['match']] if row['match'] else row['refs'].split()
        assert refs
        for r in refs:
            assert r not in changes
            changes[r]=row
for r,original in pop.items():
    if original['Process'] not in ['SMT','THT']:continue
    f=fs[r];choice=changes.get(r,{})
    mpn=choice.get('mpn',original['MPN']);code=choice.get('code',original['Candidate code'])
    fields={'Footprint':f.GetFPIDAsString(),'MPN':mpn}
    if code:fields['LCSC']=code
    if choice:fields['Manufacturer']=choice['maker']
    if r in records:records[r].update(footprint=fields['Footprint'],mpn=mpn)
    start=sch.index('(property "Reference" "'+r+'"')
    end=sch.index('(pin "',start)
    chunk=sch[start:end]
    xys=re.search(r'\(property "Footprint" "[^"]*"\s*(\(at [^)]*\))',chunk)[1]
    for key,val in fields.items():
        if key!='Footprint':
            f.SetField(key,val);f.GetField(key).SetVisible(False)
        chunk,count=re.subn(r'(\(property "'+key+r'" ")[^"]*"',lambda m:m[1]+val+'"',chunk)
        if not count:
            assert key in ('LCSC','Manufacturer'),(r,key)
            chunk+=f'(property "{key}" "{val}" {xys}(hide yes)(effects(font(size 1 1))))\n'
    sch=sch[:start]+chunk+sch[end:]
for t in b.GetDrawings():
    if isinstance(t,k.PCB_TEXT) and 'S6' in t.GetText():t.SetText(t.GetText().replace('S6','S7J'))
for r in ['D101']:
    fs[r].Reference().SetPosition(pt(169.7,201))
fs["R126"].Reference().SetPosition(pt(158.25,204.1))
(root/cfg['schematic']).write_text(sch,encoding='utf8')
(root/'additions.json').write_text(json.dumps(records,indent=2)+'\n')
k.SaveBoard(str(out),b)
b2=k.LoadBoard(str(out));b2.BuildConnectivity()
fill=k.ZONE_FILLER(b2);fill.Fill(b2.Zones())
k.SaveBoard(str(out),b2)
print(cfg['pcb'],len(b2.GetFootprints()),len(b2.GetTracks()),len(b2.Zones()))
