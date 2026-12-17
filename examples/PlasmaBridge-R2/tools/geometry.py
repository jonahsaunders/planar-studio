"""Compare the saved board to the pinned R1 track and placement records. KiCad 10."""
import csv,hashlib,json,sys,math
from pathlib import Path
from collections import defaultdict
import pcbnew as k
from planecheck import xy,sep
root=Path(__file__).resolve().parents[1]
baseline=root/'baseline'
out=root/'review'
focus=['CASE_N','CASE_S']
def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as src:return list(csv.reader(src))
def net(t):return t.GetNetname().lstrip('/')
def snapshot(path):
    b=k.LoadBoard(str(path))
    lines=defaultdict(list)
    for t in b.GetTracks():
        v=isinstance(t,k.PCB_VIA)
        assert v or not isinstance(t,k.PCB_ARC)
        a,c=sorted([xy(t.GetStart()),xy(t.GetEnd())])
        lines[net(t)].append(['via' if v else b.GetLayerName(t.GetLayer()),*a,*c,round(k.ToMM(t.GetWidth(k.F_Cu) if v else t.GetWidth()),5),k.ToMM(t.GetDrillValue()) if v else 0])
    for data in lines.values():data.sort()
    pads=[];names=[];zones=[]
    for f in b.GetFootprints():
        names.append([f.GetReference(),f.GetFPIDAsString(),f.GetValue(),*xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer()])
        for p in f.Pads():
            pads.append([f.GetReference(),p.GetNumber(),net(p),*xy(p.GetPosition()),*xy(p.GetSize()),*xy(p.GetDrillSize()),p.GetShape(),p.GetOrientationDegrees()])
    for z in b.Zones():
        assert not z.GetIsRuleArea() and z.Outline().OutlineCount()==1 and not z.Outline().HoleCount(0)
        zones.append([net(z),z.GetLayer(),z.GetLocalClearance(),[xy(a) for a in z.Outline().Outline(0).CPoints()]])
    check=dict(pads=digest(sorted(pads)),placements=digest(sorted(names)),zones=digest(sorted(zones)),
               inner_tracks=digest(sorted((n,r) for n in lines for r in lines[n] if r[0].startswith('In'))),
               rules=hashlib.sha256(path.with_suffix('.kicad_dru').read_bytes().replace(b'\r\n',b'\n')).hexdigest())
    return dict(unchanged=check,hashes={n:digest(v) for n,v in lines.items()},
                focus={n:lines[n] for n in focus},via_count=sum(t[0]=='via' for v in lines.values() for t in v),
                track_length_mm=round(sum(length(v) for v in lines.values()),5))
def length(v):return sum(math.dist(q[1:3],q[3:5]) for q in v)
def vias(v):return sum(t[0]=='via' for t in v)
