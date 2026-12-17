"""Generate R3 CAD from the unmodified R2 folder and the Planar Studio paths. Offline."""
from pathlib import Path
import json,re,csv,math,shutil,sys,uuid,hashlib
root=Path(__file__).resolve().parent
if root.name=='source':root=root.parent
else:root=root.parent/'PlasmaBridge-R3'
prev=root.parent/'PlasmaBridge-R2'
review=root/'review'; L=root/'L1'; models=root/'models'
for d in [review,L,models,root/'magnetics',root/'source'] :d.mkdir(exist_ok=True,parents=True)
for p in prev.iterdir():
    if p.is_dir() and (p.name.endswith('.pretty') or p.name=='models'):
        shutil.copytree(p,root/p.name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('Choke.step','PL43.wrl','EELP102.step'))
    if p.name in ['LICENSE','fp-lib-table','sym-lib-table','USB4110-envelope.step'] or p.suffix=='.kicad_sym':shutil.copyfile(p,root/p.name)
for name in ['planars.csv','planars.json']:shutil.copyfile(prev/'magnetics'/name,root/'magnetics'/name)
for name in ['KiStack-MIT.txt']:shutil.copyfile(prev/'tools'/name,root/'source'/name)
def w(file,t):file.write_bytes(t.replace('\r','').encode('utf-8'))
def read(file):return file.read_text(encoding='utf-8-sig')
def j(file,d):w(file,json.dumps(d,indent=2)+'\n')
w(root/'NOTICE.md',"""# PlasmaBridge R3

Derived from [R2](https://github.com/jonahsaunders/planar-studio/tree/061f9702609be0f560750dc9caf98eb1c8011e76/examples/PlasmaBridge-R2). This study changes the magnetic assemblies, adds a planar L1 subassembly, and uses original visual envelopes derived from nominal dimensions. Prior revision notices follow. The engineering hold is unchanged.

"""+read(prev/'NOTICE.md').replace('](tools/KiStack-MIT.txt)','](source/KiStack-MIT.txt)'))
cfg=json.loads(read(L/'L1.planar.json'))['config']
path=json.loads(read(L/'paths.json'))
assert path['pad']==[0,23] and cfg['turns']==2
def pcb_slice():
    # Local origins of both contacts coincide but they are separate face-only pads.
    s='''(kicad_pcb (version 20260206) (generator "pcbnew")
    (general (thickness 1.0)) (paper "A4")
    (title_block (title "L1 four-turn winding slice - engineering hold") (rev "R3") (date "2026-12-17"))
    (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen")
     (1 "F.Mask" user) (3 "B.Mask" user) (25 "Edge.Cuts" user))
    (setup (stackup
    (layer "F.SilkS" (type "Top Silk Screen") (color "White"))
    (layer "F.Paste" (type "Top Solder Paste"))
    (layer "F.Mask" (type "Top Solder Mask") (color "Green") (thickness 0.01))
    (layer "F.Cu" (type "copper") (thickness 0.1566))
    (layer "dielectric 1" (type "core") (thickness 0.6868) (material "FR4") (epsilon_r 4.4))
    (layer "B.Cu" (type "copper") (thickness 0.1566))
    (layer "B.Mask" (type "Bottom Solder Mask") (color "Green") (thickness 0.01))
    (layer "B.Paste" (type "Bottom Solder Paste"))
    (layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
    (copper_finish "ENIG")) (tenting (front yes)(back yes)))
    '''
    # Import the precise layer numbers used by the R2 KiCad version.
    template=read(prev/'PlasmaBridge_R2.kicad_pcb')
    layers=template[template.index('(layers\n'):template.index('(setup\n')]
    layers='\n'.join(q for q in layers.splitlines() if '"In1.Cu"' not in q and '"In2.Cu"' not in q)
    s=s[:s.index('(layers ')]+layers+s[s.index('(setup '):]
    for i,side in enumerate(['F','B']):
        s+=f'''(footprint "Contact_{side}" (layer "{side}.Cu") (at 100 123)
        (property "Reference" "P{i+1}" (at 0 0)(layer "{side}.SilkS")(hide yes)(effects(font(size 0.7 0.7))))
        (property "Value" "Stack contact" (at 0 0)(layer "{side}.Fab")(hide yes)(effects(font(size 0.7 0.7))))
        (attr smd exclude_from_bom exclude_from_pos_files)
        (pad "1" smd roundrect (at 0 0) (size 3.2 2.8)(layers "{side}.Cu" "{side}.Mask")(roundrect_rratio 0.22)(net "/WINDING")))
        '''
    for dx,dy,ch in [(18.3,25,0.8),(9.3,11.3,0.55)]:
        pts=[(-dx+ch,-dy),(dx-ch,-dy),(dx,-dy+ch),(dx,dy-ch),(dx-ch,dy),(-dx+ch,dy),(-dx,dy-ch),(-dx,-dy+ch)]
        for (x,y),(u,v) in zip(pts,pts[1:]+pts[:1]):
            s+=f'(gr_line(start {100+x} {100+y})(end {100+u} {100+v})(stroke(width 0.05)(type default))(layer "Edge.Cuts"))\n'
    for x,t in [(93,'L1   R3'),(107,'4T   TOP')]:
        s+=f'(gr_text "{t}" (at {x} 76.6)(layer "F.SilkS")(effects(font(size 0.9 0.9)(thickness 0.15))))\n'
    for side,pts in zip('FB',path['paths']):
        for (x,y),(u,v) in zip(pts,pts[1:]):
            s+=f'(segment (start {100+x:.5f} {100+y:.5f})(end {100+u:.5f} {100+v:.5f})(width {cfg["traceW"]})(layer "{side}.Cu")(net "/WINDING"))\n'
    x,y=path['via']
    s+=f'(via(at {100+x} {100+y})(size 1.8)(drill 0.9)(layers "F.Cu" "B.Cu")(net "/WINDING"))\n)\n'
    # Give every object deterministic UUIDs.
    ctr=iter(range(5000))
    def ident(match):
        token=match[1]
        return match[0][:-1]+' (uuid "'+str(uuid.uuid5(uuid.NAMESPACE_URL,'PB-R3-plate/'+str(next(ctr))))+'"))'
    s=re.sub(r'\((segment|via|gr_line)[^\n]*\)',ident,s)
    w(L/'PB3_L1.kicad_pcb',s)
    rules={'min_copper_edge_clearance':0.50,'min_clearance':0.30,'min_track_width':0.30,'min_via_diameter':1.2,'min_through_hole_diameter':0.3,'min_via_annular_width':0.25,'min_hole_clearance':0.35,'min_silk_clearance':0.15}
    j(L/'PB3_L1.kicad_pro',{'board':{'design_settings':{'rules':rules}},'meta':{'filename':'PB3_L1.kicad_pro','version':3},'net_settings':{'classes':[{'name':'Default','clearance':0.30,'track_width':2.64,'via_diameter':1.8,'via_drill':0.9}],'meta':{'version':4}}})
