"""Inhibited R4D bank revision. Rebuild against the R4S project with KiCad 10."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from parts import require,ROOT
from guard_board import one,uid,update_pads
from sense_board import NAME as PREVIOUS, DEST as PARENT

DEST=ROOT/'R4D'
NAME='PlasmaBridge_R4D'
SCH=DEST/(NAME+'.kicad_sch')
PCB=DEST/(NAME+'.kicad_pcb')
OUT=DEST/'review'
# name, width, length, height, pitch, hole, pad width and maximum lead diameter in mm
CAP_A=('C_MKP_P15_W11',11,18,18.5,15,1.5,2.8,.85)
CAP_B=('C_MKP_P15_W6',6,18,11,15,1.5,2.8,.85)
AXIAL=('R_PR01_P12',2.5,6.5,2.5,12,1.05,2.1,.63)
RECT=('D_UF5408_P15.24',5.3,9.5,5.3,15.24,1.85,3.15,1.32)
RES=('220R 1W','PR01000102200FA100','Vishay',AXIAL)
DATA={'C35':('1u 630V','B32672P6105J000','TDK',CAP_A),
      'C36':('220n 630V','B32672P6224J000','TDK',CAP_B),
      'R156':RES,'R157':RES,'R158':RES,'D206':('UF5408','UF5408-E3/54','Vishay',RECT)}
CODES={'D206':'C467001','C36':'C3793636'}
AT={'C35':(345.45,215.5,-90),'C36':(363.5,199.5,-90),
    'R156':(342.75,199.5,-90),'R157':(346.25,199.5,-90),'R158':(349.75,199.5,-90),
    'D206':(354.6,214.74,90),'D8':(373,197,-90)}
PINS={'C35':('BANK_D','SEC_GND'),'C36':('OUT_P','SEC_GND'),'D206':('BANK_D','OUT_P'),
      **{r:('OUT_P','BANK_D') for r in DATA if r.startswith('R')}}
OLD=[('OUT_P',(302.4,199.5,323.7,199.5)),('OUT_P',(323.7,199.5,344.75,199.5)),('OUT_P',(344.75,199.5,359,199.5)),
     ('OUT_P',(359,199.5,368.5,199.5)),('OUT_P',(368.5,199.5,371,197)),
     ('OUT_P',(371,167,371,197)),('SEC_GND',(371,217,371,227))]
CHAINS=[
 ('OUT_P',.8,[(302.4,199.5),(312.4,189.5),(332.75,189.5),(342.75,199.5)]),
 ('BANK_D',.52,[(323.7,199.5),(332.2,199.5),(342.75,210.05),(342.75,211.5)]),
 ('OUT_P',2.6,[(342.75,199.5),(346.25,199.5),(349.75,199.5),
       (354.6,199.5),(363.5,199.5),(370.5,199.5),(373,197),(373,167)]),
 ('BANK_D',2.0,[(342.75,211.5),(346.25,211.5),(349.75,211.5),(351.36,211.5),(354.6,214.74)]),
 ('BANK_D',2.0,[(346.25,211.5),(346.25,214.7),(345.45,215.5)]),('SEC_GND',2.6,[(373,217),(373,227)]),
 ('SEC_GND',2.6,[(363.5,214.5),(363.5,227)]),('SEC_GND',2.6,[(345.45,227),(345.45,230.5)])]


def schematic(s):
    s=one(s,"PARALLEL DISCHARGE PATHS","SEPARATE CAPACITOR BLEEDS")
    s=one(s,'(paper "User" 1010 1500)','(paper "User" 1010 1590)')
    s=one(s,'(xy 519.43 53.34) (xy 519.43 76.2)','(xy 519.43 66.04) (xy 519.43 76.2)')
    s,n=re.subn(r'\n\t\(junction\n\t\t\(at 519\.43 53\.34\).*?\n\t\)','',s,flags=re.S)
    require(n==1,'C35 junction')
    for ref in ('C35','C36'):
        val,pn,maker,spec=DATA[ref]
        i=s.index(f'(property "Reference" "{ref}"')
        j=s.index('(pin "1"',i)
        part=one(s[i:j],'"2u2 630V"',f'"{val}"')
        part=one(part,'"B32774P6225J000"',f'"{pn}"')
        part=one(part,'"PA:C_Rect_L31.5mm_W13.0mm_P27.50mm_MKS4"',f'"Bank:{spec[0]}"')
        if ref in CODES:
            part+=f'(property "LCSC" "{CODES[ref]}"(at 534.67 78.74 0)(hide yes)(effects(font(size 1 1))))\n'
        s=s[:i]+part+s[j:]
    new=[]
    def note(content,x,y,height):
        new.append(f'(text "{content}"(exclude_from_sim no)(at {x} {y} 0)(effects(font(size {height} {height}))(justify left))(uuid "{uid(content)}"))')
    def label(key,net,x,y,angle=0):
        just='right' if angle else 'left'
        new.append(f'(label "{net}"(at {x} {y} {angle})(effects(font(size 1.2 1.2))(justify {just} bottom))(uuid "{uid(key)}"))')
    s,n=re.subn(r'\n\t\(wire\n\t\t\(pts\s+\(xy 441\.96 129\.54\) \(xy 441\.96 144\.78\).*?\n\t\)','',s,flags=re.S)
    require(n==1,'Bleed feed')
    label('Damp R44','BANK_D',441.96,144.78)
    label('Damp C35','BANK_D',519.43,66.04)
    note('See damping network below',504,62,1.07)
    note('R4D   /   Output damping   /   ENGINEERING HOLD',42,1497,3.1)
    note('C36 is directly on OUT_P. C35 stores energy on BANK_D. R41-R43 bleed OUT_P. R44-R46 bleed BANK_D.',170,1521,2)
    note('D206 conducts toward C35 during charge. Three parallel resistors dissipate energy during return.',170,1534,2)
    note('No safety isolation. No change to the independent interruption requirement. Do not populate inhibits.',170,1547,2)
    for ix,ref in enumerate(['R156','R157','R158','D206']):
        val,pn,maker,spec=DATA[ref]
        y=round(1518.92+ix*13.97,2)
        x=87.63
        symbol,rot,dx=('Device:D',180,3.81) if ref=='D206' else ('Device:R_Small',90,2.54)
        def field(name,value,yy,hide=False):
            return f'(property "{name}" "{value}" (at {x} {yy} {0 if ref=="D206" else 90})'+('(hide yes)' if hide else '')+'(effects(font(size 1.25 1.25))))'
        tags=field('Reference',ref,round(y-3.81,2))+field('Value',val,round(y+3.81,2))
        tags+=field('Footprint','Bank:'+spec[0],y,True)+field('Manufacturer',maker,y,True)+field('MPN',pn,y,True)
        if ref in CODES:
            tags+=field('LCSC',CODES[ref],y,True)
        new.append(f'''(symbol(lib_id "{symbol}")(at {x} {y} {rot})(unit 1)(exclude_from_sim no)
(in_bom yes)(on_board yes)(in_pos_files yes)(dnp no)(uuid "{uid('Damp'+ref)}")
{tags}(pin "1"(uuid "{uid('Damp'+ref+'1')}"))(pin "2"(uuid "{uid('Damp'+ref+'2')}"))
(instances(project "{NAME}"(path "/33f61d2f-1d38-5e1d-93f3-fb4059e67918"(reference "{ref}")(unit 1)(variant(name "FIT-HOLD")(dnp yes))))))''')
        for side,n,xx in [(1,'OUT_P',71.12),(2,'BANK_D',104.14)]:
            u=round(x+(-dx if side==1 else dx),2)
            new.append(f'(wire(pts(xy {xx} {y})(xy {u} {y}))(stroke(width 0.2)(type default))(uuid "{uid(ref+" w"+n)}"))')
            label(ref+' l'+n,n,xx,y,180 if side==1 else 0)
    return s[:s.rindex(')')]+'\n'.join(new)+'\n)\n'


def footprint(ref,lib=False,paths=None, *, data=DATA, at=AT, pins=PINS, codes=CODES):
    val,pn,maker,spec=data[ref]
    name,w,length,h,pitch,hole,size,lead=spec
    diode=spec[0].startswith("D_UF5408")
    x,y,angle=at[ref]
    rotation=0 if lib else angle%360
    def token(label):
        return f'(uuid "{uid("Bank."+ref+label)}")'
    if lib:
        init=f'(footprint "{name}" (version 20260206)(generator "pcbnew")(layer "F.Cu")'
    else:
        init=f'(footprint "Bank:{name}"(layer "F.Cu"){token("fp")}(at {x} {y} {angle})'
    def prop(key,value,point,layer='F.Fab',hide=True):
        return f'(property "{key}" "{value}" (at {point} 0)(layer "{layer}")'+('(hide yes)' if hide else '')+token(key)+'(effects(font(size 1.05 0.94)(thickness 0.15))))'
    pos={"C35":"18.7 0","R156":"-5 0","R158":"-5 0","R157":"-3 0"}.get(ref,"18.79 0" if diode else "-3.55 0")
    init+=prop('Reference','REF**' if lib else ref,pos,'F.SilkS',False)
    init+=prop('Value',name if lib else val,'0 0')
    init+=prop('Datasheet','','0 0')+prop('Description','','0 0')
    if not lib:
        init+=prop('MPN',pn,'0 0')+prop('Manufacturer',maker,'0 0')
        if ref in codes:
            init+=prop('LCSC',codes[ref],'0 0')
        symbol=paths[ref] if ref in paths else uid('Damp'+ref)
        init+=f'(path "/33f61d2f-1d38-5e1d-93f3-fb4059e67918/{symbol}")'
    init+='(attr through_hole'+('' if lib else ' exclude_from_pos_files')+')'
    start,end=(pitch-length)/2,(pitch+length)/2
    for layer,margin,line in [('F.Fab',0,.12),('F.SilkS',.11,.15),('F.CrtYd',.28,.05)]:
        a,b=start-margin,end+margin
        if layer=='F.CrtYd':
            a=min(a,-size/2-margin)
            b=max(b,pitch+size/2+margin)
        z=w/2+margin
        init+=f'(fp_rect(start {a:.3f} {-z:.3f})(end {b:.3f} {z:.3f})(stroke(width {line})(type solid))(fill no)(layer "{layer}"){token(layer)})'
    if diode:
        for i in range(3):
            off=start+.5+i*.24
            init+=f'(fp_line(start {off:.3f} -2.55)(end {off:.3f} 2.55)(stroke(width .24)(type solid))(layer "F.SilkS"){token("band"+str(i))})'
    for pin,xx in enumerate([0,pitch],1):
        shape='rect' if diode and pin==1 else 'circle'
        init+=f'(pad "{pin}" thru_hole {shape}(at {xx} 0 {rotation})(size {size} {size})(drill {hole})(layers "*.Cu" "*.Mask")(remove_unused_layers no)'
        if not lib:
            init+=f'(net "/{pins[ref][pin-1]}")'
            if diode:
                init+='(pinfunction "'+('K' if pin==1 else 'A')+'")'
            init+='(pintype "passive")'
        init+=token(str(pin))+')'
    if not lib:
        init+='(variant(name "FIT-HOLD")(dnp yes))'
    return init+'(embedded_fonts no)(model "$'+'{KIPRJMOD}/models/'+name+'.step"(offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0))))'


def routing():
    for net,width,nodes in CHAINS:
        for a,b in zip(nodes,nodes[1:]):
            yield net,(*a,*b),width


def board(s):
    paths={}
    def replace(m):
        obj=m[0]
        ref=re.search(r'\(property "Reference" "([^"]+)"',obj)[1]
        if ref in ('C35','C36'):
            paths[ref]=re.search(r'\(path "/[^/]+/([^"]+)"',obj)[1]
            return ''
        if ref=='R44':
            return update_pads(obj,{'1':'BANK_D'},ref)
        if ref=='D8':
            return one(obj,'(at 371 197 -90)','(at 373 197 -90)')
        return obj
    s=re.sub(r'\n\t\(footprint ".*?\n\t\)',replace,s,flags=re.S)
    require(len(paths)==2,'Old bank')
    removed=[]
    def drop(m):
        obj=m[0]
        n=re.search(r'\(net "/([^"]+)"',obj)
        if n and n[1] in ('OUT_P','SEC_GND'):
            xy=tuple(float(a) for a in re.search(r'\(start ([\d.]+) ([\d.]+)\)\s+\(end ([\d.]+) ([\d.]+)\)',obj).groups())
            if (n[1],xy) in OLD:
                removed.append((n[1],xy))
                return ''
        return obj
    s=re.sub(r'\n\t\(segment\n.*?\n\t\)',drop,s,flags=re.S)
    require(sorted(removed)==sorted(OLD),'Trace set')
    objs=[footprint(ref,paths=paths) for ref in DATA]
    # Board-side polarity and capacitance marks remain visible after insertion.
    for key,x,y in [('K',358.05,214.74),('1u',346.25,236.25),('220n',363.5,218.8)]:
        objs.append(f'(gr_text "{key}" (at {x} {y} 0)(layer "F.SilkS")(uuid "{uid("bankmark"+key)}")(effects(font(size 1.1 1.0)(thickness 0.18))))')
    for net,(x,y,u,v),width in routing():
        objs.append(f'(segment(start {x} {y})(end {u} {v})(width {width})(layer "F.Cu")(net "/{net}")(uuid "{uid(("R4D",net,x,y,u,v))}"))')
    return s.replace('\n\t(segment','\n\t'+'\n\t'.join(objs)+'\n\t(segment',1)


def rules(s):
    s,n=re.subn(r"([AB]\.NetName) == '/OUT_P'",lambda m:"("+m[0]+" || "+m[1]+" == '/BANK_D')",s)
    require(n>=10,'Bank clearance inheritance')
    return s


def project(folder):
    folder.mkdir(exist_ok=True)
    def table(s):
        return s[:s.rindex(')')]+'(lib (name "Bank")(type "KiCad")(uri "$'+'{KIPRJMOD}/Bank.pretty")(options "")(descr "R4D output network")))\n'
    files=[]
    for template,transform in [('sch',schematic),('pcb',board),('dru',rules),('pro',str),
            ('.backplane.json',str),('fp-lib-table',table),('sym-lib-table',str)]:
        name=PREVIOUS+'.kicad_'+template if len(template)==3 else template
        data=(PARENT/name).read_text().replace('R4S','R4D')
        out=folder/name.replace('R4S','R4D')
        out.write_text(transform(data))
        files.append(out)
    (folder/'Bank.pretty').mkdir(exist_ok=True)
    for ref in ('C35','C36','R156','D206'):
        dest=folder/'Bank.pretty'/(DATA[ref][3][0]+'.kicad_mod')
        dest.write_text(footprint(ref,lib=True)+'\n')
        files.append(dest)
    return files


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory(dir=ROOT) as d:
        folder=Path(d)
        paths=project(folder)
        for source,cmd in [(paths[0],['sch','erc']),(paths[1],['pcb','drc','--save-board','--refill-zones','--schematic-parity'])]:
            subprocess.run(['kicad-cli',*cmd,source,'--severity-all','--exit-code-violations','-o',folder/'checks.txt'],check=True)
        for p in paths:
            dest=DEST/p.relative_to(folder)
            if args.write:
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(p,dest)
            else:
                require(p.read_bytes()==dest.read_bytes(),'Stale '+p.name)
    print('R4D CAD reproduced. HOLD.')
