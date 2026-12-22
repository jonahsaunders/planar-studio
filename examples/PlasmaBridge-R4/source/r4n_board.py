"""Inhibited R4N. Regenerate from R4M and check with the existing project rules."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import damped_board as bank
import mfg_board as parent
from guard_board import uid, one
from parts import ROOT, require

DEST = ROOT / 'R4N'
NAME = 'PlasmaBridge_R4N'
PCB = DEST / (NAME+'.kicad_pcb')
SCH = DEST / (NAME+'.kicad_sch')
OUT = DEST / 'review'
DATA = {**parent.DATA,'D209':bank.DATA['D206']}
AT = {**parent.AT,'D209':(338.15,211.5,90)}
CODES = {**parent.CODES,'D209':bank.CODES['D206']}
SENSE,PRECISION,FILTERS = parent.SENSE,parent.PRECISION,parent.FILTERS
MOVED = {'R42':(306.5125,213.25),'R43':(311.325,222.1875),
         'R44':(320.35,204.3125),'R45':(325.1625,213.25),'R46':(329.475,222.1875)}


def schematic(s):
    s=one(s,'(paper "User" 1010 1690)','(paper "User" 1010 1790)')
    s=one(s,'D206 conducts toward C35 during charge.', 'D206 and D209 conduct toward C35 during charge.')
    marks=[]
    for i,content in enumerate((
        'R4N   /   Charge path revision   /   ENGINEERING HOLD',
        'D209 parallels D206. Evaluate each diode for full stress. No current sharing assumed.',
        'The diodes share nodes. A short or common copper failure defeats this redundancy.',
        'The separate load break, independent trip and both active discharge circuits remain external requirements.',
        'Keep J123 and J124 separate. No production or energized test release.')):
        x=42 if not i else 170
        h=3 if not i else 2
        marks.append(f'(text "{content}"(exclude_from_sim no)(at {x} {1695+14*i} 0)(effects(font(size {h} {h}))(justify left))(uuid "{uid(content)}"))')
    # Reuse D206's pin numbering, symbol, component properties and FIT-HOLD exclusion.
    i=s.index('(property "Reference" "D206"')
    start=s.rindex('(symbol(lib_id "Device:D")',0,i)
    end=s.index('(wire(pts',i)
    symbol=s[start:end]
    require('1560.83' in symbol and symbol.count('(symbol(')==1,'Check D206 source')
    for suffix in ('','1','2'):
        symbol=one(symbol,uid('DampD206'+suffix),uid('DampD209'+suffix))
    for a,b in [('1560.83','1732.28'),('1557.02','1728.47'),('1564.64','1736.09'),('D206','D209')]:
        symbol=symbol.replace(a,b)
    marks.append(symbol)
    for net,x,u,rot,align in [('OUT_P',71.12,83.82,180,'right'),('BANK_D',104.14,91.44,0,'left')]:
        marks.append(f'(wire(pts(xy {x} 1732.28)(xy {u} 1732.28))(stroke(width 0.2)(type default))(uuid "{uid("D209 w"+net)}"))')
        marks.append(f'(label "{net}"(at {x} 1732.28 {rot})(effects(font(size 1.2 1.2))(justify {align} bottom))(uuid "{uid("D209 l"+net)}"))')
    return s[:s.rindex(')')]+'\n'.join(marks)+'\n)\n'


def board(s):
    # Reposition the bleeders for diode clearance without changing their connectivity.
    for tag,x,y in [('at',323.7,204.3125),('at',328.5125,213.25),('at',333.325,222.1875),
                    ('start',323.7,209.125),('end',323.7,213.25),
                    ('start',333.325,213.25),('end',333.325,217.375),('start',323.7,199.5)]:
        s=one(s,f'({tag} {x} {y}',f'({tag} {round(x-(3.85 if y in (222.1875,217.375) else 3.35),4)} {y}')
    for tag in ('start','end'):
        s=one(s,f'({tag} 332.2 199.5)',f'({tag} 329 199.5)')
        s=one(s,f'({tag} 342.75 210.05)',f'({tag} 338.15 208.65)')
    s=one(s,'(end 342.75 211.5)\n\t\t(width 0.52)','(end 338.15 211.5)\n\t\t(width 0.52)')
    for tag,x,y in [('at',307.2125,213.25),('at',312.025,222.1875),
                    ('end',302.4,213.25),('start',312.025,213.25),('end',312.025,217.375)]:
        s=one(s,f'({tag} {x} {y}',f'({tag} {round(x-.7,4)} {y}')
    s=one(s,'(at -8.185578 0 0)','(at -8.185578 3 0)')
    s=one(s,'(end 342.75 199.5)\n\t\t(width 0.8)','(end 339.51 196.26)\n\t\t(width 0.8)')
    obj=bank.footprint('D209',paths={},data=DATA,at=AT,
                       pins={'D209':bank.PINS['D206']},codes=CODES)
    extra=[one(obj,'(at 18.79 0 0)','(at 7.62 -4.1 90)'),
           f'(gr_text "K" (at 338.15 214.8 0)(layer "F.SilkS")(uuid "{uid("R4N K")}")(effects(font(size 1.1 1.0)(thickness 0.18))))']
    for net,points in [('OUT_P',[(338.15,196.26),(339.51,196.26),(342.75,199.5)]),
                       ('BANK_D',[(338.15,211.5),(342.15,215.5),(345.45,215.5)])]:
        for (x,y),(u,v) in zip(points,points[1:]):
            extra.append(f'(segment(start {x} {y})(end {u} {v})(width 2)(layer "F.Cu")(net "/{net}")(uuid "{uid(("R4N",net,x,y,u,v))}"))')
    return s.replace('\n\t(segment','\n\t'+'\n\t'.join(extra)+'\n\t(segment',1)


def project(folder):
    folder.mkdir(exist_ok=True)
    files=[]
    for suffix,fn in [('sch',schematic),('pcb',board),('dru',str),('pro',str),
                      ('.backplane.json',str),('fp-lib-table',str),('sym-lib-table',str)]:
        src=parent.DEST/(parent.NAME+'.kicad_'+suffix if len(suffix)==3 else suffix)
        dest=folder/src.name.replace('R4M','R4N')
        dest.write_text(fn(src.read_text().replace('R4M','R4N')))
        files.append(dest)
    for sub in ('Bank.pretty','models'):
        (folder/sub).mkdir(exist_ok=True)
        for src in (parent.DEST/sub).glob('*'):
            files.append(Path(shutil.copyfile(src,folder/sub/src.name)))
    return files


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
    print('R4N CAD checked. HOLD.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    build(cli.parse_args().write)