pcb_slice()
# Nominal mechanical models in mm, VRML unit 2.54 mm. +z is the component side.
body='.17 .20 .22';glass='.035 .36 .235';shim='.88 .56 .14';metal='.72 .76 .79';cu='.79 .43 .175'
def v(*t):return ' '.join(f'{a/2.54:.6f}' for a in t)
def box(x,y,z,wid,h,d,col=body,rot=0):
    assert min(wid,h,d)>0
    a=f' rotation 0 0 1 {rot:.6f}' if rot else ''
    return f'Transform {{ translation {v(x,y,z)}{a} children [ Shape {{appearance Appearance {{material Material {{diffuseColor {col} specularColor .16 .16 .16 shininess .23}}}} geometry Box {{size {v(wid,h,d)}}}}} ] }}\n'
def regular(ref,large,gap):
    width,depth,leg,inside,h,win=(102,37.5,14,86,20.3,13.3) if large else (43.2,27.9,8.1,35.4,9.5,5.4)
    # The mating faces clear the PCB on shimmed assemblies.
    z=.35 if gap else -1
    s='#VRML V2.0 utf8\n# R3 '+ref+' envelope. Insulating separator is amber. No winding or clamp approval.\n'
    for sign,plane in [(-1,z),(1,z+gap)]:
        s+=box(0,0,plane+sign*(win+h)/2,depth,width,h-win)
        for yy,wid in [(0,leg),((inside+width)/4,(width-inside)/2),(-(inside+width)/4,(width-inside)/2)]:
            s+=box(0,yy,plane+sign*win/2,depth,wid,win)
    if gap:s+=box(0,0,z+gap/2,depth,width,gap,shim)
    w(models/f'{ref}.wrl',s)
