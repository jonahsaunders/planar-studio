"""Non-powered interference study. Requires KiCad pcbnew and FreeCAD Part on PYTHONPATH."""
import argparse
from collections import defaultdict
from itertools import combinations, product
import json
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import pcbnew as k
import FreeCAD as App
import Part
from fit_variant import KEEP
from parts import ROOT, require, save

V = App.Vector
OUT = ROOT/'review/fit'
STEP = 'PlasmaBridge-R4-Fit-Gauge-HOLD.step'
CORES = ('T1','T2','T321','T341','T361')
MOUNTS = tuple('H'+str(i+1) for i in range(8))


def xy(p):
    return p.x/1e6,(370000000-p.y)/1e6


def contours(board):
    links=defaultdict(list)
    for d in list(board.GetDrawings())+[d for f in board.GetFootprints() for d in f.GraphicalItems()]:
        if d.GetLayer()==k.Edge_Cuts:
            require(d.GetShape()==k.SHAPE_T_SEGMENT,'Expected straight profile')
            a,b=xy(d.GetStart()),xy(d.GetEnd())
            links[a].append(b)
            links[b].append(a)
    require(len(links)==128 and all(len(v)==2 for v in links.values()),'Open or doubled edge')
    loops=[]
    while links:
        pts=[min(links)]
        while True:
            a,b=sorted(links.pop(pts[-1]))
            q=b if len(pts)>1 and a==pts[-2] else a
            if q==pts[0]:
                break
            pts.append(q)
        require(len(pts)==8,'Expect chamfers')
        loops.append(pts)
    require(len(loops)==16 and max(loops[0])==(390,364),'Unexpected mechanical outline')
    return loops


def slab(pts):
    wire=Part.makePolygon([V(x,y,-2) for x,y in pts+[pts[0]]])
    return Part.Face(wire).extrude(V(0,0,2))


def margin(pts,box,shift):
    """Signed distance to every flat including chamfers. Inward normals point at centroid."""
    x0,y0,x1,y1=box
    cx,cy=(sum(p[i] for p in pts)/len(pts) for i in (0,1))
    answer=math.inf
    for (x,y),(u,v) in zip(pts,pts[1:]+pts[:1]):
        dx,dy=u-x,v-y
        sign=math.copysign(1,dx*(cy-y)-dy*(cx-x))
        for a,b in product((x0-shift,x1+shift),(y0-shift,y1+shift)):
            answer=min(answer,sign*(dx*(b-y)-dy*(a-x))/math.hypot(dx,dy))
    return answer


def core_margins(fps,loops):
    # Project envelopes from verify.py. Evaluate each slot separately, including diagonals.
    used=set()
    for ref in CORES:
        x,y=xy(fps[ref].GetPosition())
        hx,hy,cy,inner=(19.05,51.75,7.175,42.4) if ref in CORES[:2] else (14.25,22.05,4.15,17.35)
        for pole,lo,hi in [('lower',-hy,-inner),('center',-cy,cy),('upper',inner,hy)]:
            mid=y+(lo+hi)/2
            i,=[i for i,p in enumerate(loops) if i and
                min(a for a,b in p)<x<max(a for a,b in p) and min(b for a,b in p)<mid<max(b for a,b in p)]
            require(i not in used,'Duplicate slot')
            used.add(i)
            box=(x-hx,y+lo,x+hx,y+hi)
            gap=margin(loops[i],box,0)
            residual=margin(loops[i],box,.2)-.2
            require(gap>0,'Core interference '+ref)
            yield dict(Ref=ref,Pole=pole,Center_X_mm=x,Center_Y_mm=round(mid,4),
                       Static_mm=round(gap,4),Shift_and_profile_mm=round(residual,4),
                       Status='Review' if residual>0 else 'INTERFERENCE')
    require(len(used)==15,'Unmatched slot')


