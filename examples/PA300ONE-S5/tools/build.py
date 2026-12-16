"""Build S5 from the immutable S4 board. Run with the KiCad 10 Python interpreter."""
from pathlib import Path
import json,hashlib,shutil,re,os
import pcbnew as k
import indicators,legend
root=Path(__file__).resolve().parents[1]
src=root.parent/'PA300ONE-S4'
old=src/'PA300ONE_S4.kicad_pcb'
def canonical_sha(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
assert canonical_sha(old)=='b864ad01fe9681b40af08ab749151e3976c5d05298140a6b1c20bc7f8c19842e'
assert canonical_sha(old.with_suffix('.kicad_sch'))=='1fc2d4f88085ab7ec0726e62c41e24fd0e2e585ae84a27a3dfb00b5ce15cb12a'
name='PA300ONE_S5'
for d in ('review','tools','magnetics','control','simulation'):
    (root/d).mkdir(exist_ok=True)
for path in [*src.glob('*.pretty'),*src.glob('*.kicad_sym'),src/'models',src/'USB4110-envelope.step',src/'edge-map.csv',src/'fences.csv']:
    if path.is_dir():shutil.copytree(path,root/path.name,dirs_exist_ok=True)
    else:shutil.copyfile(path,root/path.name)
for ext in ('pro','dru'):
    path=root/(name+'.kicad_'+ext)
    data=old.with_suffix('.kicad_'+ext).read_text(encoding='utf8').replace('PA300ONE_S4',name)
    if ext=='pro':data=data.replace('"min_through_hole_diameter": 0.25','"min_through_hole_diameter": 0.3')
    else:
        # Include new series nodes wherever the corresponding reference occurs.
        for side in ('A','B'):
            for ref in ('DGND','PRI_GND'):
                oldterm=f"{side}.NetName == '/{ref}'"
                extra=' || '.join(f"{side}.NetName == '/PWRLED_{i}'" for i in ([401] if ref=='DGND' else [402,403,404]))
                data=data.replace(oldterm,'('+oldterm+' || '+extra+')')
    path.write_text(data,encoding='utf8')
cfg={key:name+'.kicad_'+ext for key,ext in zip(['project','schematic','pcb'],['pro','sch','pcb'])}
(root/'.backplane.json').write_text(json.dumps(cfg,indent=2)+'\n')
cfg=json.loads((root/'.backplane.json').read_text())
indicators.make(root,src)
out=root/cfg['pcb']
shutil.copyfile(old,out)
b=k.LoadBoard(str(out))
b.GetTitleBlock().SetTitle('PA300ONE S5   /   DFM review   /   Engineering hold')
b.GetTitleBlock().SetRevision('S5')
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

# Standardize the smallest drill across the logic area. U4 PTHs use a separate land definition.
for t in b.GetTracks():
    if isinstance(t,k.PCB_VIA) and t.GetDrillValue()==250000:
        t.SetDrill(300000) # maintain 0.60 mm lands for dense logic, 0.15 mm radial
        if xy(t.GetPosition())==(18.2,43.5):t.SetPosition(pt(18.1,43.5))
        if xy(t.GetPosition())==(18.5,40.9):t.SetPosition(pt(18.4,40.9))
    elif not isinstance(t,k.PCB_VIA) and xy(t.GetEnd())==(18.2,43.5):t.SetEnd(pt(18.1,43.5))
qfn=next((root/'CTRL.pretty').glob('RP2350*.kicad_mod'))
st=qfn.read_text(encoding='utf8').replace('(drill 0.25)','(drill 0.3)').replace('(size 0.77 0.77)','(size 0.82 0.82)')
st=re.sub(r'\(at (-?1\.3|0) (-?1\.3|0)\)',lambda m:m.group().replace('1.3','1.25'),st)
qfn.write_text(st,encoding='utf8')
for p in fs['U4'].Pads():
    if p.GetDrillSize().x:
        p.SetDrillSize(pt(.30,.30));p.SetSize(pt(.82,.82))
        x,y=xy(p.GetPosition());p.SetPosition(pt(24+(x-24)*1.25/1.3,44+(y-44)*1.25/1.3))
indicators.install(root,b,fs,net,route,via,pt)
from dfm import fabrication
fabrication(b,fs,root)
legend.apply(b,fs,pt,xy,root)
k.SaveBoard(str(out),b)
b2=k.LoadBoard(str(out));b2.BuildConnectivity()
fill=k.ZONE_FILLER(b2);fill.Fill(b2.Zones())
k.SaveBoard(str(out),b2)
print(cfg['pcb'],len(b2.GetFootprints()),len(b2.GetTracks()),len(b2.Zones()))