regular('E102_T1',True,0)
regular('E102_T2',True,1.75)
regular('E43_16',False,.100)
regular('E43_18',False,.130)
def module():
    s='#VRML V2.0 utf8\n# Nominal E55DG envelope. Factory gap details suppressed. Exposed conductors exaggerated for review.\n'
    z0=3.5+27.8
    for sig in (-1,1):
        s+=box(0,0,z0+sig*(18.5+9.3/2),55,21,9.3)
        for x,width in [(0,17.2),(23.125,8.75),(-23.125,8.75)]:
            s+=box(x,0,z0+sig*9.25,width,21,18.5)
    def board(z,thick,col):
        return ''.join(box(x,y,z,a,h,thick,col) for x,y,a,h in [(0,18.15,36.6,13.7),(0,-18.15,36.6,13.7),(-13.8,0,9,22.6),(13.8,0,9,22.6)])
    for i in range(24):
        z=z0+(i-11.5)*1.2
        s+=board(z,1,glass if i%2==0 else '.03 .29 .21')
        if i<23:
            s+=box(0,-23,z+.6,2.4,2,.20,metal)
            s+=box(0,18.15,z+.6,36.6,13.7,.15,'.74 .58 .25')
            for side in [-1,1]:s+=box(13.8*side,0,z+.6,9,22.6,.15,'.74 .58 .25')
            s+=box(0,-15.65,z+.6,36.6,8.7,.15,'.74 .58 .25')
    for face,side in enumerate([1,-1]):
        z=z0+side*14.325
        pts=path['paths'][face]
        for (x,y),(u,t) in zip(pts,pts[1:]):
            s+=box((x+u)/2,-(y+t)/2,z,math.hypot(u-x,t-y)+.055,2.64,.045,cu,math.atan2(y-t,u-x))
        sx=23*side
        s+=box(sx/2,-23,z+.25*side,24,1.9,.50,metal)
        s+=box(sx,-23,(z+.25*side+2)/2,1.2,1.9,z+.25*side-2,metal)
        s+=box(sx,-11.5,2,1.2,24,1.1,metal)
        s+=box(sx,0,-1,1.2,1.2,6,metal)
        s+=box(0,-23,z,3.2,2.8,.12,metal)
    w(models/'L1_E55DG.wrl',s)
module()
E='B66297G0000X187';A='B66291G0000X187';K='B66335Q0250K187'
items={'L1':('L1_E55DG',K,'PA.pretty/PA_L','24 x PB3_L1, 96T, 2.30 mH nominal'),
 'T1':('E102_T1',E,'PA.pretty/PA_T','E + E, nominally closed'),
 'T2':('E102_T2',E,'Shot.pretty/T2_Planar','E + E, S175, external secondary HOLD'),
 'T321':('E43_16',A,'AuxPower.pretty/PL43_16_1_4','E + E, S100'),
 'T341':('E43_16',A,'AuxPower.pretty/PL43_16_3_4','E + E, S100'),
 'T361':('E43_18',A,'AuxPower.pretty/PL43_18_3_4','E + E, S130')}
