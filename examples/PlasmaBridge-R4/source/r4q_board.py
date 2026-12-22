"""Generate the inhibited R4Q board and schematic from R4N. No CAM release."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import r4n_board as prior
from guard_board import fresh,one,uid,update_pads
from parts import ROOT,require

DEST=ROOT/'R4Q'
OUT=DEST/'review'
NAME='PlasmaBridge_R4Q'
PCB=DEST/(NAME+'.kicad_pcb')
SCH=DEST/(NAME+'.kicad_sch')
BLEEDS={'R159':(347.85,112.5),'R160':(354,112.5),'R161':(360.15,112.5)}
DIODES={'D207':(341.6,102.5),'D208':(366.4,102.5)}
DATA,CODES=prior.DATA,prior.CODES
AT={**prior.AT,**{ref:(x,y,-90) for ref,(x,y) in DIODES.items()}}
SENSE,PRECISION,FILTERS=prior.SENSE,prior.PRECISION,prior.FILTERS
PART='HVC4020V3303FET'


def schematic(s):
    s=one(s,'(paper "User" 1010 1790)','(paper "User" 1010 1890)')
    i=s.index('(symbol(lib_id "Device:R_Small")(at 87.63 1518.92')
    j=s.index('(symbol(lib_id "Device:R_Small")(at 87.63 1532.89',i)
    template=s[i:j]
    notes=[
        'R4Q   /   Passive discharge on LOAD_P   /   ENGINEERING HOLD',
        'Three parallel resistors discharge the downstream board land to the shared return.',
        'No galvanic isolation. No access to a disconnected cable or a separately trapped terminal.',
        'Keep J123 and J124 unterminated. Independent interruption and protection are still required.',
        'The numerical study does not qualify voltage, pulse, leakage, insulation or temperature.']
    extra=[]
    for k,note in enumerate(notes):
        x,h=(170,2) if k else (42,3)
        extra.append(f'(text "{note}"(exclude_from_sim no)(at {x} {1790+15*k} 0)(effects(font(size {h} {h}))(justify left))(uuid "{uid(note)}"))')
    for k,ref in enumerate(BLEEDS):
        obj=fresh(template,ref)
        for a,b in [('R156',ref),('220R 1W','330k'),('Bank:R_PR01_P12','SMD6:R_4020_10251Metric'),
                    ('PR01000102200FA100',PART),('Vishay','Ohmite'),('OUT_P','LOAD_P'),('BANK_D','SEC_GND')]:
            require(a in obj,'Missing '+a)
            obj=obj.replace(a,b)
        for v in [1515.11,1518.92,1522.73]:
            obj=obj.replace(str(v),str(round(v+292.1+15.24*k,2)))
        extra.append(obj)
    return s[:s.rindex(')')]+'\n'.join(extra)+'\n)\n'


def board(s):
    # Clear space for the three parallel paths within the existing diode pair.
    for x,xx in [(343.5,341.6),(364.5,366.4)]:
        for tag,y in [('at',102.5),('start',102.5),('start',122.82),('end',132)]:
            s=one(s,f'({tag} {x} {y}',f'({tag} {xx} {y}')
    for a,b in [('end 364.5 102.5','end 366.4 102.5'),('end 368 106','end 368 104.1'),
                ('start 368 106','start 368 104.1'),('at 354.5 107 0','at 354.5 98.3 0'),
                ('at 354.5 113 0','at 354.5 126.6 0'),('at 340.3 102.5 0','at 338.4 102.5 0'),
                ('at 361.25 102.5 0','at 363.15 102.5 0')]:
        s=one(s,'('+a+')','('+b+')')
    i=s.index('(property "Reference" "R41"')
    template=s[s.rindex('\n\t(footprint',0,i):s.index('\n\t)',i)+3]
    extra=[]
    for ref,(x,y) in BLEEDS.items():
        obj=fresh(template,ref)
        obj=one(obj,'(at 302.4 204.3125 -90)',f'(at {x} {y} -90)')
        obj=one(obj,'(at -7.486288 0 0)','(at 7.7 0 0)')
        obj=one(obj,'"R41"',f'"{ref}"')
        obj=one(obj,'6413d2c3-3b44-5e30-aa9e-c2e9b155d5bc',uid(ref+uid('DampR156')))
        extra.append(update_pads(obj,{'1':'LOAD_P','2':'SEC_GND'},ref))
        for net,start,end in [('LOAD_P',102.5,y-4.8125),('SEC_GND',y+4.8125,132)]:
            extra.append(f'(segment(start {x} {start})(end {x} {end})(width 0.8)(layer "F.Cu")(net "/{net}")(uuid "{uid(("R4Q",ref,net))}"))')
    return s.replace('\n\t(segment','\n\t'+'\n\t'.join(extra)+'\n\t(segment',1)


def project(folder):
    outputs=[]
    for suffix,fn in [('sch',schematic),('pcb',board),('pro',str),('dru',str),
                      ('.backplane.json',str),('fp-lib-table',str),('sym-lib-table',str)]:
        src=prior.DEST/(prior.NAME+'.kicad_'+suffix if len(suffix)==3 else suffix)
        target=folder/src.name.replace('R4N','R4Q')
        target.write_text(fn(src.read_text().replace('R4N','R4Q')))
        outputs.append(target)
    for sub in ('models','Bank.pretty'):
        (folder/sub).mkdir()
        for src in (prior.DEST/sub).glob('*'):
            outputs.append(Path(shutil.copyfile(src,folder/sub/src.name)))
    return outputs


def build(write):
    with TemporaryDirectory(dir=ROOT) as tmp:
        folder=Path(tmp)
        files=project(folder)
        for src,cmd in [(files[0],['sch','erc']), (files[1],['pcb','drc','--save-board','--refill-zones','--schematic-parity'])]:
            report=folder/'report.txt'
            result=subprocess.run(['kicad-cli',*cmd,src,'--severity-all','--exit-code-violations','-o',report],cwd=folder)
            if result.returncode and report.exists():
                print(report.read_text())
            result.check_returncode()
        for path in files:
            target=DEST/path.relative_to(folder)
            if write:
                target.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(path,target)
            else:
                require(target.read_bytes()==path.read_bytes(),'Regenerate '+str(target))
    print('R4Q CAD checked. HOLD.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    build(cli.parse_args().write)
