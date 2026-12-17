"""R4M assembly review. Preserve R4P nets and add reference marks and a lot field."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from parts import ROOT,require
import protect_board as parent
from protect_board import DATA,AT,CODES,PRECISION,FILTERS,SENSE
from guard_board import fresh,one,uid

DEST=ROOT/'R4M'
NAME='PlasmaBridge_R4M'
SCH=DEST/(NAME+'.kicad_sch')
PCB=DEST/(NAME+'.kicad_pcb')
OUT=DEST/'review'
LOCAL={'FID4':(14.5,37.25),'FID5':(33.5,51.75)}
BOX=(52,40,62.5,70)
PINS={'J118':(182.75,218),'J120':(218,158),'J121':(165.5,190),'J122':(122,162.5)}
LIB='Local_1mm_Mask3mm'


def local_part(obj):
    return one(one(obj,'Fiducial_1mm_Mask3mm',LIB),'pad_prop_fiducial_glob','pad_prop_fiducial_loc')


def board(s):
    i=s.index('(property "Reference" "R51"')
    j=s.index('(property "Value"',i)
    text=one(s[i:j],'(at 0 2.862143 0)','(at 0 1.56 90)')
    s=s[:i]+text+s[j:]
    i=s.index('(property "Reference" "FID1"')
    orig=s[s.rindex('\n\t(footprint',0,i):s.index('\n\t)',i)+3]
    marks=[]
    for ref,(x,y) in LOCAL.items():
        obj=fresh(orig,'local.'+ref).replace('PA:Fiducial_1mm_Mask3mm','Bank:'+LIB)
        obj=local_part(one(obj,'(at 18 14)',f'(at {x} {y})'))
        marks.append(one(obj,'"FID1"',f'"{ref}"'))
    def mark(txt,x,y,angle=0,size=1):
        marks.append(f'(gr_text "{txt}"(at {x} {y} {angle})(layer "F.SilkS")(uuid "{uid(("mfg",txt,x,y))}")(effects(font(size {size} {size})(thickness .17))))')
    def frame(name,a,b,c,d):
        marks.append(f'(gr_rect(start {a} {b})(end {c} {d})(stroke(width 0.2)(type solid))(fill no)(layer "F.SilkS")(uuid "{uid("mfg"+name)}"))')
    frame('identity',*BOX)
    mark('R4M   /   LOT + SERIAL',64.5,55,90)
    mark('NO LINK',377.5,141,90)
    frame('block31',16.68,72.2,20.12,87.8)
    frame('block201',178,330.7,190,337.3)
    frame('block211',146.48,290.36,155.17,295.64)
    for ref,(x,y) in PINS.items():
        # Pin-one legends face the signal row. Do not mark the mechanical anchor pads.
        mark('1',x,round(y+(4.85 if ref=='J122' else -4.47 if ref=="J121" else -4.65),3))
    return s.replace('\n\t(segment','\n\t'+'\n\t'.join(marks)+'\n\t(segment',1)


def schematic(s):
    txt='GROUND REVIEW ONLY   /   No OSCAR power or sensor interface. FID4 and FID5 are board-only local targets. Serial field on front.'
    note=f'(text "{txt}"(exclude_from_sim no)(at 170 1662 0)(effects(font(size 2 2))(justify left))(uuid "{uid(txt)}"))'
    return s[:s.rindex(')')]+note+'\n)\n'


def project(dest):
    dest.mkdir(exist_ok=True)
    files=[]
    for name,fn in [('sch',schematic),('pcb',board),('dru',str),('pro',str),
                    ('.backplane.json',str),('fp-lib-table',str),('sym-lib-table',str)]:
        src=parent.DEST/(parent.NAME+'.kicad_'+name if len(name)==3 else name)
        target=dest/src.name.replace('R4P','R4M')
        target.write_text(fn(src.read_text().replace('R4P','R4M')))
        files.append(target)
    for sub in ('Bank.pretty','models'):
        (dest/sub).mkdir(exist_ok=True)
        for p in (parent.DEST/sub).glob('*'):
            q=dest/sub/p.name
            shutil.copyfile(p,q)
            files.append(q)
    path=dest/'Bank.pretty'/(LIB+'.kicad_mod')
    template=(ROOT/'PA.pretty/Fiducial_1mm_Mask3mm.kicad_mod').read_text()
    path.write_text(local_part(template.replace('(property "Value" "Fiducial_1mm_Mask3mm"',f'(property "Value" "{LIB}"')))
    return files+[path]


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory(dir=ROOT) as tmp:
        folder=Path(tmp)
        files=project(folder)
        for p,cmd in [(files[0],['sch','erc']),(files[1],['pcb','drc','--save-board','--refill-zones','--schematic-parity'])]:
            report=folder/'checks.txt'
            check=subprocess.run(['kicad-cli',*cmd,p,'--severity-all','--exit-code-violations','-o',report])
            if check.returncode:
                if report.exists():
                    print(report.read_text()[:12000])
                check.check_returncode()
        for p in files:
            dest=DEST/p.relative_to(folder)
            if args.write:
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(p,dest)
            else:
                require(p.read_bytes()==dest.read_bytes(),'Stale '+p.name)
    print('R4M CAD and checks reproduced. HOLD.')
