"""R4P review only. Preserve the damped bank and interrupt the positive output path."""
from pathlib import Path
import argparse
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from parts import require,ROOT
import damped_board as d
from guard_board import uid,one,fresh,update_pads

DEST=ROOT/'R4P'
NAME='PlasmaBridge_R4P'
SCH=DEST/(NAME+'.kicad_sch')
PCB=DEST/(NAME+'.kicad_pcb')
OUT=DEST/'review'
RECT=('D_UF5408_P20.32',*d.RECT[1:4],20.32,*d.RECT[5:])
DATA={r:(*d.DATA['D206'][:3],RECT) for r in ('D207','D208')}
AT={'D207':(343.5,102.5,-90),'D208':(364.5,102.5,-90),
    'J123':(376,167,0),'J124':(354.5,102.5,0),'J5':(379,122,0)}
CODES={r:d.CODES['D206'] for r in DATA}
PINS={r:('LOAD_P','SEC_GND') for r in DATA}
SENSE=('1n5','GRM1885C1H152JA01D','C162204')
FILTERS=('C211','C212')
PRECISION='RT0805BRD0768KL'
NODES=[(343.5,102.5),(354.5,102.5),(364.5,102.5),(368,106),(368,111),(379,122)]


def routing():
    for a,b in zip(NODES,NODES[1:]):
        yield 'LOAD_P',(*a,*b),2.6
    for x in (343.5,364.5):
        yield 'SEC_GND',(x,122.82,x,132),2.6


def sense(s):
    for ref in FILTERS:
        a=s.index(f'(property "Reference" "{ref}"')
        b=s.index('C77026',a)+6
        data=s[a:b]
        for before,after in zip(('Value" "1n"','GRM1885C1H102JA01D','C77026'),
                                ('Value" "1n5"',*SENSE[1:])):
            data=one(data,before,after)
        s=s[:a]+data+s[b:]
    a=s.index('(property "Reference" "R366"')
    b=s.index('UNI-ROYAL',a)+9
    data=one(s[a:b],'0805W8F6802T5E',PRECISION)
    data=one(data,'C17801','')
    data=one(data,'UNI-ROYAL','YAGEO')
    return s[:a]+data+s[b:]


def schematic(s):
    s=sense(s)
    s=one(s,'(paper "User" 1010 1590)','(paper "User" 1010 1690)')
    s=one(s,'J5 / J6      stored energy boundary','J123      stored energy boundary')
    s=one(s,'(property "Reference" "J5"','(property "Reference" "J123"')
    s=one(s,'(reference "J5")','(reference "J123")')
    new=[]
    def note(txt,x,y,h=2):
        new.append(f'(text "{txt}"(exclude_from_sim no)(at {x} {y} 0)(effects(font(size {h} {h}))(justify left))(uuid "{uid(txt)}"))')
    note('R4P   /   OPEN OUTPUT   /   No interrupting module fitted   /   HOLD',42,1595,3)
    note('J123 remains upstream with both divider channels. J124 and J5 are downstream. No onboard link.',170,1614)
    note('J6 shares SEC_GND. No galvanic isolation. D207 and D208 only provide a return for positive load current.',170,1626)
    note('Source cutoff, independent output interruption, energy dissipation and monitoring remain external requirements.',170,1638)
    note('Do not fit links. No fabrication, assembly or power authorization. C211 and C212 revised to 1.5 nF.',170,1650)
    for ix,ref in enumerate(['D207','D208','J124','J5']):
        diode=ref in DATA
        val,pn,maker,spec=DATA[ref] if diode else ('LOAD_P','1.5 mm2 tinned','Harness',None)
        y=round(1614.17+ix*16.51,2)
        x=90.17
        symbol='Device:D' if diode else 'Connector_Generic:Conn_01x01'
        fp='Bank:'+spec[0] if diode else 'PA:SolderWire-1.5sqmm_1x01_D1.7mm_OD3.9mm'
        def prop(key,value,off=0):
            hide='(hide yes)' if off==0 else ''
            return f'(property "{key}" "{value}"(at {x} {round(y+off,2)} 0){hide}(effects(font(size 1.2 1.2))))'
        tags=prop('Reference',ref,-3.81)+prop('Value',val,3.81)+prop('Footprint',fp)+prop('Manufacturer',maker)+prop('MPN',pn)
        if diode:
            tags+=prop('LCSC',CODES[ref])
        pins=''.join(f'(pin "{n}"(uuid "{uid("P"+ref+str(n))}"))' for n in range(1,3 if diode else 2))
        new.append(f'''(symbol(lib_id "{symbol}")(at {x} {y} {180 if diode else 0})(unit 1)(exclude_from_sim no)
(in_bom {"yes" if diode else "no"})(on_board yes)(in_pos_files yes)(dnp no)(uuid "{uid("Damp"+ref)}")
{tags}{pins}(instances(project "{NAME}"(path "/33f61d2f-1d38-5e1d-93f3-fb4059e67918"(reference "{ref}")(unit 1)(variant(name "FIT-HOLD")(dnp yes))))))''')
        for net,a,b in ([('SEC_GND',72.39,86.36),('LOAD_P',107.95,93.98)] if diode else [('LOAD_P',72.39,85.09)]):
            left=a<b
            new.append(f'(wire(pts(xy {a} {y})(xy {b} {y}))(stroke(width 0.2)(type default))(uuid "{uid(ref+net+"wire")}"))')
            new.append(f'(label "{net}"(at {a} {y} {180 if left else 0})(effects(font(size 1.2 1.2))(justify {"right" if left else "left"} bottom))(uuid "{uid(ref+net+"lbl")}"))')
    return s[:s.rindex(')')]+'\n'.join(new)+'\n)\n'


