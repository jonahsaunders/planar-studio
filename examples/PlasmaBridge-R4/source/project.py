"""R4. Rebuild the Renco L1 interface from an unmodified sibling R3 checkout."""
from pathlib import Path
import re, uuid, shutil, math, json
here=Path(__file__).resolve().parent
root=here.parent
prev=root.parent/'PlasmaBridge-R3'
def read(p):return p.read_text(encoding='utf-8-sig')
def put(p,s):p.write_bytes(s.replace('\r','').encode())
def uid(k):return str(uuid.uuid5(uuid.NAMESPACE_URL,'PB4-L1/'+k))
def copy(p):
    out=root/p.relative_to(prev)
    out.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(p,out)
for folder in ['review','L1','BOM','magnetics','models']:(root/folder).mkdir(exist_ok=True,parents=True)
for p in prev.iterdir():
    if p.name in ['fp-lib-table','sym-lib-table','LICENSE','USB4110-envelope.step'] or p.suffix=='.kicad_sym':copy(p)
    if p.is_dir() and (p.name.endswith('.pretty') or p.name=='models'):
        for f in p.rglob('*'):
            if f.is_file() and f.name not in ['PA_L.kicad_mod','L1_E55DG.wrl']:copy(f)
for f in ['source/KiStack-MIT.txt','magnetics/planars.csv','magnetics/planars.json','magnetics/S100.dxf','magnetics/S130.dxf','magnetics/S175.dxf']:copy(prev/f)
put(root/'magnetics/separators.csv',''.join(t for t in read(prev/'magnetics/separators.csv').splitlines(True) if not t.startswith('IL150')))
put(root/'magnetics/README.md',''.join(t for t in read(prev/'magnetics/README.md').splitlines(True) if 'IL150.dxf' not in t).replace(' The L1 sheet ends 5 mm before the contact edge. IL150 has no role in setting the ferrite gap.',''))
put(root/'NOTICE.md','# PlasmaBridge R4\n\nAdapted from [R3](https://github.com/jonahsaunders/planar-studio/tree/4cce19ad37810c618f7f68962d906bebc2989b4a/examples/PlasmaBridge-R3). R4 specifies the finished Renco L1 and changes the footprint, its mechanical models, the local copper, bill of materials and engineering review. Earlier notices follow.\n\n'+read(prev/'NOTICE.md'))
def rename(s):
    s=s.replace('PlasmaBridge_R3','PlasmaBridge_R4').replace('PlasmaBridge R3','PlasmaBridge R4').replace('(rev "R3")','(rev "R4")')
    return re.sub(r'\((?:gr_)?text "(?:PlasmaBridge[^"\n]*|R3(?: [^"\n]*)?)"',lambda m:re.sub(r'\bR3\b','R4',m[0]),s)
guide=root/'magnetics/README.md'
put(guide,read(guide).replace('../BOM/core-prices.csv','../BOM/transformer-core-prices.csv').replace('[calculation](../source/verify.py)','[R3 calculation](https://github.com/jonahsaunders/planar-studio/blob/4cce19ad37810c618f7f68962d906bebc2989b4a/examples/PlasmaBridge-R3/source/verify.py)'))
def l1(s):
    assert s.count('B66335Q0250K187')==1
    s=s.replace('L1_Planar_96T','2.2mH').replace('B66335Q0250K187','RL-1256-6-2200')
    k=s.index('RL-1256-6-2200')
    j=s.index('24 x PB3_L1, 96T, 2.30 mH nominal',k)
    assert s[k:j].count('(property "Core qty" "2"')==1
    return (s[:k]+s[k:j].replace('(property "Core qty" "2"','(property "Core qty" ""')+s[j:]).replace('24 x PB3_L1, 96T, 2.30 mH nominal','One finished Renco choke, 35.56 mm nominal pitch, insulated retention required')