def model(f):
    m,=f.Models()
    require(all(getattr(m.m_Offset,i)==getattr(m.m_Rotation,i)==0 and getattr(m.m_Scale,i)==1
                for i in 'xyz'),'Unsupported model transform')
    path=ROOT/m.m_Filename.split('}/')[-1]
    if path.suffix.lower()=='.step':
        s=Part.read(str(path))
    else:
        boxes=[]
        data=path.read_text()
        for center,size in re.findall(r'translation\s+([-\d. ]+)\s+children.*?Box\s*\{\s*size\s+([-\d. ]+)\}',data):
            x,y,z,a,b,c=[round(float(i)*2.54,4) for i in (center+' '+size).split()]
            boxes.append(Part.makeBox(a,b,c,V(x-a/2,y-b/2,z-c/2)))
        require(boxes and len(boxes)==data.count('Box'),'Unsupported envelope '+path.name)
        if f.GetReference() in CORES:
            require(len(boxes)==(8 if f.GetReference()=='T1' else 9),'Unexpected core model')
            halves=[boxes[j].multiFuse(boxes[j+1:j+4]).removeSplitter() for j in (0,4)]
            s=Part.Compound(halves+boxes[8:])
        else:
            s=Part.Compound(boxes)
    s.rotate(V(),V(0,0,1),f.GetOrientationDegrees())
    s.translate(V(*xy(f.GetPosition()),0))
    return s


def body(f,bores):
    # Use bounding boxes above the board. Preserve individual USB alignment pins below z=0.
    shape=model(f)
    b=shape.BoundBox
    bottom=max(0,b.ZMin)
    block=Part.makeBox(b.XLength,b.YLength,b.ZMax-bottom,V(b.XMin,b.YMin,bottom))
    if f.GetReference()!='J3':
        require(b.ZMin>=-.0001,'Unexpected below-board geometry')
        return block
    pins=[p for p in shape.Solids if p.BoundBox.ZMin<-.01]
    require(len(pins)==len(bores)==2,'USB peg pair')
    for p in pins:
        bb=p.BoundBox
        require(abs(bb.XLength-.5)<.001 and abs(bb.YLength-.5)<.001 and
                any(math.hypot(bb.Center.x-x,bb.Center.y-y)<.001 and d==.65 for x,y,d in bores),
                'USB peg/hole disagreement')
    return block.multiFuse(pins).removeSplitter()


def cylinder(x,y,r,z,h):
    return Part.makeCylinder(r,h,V(x,y,z))


def check_clash(a,b,name):
    if a.BoundBox.intersect(b.BoundBox):
        require(abs(a.common(b).Volume)<1e-6,'Solid overlap '+name)