def shape(ref,lib=False):
    return d.footprint(ref,lib=lib,paths={},data=DATA,at=AT,pins=PINS,codes=CODES).replace("18.79 0","24.1 0")


def board(s):
    s=sense(s)
    s=one(s,'J5   OUT+','J123 BANK')
    i=s.index('(property "Reference" "J5"')
    a,b=s.rindex('\n\t(footprint',0,i),s.index('\n\t)',i)+3
    orig=s[a:b]
    s=s[:a]+one(orig,'"J5"','"J123"')+s[b:]
    objs=[shape(ref) for ref in DATA]
    for ref in ('J124','J5'):
        x,y,_=AT[ref]
        obj=fresh(orig,'Port'+ref)
        obj=one(obj,'(at 376 167)',f'(at {x} {y})')
        obj=one(obj,'"J5"',f'"{ref}"')
        obj=one(obj,'"OUT_P"','"LOAD_P"')
        obj,n=re.subn(r'(\(path "/[^/"]+/)[^"]+',lambda m:m[1]+uid('Damp'+ref),obj)
        require(n==1,'Harness path')
        objs.append(update_pads(obj,{'1':'LOAD_P'},ref))
    for key,x,y in [('J124',354.5,107),('J5 LOAD+',379,126.6),('OPEN  /  HOLD',354.5,113),
                    ('K',340.3,102.5),('K',361.25,102.5)]:
        objs.append(f'(gr_text "{key}"(at {x} {y} 0)(layer "F.SilkS")(uuid "{uid("port"+key+str(x))}")(effects(font(size 1.05 .93)(thickness .17))))')
    for net,(x,y,u,v),width in routing():
        objs.append(f'(segment(start {x} {y})(end {u} {v})(width {width})(layer "F.Cu")(net "/{net}")(uuid "{uid(("R4P",net,x,y,u,v))}"))')
    return s.replace('\n\t(segment','\n\t'+'\n\t'.join(objs)+'\n\t(segment',1)


def rules(s):
    s,n=re.subn(r"([AB]\.NetName) == '/OUT_P'",lambda m:"("+m[0]+" || "+m[1]+" == '/LOAD_P')",s)
    require(n>=10,'Secondary clearance inheritance')
    return s


def project(folder):
    folder.mkdir(exist_ok=True)
    files=[]
    for template,transform in [('sch',schematic),('pcb',board),('dru',rules),('pro',str),
            ('.backplane.json',str),('fp-lib-table',str),('sym-lib-table',str)]:
        name=d.NAME+'.kicad_'+template if len(template)==3 else template
        data=(d.DEST/name).read_text().replace('R4D','R4P')
        out=folder/name.replace('R4D','R4P')
        out.write_text(transform(data))
        files.append(out)
    for sub in ['Bank.pretty','models']:
        (folder/sub).mkdir(exist_ok=True)
        for item in sorted((d.DEST/sub).glob('*')):
            target=folder/sub/item.name
            shutil.copyfile(item,target)
            files.append(target)
    mod=folder/'Bank.pretty'/(RECT[0]+'.kicad_mod')
    mod.write_text(shape('D207',True)+'\n')
    return files+[mod]


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory(dir=ROOT) as tmp:
        folder=Path(tmp)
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
    print('R4P CAD reproduced. HOLD.')
