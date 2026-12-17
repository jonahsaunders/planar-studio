"""Unpowered clearance study of the bank area with maximum body envelopes."""
import argparse
from itertools import combinations
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import FreeCAD as App
import Part
import pcbnew as k
from parts import ROOT,require,save
from damped_board import DATA,RECT,AXIAL,PCB,OUT,DEST

V=App.Vector
Z=V(0,0,1)
X=V(1,0,0)
FOLDER=DEST/'models'


def envelope(spec):
    name,w,l,h,pitch,hole,diameter,lead=spec
    radius=lead/2
    if spec in (RECT,AXIAL):
        # Bent leads are simple perpendicular segments with an overlapping
        # corner in the envelope. Bend tooling and creepage need vendor review.
        level=w/2+1.
        body=Part.makeCylinder(w/2,l,V((pitch-l)/2,0,level),X)
        if spec==RECT:
            at=(pitch-l)/2+.8
            # Narrow recessed band near cathode. The adjacent full diameter is retained.
            body=body.cut(Part.makeCylinder(w/2+.1,.55,V(at,0,level),X))
            body=body.fuse(Part.makeCylinder(w/2-.06,.55,V(at,0,level),X))
        for x,sign in [(0,1),(pitch,-1)]:
            body=body.fuse(Part.makeCylinder(radius,(pitch-l)/2+.1,V(x,0,level),V(sign,0,0)))
            body=body.fuse(Part.makeSphere(radius,V(x,0,level),Z,-90,90))
            body=body.fuse(Part.makeCylinder(radius,level+3.5,V(x,0,-3.5)))
    else:
        body=Part.makeBox(l,w,h,V((pitch-l)/2,-w/2,.5))
        for x in [0,pitch]:
            body=body.fuse(Part.makeCylinder(radius,4.1,V(x,0,-3.5)))
    require(body.isValid() and len(body.Solids)==1,'Invalid body '+name)
    return body


def export(s,file):
    s.exportStep(str(file))
    text=file.read_text()
    text=re.sub(r"'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d'","'2026-12-17T00:00:00'",text)
    file.write_text(re.sub(r'[ \t]+\n','\n',text))
    read=Part.read(str(file))
    require(read.isValid() and len(read.Solids)==len(s.Solids) and abs(read.Volume-s.Volume)<.001,
            'STEP round trip '+file.name)
    return read


def run(tmp):
    shapes={}
    for spec in sorted(set(values[3] for values in DATA.values())):
        shapes[spec]=export(envelope(spec),tmp/(spec[0]+'.step'))
    pcb=k.LoadBoard(str(PCB))
    fps={f.GetReference():f for f in pcb.GetFootprints()}
    parts={}
    leads=[]
    # Top at Z=0, drawing x positive to the right and drawing y downward.
    # This cropped slab preserves all component bores in the study rectangle.
    sheet=Part.makeBox(82,104,2,V(305,-236,-2))
    for ref,f in fps.items():
        for p in f.Pads():
            x,y=k.ToMM(p.GetPosition())
            diameter=k.ToMM(p.GetDrillSize().x)
            if diameter and 305<x<387 and 132<y<236:
                sheet=sheet.cut(Part.makeCylinder(diameter/2,4,V(x,-y,-3)))
        if ref not in DATA and ref!='D8':
            continue
        if ref=='D8':
            obj=Part.read(str(ROOT/'models/30KPA.step'))
        else:
            spec=DATA[ref][3]
            obj=shapes[spec].copy()
            pitch,hole,diameter,lead=spec[4:]
            # Pitch mismatch can use clearance at both ends for centered insertion.
            pitch_tol=.4 if ref.startswith('C') else 0
            for pad in sorted(f.Pads(),key=lambda p:p.GetNumber()):
                x,y=k.ToMM(pad.GetPosition())
                require(k.ToMM(pad.GetDrillSize().x)==hole,ref+' drill mismatch')
                leads.append(dict(ref=ref,pin=pad.GetNumber(),x=x,y=y,net=pad.GetNetname(),hole_mm=hole,
                     max_lead_mm=lead,radial_gap_mm=round((hole-lead)/2,4),
                     assumed_pitch_error_mm=pitch_tol,remaining_radial_mm=round((hole-lead-pitch_tol)/2,4),
                     review='Forming unverified' if not pitch_tol else 'Before drill and registration errors'))
        obj.rotate(V(),Z,f.GetOrientationDegrees())
        x,y=k.ToMM(f.GetPosition())
        obj.translate(V(x,-y,0))
        parts[ref]=obj
    parts['L1']=Part.makeCylinder(25.4,38.1,V(338,-167,0)).cut(Part.makeCylinder(2.4,40,V(338,-167,-1)))
    for x in (320.22,355.78):
        parts['L1']=parts['L1'].fuse(Part.makeCylinder(.61,3.7,V(x,-167,-3.5)))
    require(len(parts)==8 and len(leads)==12,'Bank model coverage')
    for r,part in parts.items():
        require(part.isValid() and abs(part.common(sheet).Volume)<1e-6,'Board collision '+r)
    for row in leads:
        x,y=row['x'],row['y']
        require(parts[row['ref']].isInside(V(x,-y,-1),.0001,True),'Pin center '+row['ref'])
    pairs=[]
    for a,b in combinations(sorted(parts),2):
        dist=parts[a].distToShape(parts[b])[0]
        require(dist>0,'Body collision '+a+' '+b)
        pairs.append(dict(first=a,second=b,gap_mm=round(dist,5),
                          after_two_025mm_shifts_mm=round(dist-.5,5),status='HOLD'))
    save(tmp/'body-gaps.csv',sorted(pairs,key=lambda r:r['gap_mm']))
    save(tmp/'lead-fit.csv',sorted(leads,key=lambda r:(r['ref'],r['pin'])))
    export(Part.Compound([sheet]+[parts[n] for n in sorted(parts)]),tmp/'R4D-bank-HOLD.step')
    print('Minimum modeled body gap',min(r['gap_mm'] for r in pairs),'mm')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory() as d:
        tmp=Path(d)
        run(tmp)
        for p in tmp.iterdir():
            path=(FOLDER if p.suffix=='.step' and not p.name.startswith('R4D') else OUT)/p.name
            if args.write:
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(p.read_bytes())
            elif p.suffix=='.step':
                a,b=(Part.read(str(v)) for v in (p,path))
                def signature(s):
                    return sorted(tuple(round(v,5) for v in (*list(body.CenterOfMass),body.Volume,
                         body.Area,body.BoundBox.XLength,body.BoundBox.YLength,body.BoundBox.ZLength)) for body in s.Solids)
                require(signature(a)==signature(b),'STEP drift '+p.name)
            else:
                require(p.read_bytes()==path.read_bytes(),'Fit drift '+p.name)
