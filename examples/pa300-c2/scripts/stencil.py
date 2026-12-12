"""Inspect the C2 USB-only assembly and render the review view. Run in KiCad Python."""
import csv
import itertools
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import pcbnew as k

os.chdir(Path(__file__).resolve().parents[1])
fitted={r["Designator"] for r in csv.DictReader(open("prototype/CPL.csv"))}
assert len(fitted)==52
board=k.LoadBoard("hardware/PA300.kicad_pcb")
pads=[]
mask=[]
drills=[]
for f in board.GetFootprints():
    r=f.GetReference()
    if r not in fitted:f.Models().clear()
    for p in f.Pads():
        key=r+"."+p.GetNumber()
        if p.GetDrillSize().x:drills.append((key,p.GetEffectiveHoleShape()))
        if r not in fitted:continue
        if p.IsOnLayer(k.F_Paste):
            pads.append((key,p.GetEffectiveShape(k.F_Cu)))
        if p.IsOnLayer(k.F_Mask):
            assert p.GetSolderMaskExpansion(k.F_Mask)==0
            mask.append((key,p.GetEffectiveShape(k.F_Cu)))
for v in board.GetTracks():
    if isinstance(v,k.PCB_VIA):
        drills.append((v.GetNetname()+str(v.GetPosition()),v.GetEffectiveHoleShape()))
def gap(a,b):
    return (a[1].GetClearance(b[1])/1e6,a[0],b[0])
assert len(pads)==199 and len(drills)==324
all_drills=min(gap(p,v) for p in pads for v in drills)
other_drills=min(gap(p,v) for p in pads for v in drills if v[0]!="U4.61")
usbs=min(gap(p,v) for p in pads for v in drills if v[0]=="J3.6")
mask_gap=min(gap(a,b) for a,b in itertools.combinations(mask,2) if a[0]!=b[0])
print("Paste to drill, mm",all_drills)
print("Without capped U4 holes",other_drills)
print("Paste to retention slot",usbs)
print("Mask web between different numbered pads, mm",mask_gap)
assert min(all_drills[0],mask_gap[0])>0 and usbs[0]>.1
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    shutil.copytree("hardware/models",d/"models")
    file=d/"PA300.kicad_pcb"
    k.SaveBoard(str(file),board)
    subprocess.run(["kicad-cli","pcb","render","--use-board-stackup-colors","--width","2160",
        "--height","805","--zoom","2.5","--quality","high","--background","opaque",
        "-o","prototype/board.jpg",str(file)],check=True,stdout=subprocess.DEVNULL)
