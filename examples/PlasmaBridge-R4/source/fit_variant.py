"""Deterministic KiCad 10 variant for an unpowered assembly review only."""
import re
from parts import ROOT, require, DNP

NAME = 'FIT-HOLD'
KEEP = frozenset('J3 J8 J118 J120 J121 J122 SW1 SW2 SW3 U4'.split())
PROTECTED = set('C35 C36 C201 L1 T1 T2 T321 T341 T361 Q1 Q2 Q3 Q4 Q201 Q321 Q341 Q361 U1 U2 U5 U205'.split())
TAG = '(variant (name "FIT-HOLD") (dnp yes))'
LISTING = '(variant (name "FIT-HOLD") (field (name "LCSC") (value "C495548")))'
HEADER = '(variant (name "FIT-HOLD") (description "Unpowered assembly study only. No order, power or programming."))'
ACTIVE = ('SMT','THT','Magnetic subassembly','Finished choke')


def transform(pcb, sch):
    require(NAME not in pcb and NAME not in sch, 'Expected pre-fit RFQ project')
    # Use the CAD itself so regeneration from R3 does not depend on a prebuilt R4 BOM.
    # fit_review independently checks the 307 omissions and 54 non-BOM features.
    pieces=pcb.split('\n\t(footprint "')
    refs={re.search(r'\(property "Reference" "([^"]+)"',p)[1] for p in pieces[1:]}
    omit=refs-KEEP-DNP-{'FID1','FID2','FID3'}
    require(len(refs)==381 and len(omit)==361 and PROTECTED<=omit,'Unexpected fit population')
    marks={ref:TAG for ref in omit}
    marks['J122']=LISTING
    # Use instance paths for the single-sheet schematic. Retain existing DNP flags
    # and inherited position/BOM exclusions on the board and on the symbols.
    changes=[]
    for m in re.finditer(r'\(reference "([^"]+)"\)\s*\(unit 1\)',sch):
        ref=m[1]
        if ref in marks:
            changes.append((m.end(),ref))
    require(len(changes)==len(marks) and {r for i,r in changes}==marks.keys(),'Symbol instance mismatch')
    for pos,ref in reversed(changes):
        sch=sch[:pos]+marks[ref]+sch[pos:]
    require(len(pieces)==382,'Unexpected board structure')
    pieces[0]=pieces[0].replace('(variants (variant (name "RFQ-HOLD")',
                               '(variants '+HEADER+' (variant (name "RFQ-HOLD")')
    seen=set()
    for i in range(1,len(pieces)):
        block=pieces[i]
        ref=re.search(r'\(property "Reference" "([^"]+)"',block)[1]
        if ref in marks:
            pos=block.index('(embedded_fonts no)')
            require(pos<block.index('\n\t)'),ref+' footprint scope')
            pieces[i]=block[:pos]+marks[ref]+'\n\t\t'+block[pos:]
            seen.add(ref)
    require(seen==marks.keys(),'Missing PCB variant entries')
    return '\n\t(footprint "'.join(pieces),sch


def install_fit():
    paths=[ROOT/f'PlasmaBridge_R4.kicad_{s}' for s in ('pcb','sch')]
    pcb,sch=(p.read_bytes().decode() for p in paths)
    new=transform(pcb,sch)
    for path,content in zip(paths,new):
        path.write_bytes(content.encode())


if __name__=='__main__':
    install_fit()
