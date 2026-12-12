"""Export C3 mechanical model and through-hole records. No assembly release."""
import csv
import os
import subprocess
from pathlib import Path
import pcbnew as k

if not __debug__:
    raise RuntimeError("Enable Python assertions")
os.chdir(Path(__file__).resolve().parents[1])
pcb=Path("hardware/PA300.kicad_pcb")
def run(*a):
    subprocess.run(["kicad-cli",*map(str,a)],check=True)
def table(name,header,rows):
    with open(name,"w",newline="") as f:
        out=csv.writer(f,lineterminator="\n")
        out.writerow(header)
        out.writerows(rows)
def xy(point):
    return round(point.x/1e6,6),round(160-point.y/1e6,6)
def pose(f):
    return (*xy(f.GetPosition()),round(f.GetOrientationDegrees()%360,5))
run("sch","erc","--exit-code-violations","-o","checks/erc.rpt",pcb.with_suffix(".kicad_sch"))
run("pcb","drc","--all-track-errors","--schematic-parity","--refill-zones","--exit-code-violations","-o","checks/drc.rpt",pcb)
b=k.LoadBoard(str(pcb))
fp={f.GetReference():f for f in b.GetFootprints()}
models=[]
pads=[]
for r,f in sorted(fp.items()):
    for m in f.Models():
        file=m.m_Filename
        assert Path(file.replace("$"+"{KIPRJMOD}","hardware").replace("$"+"{KICAD10_3DMODEL_DIR}",os.environ["KICAD10_3DMODEL_DIR"])).is_file(),file
        models.append([r,file,*pose(f)])
    for p in f.Pads():
        no=p.GetNumber()
        x,y=xy(p.GetPosition())
        dx,dy=tuple(round(q/1e6,5) for q in p.GetDrillSize())
        if dx:assert min(i/1e6-j for i,j in zip(p.GetSize(),(dx,dy)))>=.508,(r,no)
        if round(p.GetOrientationDegrees())%180:dx,dy=dy,dx
        pads.append([r,no,x,y,dx,dy,p.GetNetname()])
table("checks/models.csv",["ref","file","x","y","rotation"],models)
table("checks/pads.csv",["ref","pin","x","y","drill","drill_y","net"],pads)