def footprint(s):
    s=l1(s)
    # Keep two electrical pin identities and move them to the Renco E dimension.
    for a,b in [('-23','-17.78'),('23','17.78')]:
        assert s.count('(at '+a+' 0)')==1
        s=s.replace('(at '+a+' 0)','(at '+b+' 0)')
    s=s.replace('(size 5 5)','(size 4.6 4.6)').replace('(drill 2.35)','(drill 2.2)')
    pad=''
    pad+=f'(pad "" np_thru_hole circle (at 0 0)(size 4.8 4.8)(drill 4.8)(layers "*.Cu" "*.Mask")(uuid "{uid("retainer")}"))\n'
    for t,y in [('L1  /  RENCO',-11),('RL-1256-6-2200',11)]:
        pad+=f'(fp_text user "{t}"(at 0 {y})(layer "F.SilkS")(uuid "{uid(t)}")(effects(font(size 1.1 1.1)(thickness 0.18))))\n'
    pad+=f'(fp_circle(center 0 0)(end 25.4 0)(stroke(width 0.15)(type default))(fill no)(layer "F.Fab")(uuid "{uid("pkg")}"))\n'
    s=s.replace('(embedded_fonts no)',pad+'(embedded_fonts no)')
    return s.replace('L1_E55DG.wrl','L1_Renco.wrl')
def pcb(s):
    f=s.index('(footprint "PA:PA_L"');g=s.index('\n\t)',f)+3
    s=s[:f]+footprint(s[f:g])+s[g:]
    # Two thin OUT_P branches bypass the retainer. Keep all other routes, including the branch to J5.
    for u in ['5eafb2a5-c63a-4660-9030-d9d30de5a418','5668c49a-de6b-4590-add9-ed3cfa59db0e','25ce68a1-c5cc-4717-96a2-3946f73f917e','322d7eff-0ef4-4f63-95f7-5555c1161c60']:
        k=s.index(u);f=s.rindex('\n\t(segment',0,k);g=s.index('\n\t)',k)+3
        assert '(net "/OUT_P")' in s[f:g]
        s=s[:f]+s[g:]
    q=''
    def route(layer,net,width,pts):
        nonlocal q
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            tag=uid(str((layer,net,width,pts,i)))
            q+=f'\n\t(segment (start {a[0]} {a[1]})(end {b[0]} {b[1]})(width {width})(layer "{layer}")(net "{net}")(uuid "{tag}"))'
    for a,b in [('(start 361 167)\n\t\t(end 376 167)','(start 355.78 167)\n\t\t(end 376 167)'),('(start 315 147)\n\t\t(end 315 167)','(start 315 147)\n\t\t(end 315 161.78)')]:
        assert s.count(a)==1,a
        s=s.replace(a,b)
    route('B.Cu','/RECT_P',2.6,[(315,161.78),(320.22,167)])
    route('F.Cu','/OUT_P',.7,[(317,188),(328,177),(345.78,177),(355.78,167)])
    route('B.Cu','/OUT_P',.7,[(313,190),(324,179),(364,179),(376,167)])
    return s.replace('\n\t(segment',q+'\n\t(segment',1)
for suffix in ('sch','pcb','pro','dru'):
    s=rename(read(prev/f'PlasmaBridge_R3.kicad_{suffix}'))
    put(root/f'PlasmaBridge_R4.kicad_{suffix}',pcb(s) if suffix=='pcb' else l1(s) if suffix=='sch' else s)
put(root/'PA.pretty/PA_L.kicad_mod',footprint(read(prev/'PA.pretty/PA_L.kicad_mod')))
config = json.loads(rename(read(prev/'.backplane.json')))
config.update(drc='review/backplane/drc.json', erc='review/backplane/erc.json')
put(root/'.backplane.json', json.dumps(config, indent=2)+'\n')
from quote_variant import install
install()
from fit_variant import install_fit
install_fit()
print('R4 project updated')