def assembly(out):
    board=k.LoadBoard(str(ROOT/'PlasmaBridge_R4.kicad_pcb'))
    require(board.GetDesignSettings().GetBoardThickness()==2000000,'Thickness mismatch')
    fps={f.GetReference():f for f in board.GetFootprints()}
    outer,*slots=contours(board)
    pcb=slab(outer).cut([slab(p) for p in slots])
    holes={r:sorted((*xy(p.GetPosition()),p.GetDrillSize().x/1e6) for p in fps[r].Pads()
                    if p.GetDrillSize().x) for r in (*MOUNTS,'L1','J3')}
    require(holes['L1']==[(320.22,203,2.2),(338,203,4.8),(355.78,203,2.2)],'Choke bores changed')
    pcb=pcb.cut([cylinder(x,y,d/2,-3,4) for group in holes.values() for x,y,d in group])
    objects={'Board':pcb}
    seat=[]
    for ref in MOUNTS:
        (x,y,d),=holes[ref]
        require(d==3.4,'Unexpected seat '+ref)
        post=cylinder(x,y,3.5,-26,24)
        if ref in ('H1','H4'):
            pin=cylinder(x,y,1.5,-2,3)
            if ref=='H4':
                pin=pin.common(Part.makeBox(1.6,4,3,V(x-.8,y-2,-2)))
            post=post.fuse(pin)
        else:
            post=post.cut(cylinder(x,y,1.9,-27,26))
        seat.append(dict(Station=ref,X_mm=x,Y_mm=y,Drill_mm=d,
                         Role={'H1':'Round datum','H4':'X relieved datum'}.get(ref,'Free support')))
        objects[ref]=post
    save(out/'supports.csv',seat)
    # Recessed base leaves the underside of each magnetic position accessible.
    base=Part.makeBox(410,390,6,V(-10,-10,-32))
    openings=[]
    for ref in CORES:
        shape=model(fps[ref])
        objects[ref]=shape
        b=shape.BoundBox
        openings.append(Part.makeBox(b.XLength+8,b.YLength+8,8,V(b.XMin-4,b.YMin-4,-33)))
    x,y,d=holes['L1'][1]
    objects['L1']=cylinder(x,y,25.4,0,38.1).cut(cylinder(x,y,2.4,-1,41)).multiFuse(
        [cylinder(a,b,.61,-3,3) for a,b,d in holes['L1'] if d==2.2])
    openings.append(cylinder(x,y,30,-33,8))
    objects['Base']=base.cut(openings)
    for ref in sorted(KEEP):
        objects[ref]=body(fps[ref],holes.get(ref))
    for name,obj in objects.items():
        require(obj.isValid() and obj.Volume>0,'Bad solid '+name)
    for (a,s),(b,t) in combinations(objects.items(),2):
        check_clash(s,t,a+' / '+b)
    margins=list(core_margins(fps,[outer]+slots))
    save(out/'clearances.csv',margins)
    solids=[]
    for name,obj in objects.items():
        b=obj.BoundBox
        solids.append(dict(Feature=name,Solids=len(obj.Solids),**{c:round(getattr(b,c),4) for c in
                           ('XMin','YMin','ZMin','XMax','YMax','ZMax')},Volume_mm3=round(obj.Volume,4)))
    save(out/'envelopes.csv',solids)
    comp=Part.Compound(list(objects.values()))
    comp.exportStep(str(out/STEP))
    # Stable file metadata for identical CAD on the same OpenCascade version.
    path=out/STEP
    data=re.sub(r"FILE_NAME\('Open CASCADE Shape Model','[^']+'",
                "FILE_NAME('R4 unpowered fit gauge HOLD','2026-12-17T00:00:00'",path.read_text())
    data=re.sub(r' +$', '', data, flags=re.M)
    path.write_text(data.replace("('FreeCAD Model')","('HOLD - Unpowered fit study only')"))
    test_step(out/STEP,comp)
    summary=dict(status='HOLD - dimensional screen only',units='mm',datum='lower left, board top z=0',
                 solids=len(comp.Solids),features=len(objects),overlaps=0,cutouts=len(slots),supports=len(seat),
                 min_static_mm=min(row['Static_mm'] for row in margins),
                 min_sensitivity_mm=min(row['Shift_and_profile_mm'] for row in margins),
                 peg_radial_mm=.075,lead_radial_mm=.49,datum_radial_mm=.2,
                 lowest_core_z_mm=min(objects[r].BoundBox.ZMin for r in CORES))
    (out/'mechanics.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
    return comp


def test_step(file,comp):
    read=Part.read(str(file))
    require(read.isValid() and len(comp.Solids)==len(read.Solids),'STEP solid count or validity')
    def key(s):
        return tuple(round(v,3) for v in (s.Volume,*s.CenterOfMass,s.Area))
    require(sorted(map(key,read.Solids))==sorted(map(key,comp.Solids)),'STEP differs from study geometry')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as d:
        folder=Path(d)
        comp=assembly(folder)
        for file in folder.iterdir():
            target=OUT/file.name
            if args.write:
                target.write_bytes(file.read_bytes())
            elif file.name==STEP:
                test_step(target,comp)
            else:
                require(target.read_bytes()==file.read_bytes(),'Stale evidence '+file.name)