def model_ref(text,part):
    q,n=re.subn(r'(?<=/models/)(?:Choke\.step|PL43\.wrl|EELP102\.step)',part+'.wrl',text)
    assert n==1,(part,n)
    return q
for ref,(name,pn,fp,note) in items.items():
    ff=root/(fp+'.kicad_mod')
    lib=model_ref(read(ff),name).replace('2m2_4A','L1_Planar_96T').replace('PL43-GAP-HOLD',pn).replace(' exclude_from_bom','')
    fields=[('MPN',pn),('Core qty','2'),('Magnetic assembly',note),('Ordering status','HOLD - review only')]
    extra=''
    for key,value in fields:
        if f'(property "{key}"' in lib:continue
        code=uuid.uuid5(uuid.NAMESPACE_URL,'PB-R3/'+ref+'/'+key)
        extra+=f'(property "{key}" "{value}"(at 0 0 0)(layer "F.Fab")(hide yes)(uuid "{code}")(effects(font(size 1 1)(thickness 0.15))))\n'
    w(ff,lib.replace('(attr ',extra+'(attr ',1))
def modify(s,sch):
    s=s.replace('PlasmaBridge_R2','PlasmaBridge_R3').replace('PlasmaBridge R2','PlasmaBridge R3').replace('(rev "R2")','(rev "R3")').replace('(date "2026-12-16")','(date "2026-12-17")')
    s=re.sub(r'\((?:gr_)?text "(?:PlasmaBridge[^"\n]*|R2(?: [^"\n]*)?)"',lambda m:re.sub(r'\bR2\b','R3',m[0]),s)
    for ref,(name,pn,fp,note) in items.items():
        t=s.index('(property "Reference" "'+ref+'"')
        start=s.rfind('(symbol',0,t) if sch else s.rfind('\n\t(footprint "',0,t)
        end=s.index('(instances',t) if sch else s.index('\n\t)',t)
        block=s[start:end]
        assert start>=0 and 'Reference' in block and 'Value' in block
        block=block.replace('(in_bom no)','(in_bom yes)').replace(' exclude_from_bom','')
        if not sch:block=model_ref(block,name)
        block=block.replace('"2m2_4A"','"L1_Planar_96T"')
        block=re.sub(r'(\(property "MPN" )"[^"]*"',r'\1"'+pn+'"',block)
        fields=[('Core qty','2'),('Magnetic assembly',note),('Ordering status','HOLD - review only')]
        if '(property "MPN"' not in block:fields.insert(0,('MPN',pn))
        if sch:
            xy=re.search(r'\(at\s+(-?[0-9.]+)\s+(-?[0-9.]+)',block)
            assert xy
            insert=block.index('(property "Footprint"')
        else:insert=block.index('(attr ')
        fields_text=''
        for key,val in fields:
            prop=f'(property "{key}" "{val}" '
            if sch:prop+=f'(at {xy[1]} {xy[2]} 0)(hide yes)(effects(font(size 1 1))))\n'
            else:
                uid=uuid.uuid5(uuid.NAMESPACE_URL,'PB-R3/'+ref+'/'+key)
                prop+=f'(at 0 0 0)(layer "F.Fab")(hide yes)(uuid "{uid}")(effects(font(size 1 1)(thickness 0.15))))\n\t\t'
            fields_text+=prop
        block=block[:insert]+fields_text+block[insert:]
        s=s[:start]+block+s[end:]
    return s
for e in ('pro','dru','sch','pcb'):
    s=read(prev/f'PlasmaBridge_R2.kicad_{e}')
    w(root/f'PlasmaBridge_R3.kicad_{e}',modify(s,e=='sch') if e in ('sch','pcb') else s.replace('PlasmaBridge_R2','PlasmaBridge_R3'))
w(root/'.backplane.json',read(prev/'.backplane.json').replace('PlasmaBridge_R2','PlasmaBridge_R3'))
print('R3 project written')
