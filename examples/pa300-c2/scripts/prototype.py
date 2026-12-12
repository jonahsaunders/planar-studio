"""Generate C2 component and CAM data for review of USB-only assembly on the full PCB."""
import csv
import math
import os
import subprocess
import tempfile
from pathlib import Path
import pcbnew as k

if not __debug__:
    raise RuntimeError("Enable Python assertions")
os.chdir(Path(__file__).resolve().parents[1])
target=Path("prototype")
layers=target/"layers"
layers.mkdir(exist_ok=True,parents=True)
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
# Keep every power part, isolator, external harness and output series link off this build.
fitted=set()
items=[]
def group(refs,manufacturer,mpn,detail):
    names=refs.split()
    assert not fitted.intersection(names)
    fitted.update(names)
    values={(fp[r].GetValue(),fp[r].GetFPIDAsString().split(":")[-1]) for r in names}
    assert len(values)==1,(refs,values)
    items.append([",".join(names),len(names),*values.pop(),manufacturer,mpn,detail])
group("U4","Raspberry Pi","RP2350A","QFN60. Request A4 stepping. Inspect 9 filled and copper capped thermal holes.")
group("U5","Diodes Incorporated","AP2112K-3.3TRG1","SOT25")
group("U6","Winbond","W25Q32JVSSIQ","32 Mbit. Wide 208 mil SOIC.")
group("U7","Texas Instruments","SN74LVC125ADR","SOIC14")
group("L2","Abracon","AOTA-B201610S3R3-101-T","Dot at pad 1 on CORE. Do not substitute an unmarked part.")
group("Y1","Abracon","ABM8-272-T3","12 MHz. Check loading and startup.")
group("D9","Kingbright","APT1608LSECK/J3-PRV","Low-current red. Cathode 1 faces the top edge.")
group("J3","Amphenol","10103594-0001LF","Reflow signal and center shell pads. Solder and inspect four plated retention slots separately.")
for sw in ("SW1","SW2","SW3"):group(sw,"Wurth Elektronik","434133025816","Normally open")
def cap(refs,number,spec):
    group(refs,"Murata",number,spec)
cap("C11 C15","GRM21BR71C105KA01L","X7R 16 V 10%")
cap("C12 C18 C21 C22 C23 C24 C25 C26 C27 C28","GRM155R71C104KA88D","X7R 16 V 10%")
cap("C13 C14","GRM1555C1H150JA01D","C0G 50 V 5%")
cap("C16 C17","GRM155R60J475ME47D","X5R 6.3 V 20%. Small pads. Verify effective capacitance.")
cap("C19 C20","GRM155R60J475ME47D","X5R 6.3 V 20%. Verify effective capacitance.")
cap("C30","GRM188R71C104KA01D","X7R 16 V 10%")
cap("C31 C32 C33 C34","GRM1885C1H221JA01D","C0G 50 V 5%")
for refs,part in [("R9 R10 R11 R12","RC0805FR-0710KL"),("R21","RC0402FR-0710KL"),
                  ("R22 R24 R26","RC0402FR-071KL"),("R25","RC0402FR-0733RL"),
                  ("R27 R28","RC0402FR-0727RL"),("R30","RC0402JR-070RL"),
                  ("R35 R36 R37 R38 R39","RC0603FR-074K7L"),("R40","RC0603FR-071KL")]:
    group(refs,"Yageo",part,"Jumper" if refs=="R30" else "1%")
assert len(fitted)==52
wanted={r for r,f in fp.items() if f.GetFPIDAsString().startswith("CTRL:") and not f.IsDNP() and not r.startswith("TP")}
assert fitted==wanted|{"R9","R10","R11","R12"}
assert all(not fp[r].IsDNP() and not fp[r].IsFlipped() and not fp[r].IsExcludedFromPosFiles() for r in fitted)
assert all(p.GetNetname() not in ("/PRI_GND","/VHOT","/BIAS","/PERMIT","/LINK_P") for r in fitted for p in fp[r].Pads())
table(target/"BOM.csv",["Designator","Quantity","Value","Footprint","Manufacturer","Candidate MPN","Review"],items)
table(target/"CPL.csv",["Designator","Mid X","Mid Y","Layer","Rotation"],
      [[r,*pose(fp[r])[:2],"T",pose(fp[r])[2]] for r in sorted(fitted)])
table(target/"omit.csv",["Reference","Value","Disposition"],[[r,f.GetValue(),"bare land" if r.startswith(("FID","TP")) else "omit"] for r,f in sorted(fp.items()) if r not in fitted])
print(len(items),"part and land combinations,",len(fitted),"placements,",len(fp)-len(fitted),"excluded")
models=[]
pads=[]
paste=[]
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
        if r not in fitted or not p.IsOnLayer(k.F_Paste):continue
        assert not dx
        w,h=[d/1e6 for d in p.GetSize()]
        assert p.GetShape() in (k.PAD_SHAPE_CHAMFERED_RECT,k.PAD_SHAPE_ROUNDRECT,k.PAD_SHAPE_RECT)
        nc=int(p.GetChamferPositions()).bit_count() if p.GetShape()==k.PAD_SHAPE_CHAMFERED_RECT else 0
        ch=min(w,h)*p.GetChamferRectRatio()
        rad=p.GetRoundRectCornerRadius()/1e6 if p.GetShape()!=k.PAD_SHAPE_RECT else 0.
        area=w*h-(4-nc)*(1-math.pi/4)*rad**2-nc*ch**2/2
        perimeter=2*(w+h)-(4-nc)*(2-math.pi/2)*rad-nc*(2-math.sqrt(2))*ch
        ratio=area/(.10*perimeter)
        assert ratio>=.66,(r,no,ratio)
        paste.append([r,no,*xy(p.ShapePos(k.F_Cu)),w,h,round(ratio,4)])
table("checks/models.csv",["ref","file","x","y","rotation"],models)
table("checks/pads.csv",["ref","pin","x","y","drill","drill_y","net"],pads)
table("checks/paste.csv",["ref","pin","x","y","width","height","ratio_100um"],paste)
print(len(paste),"paste apertures, minimum area ratio",min(r[-1] for r in paste))
# Copper and drill exports always use the unmodified complete board and its own rules.
opts=["--use-drill-file-origin","--subtract-soldermask","--precision","6"]
run("pcb","export","gerbers",*opts,"--layers","F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts","-o",str(layers)+"/",pcb)
run("pcb","export","drill","--format","excellon","--drill-origin","plot","--excellon-units","mm","--excellon-zeros-format","decimal","--excellon-separate-th","-o",str(layers)+"/",pcb)
# Generate the selective paste plot by keeping only populated parts in memory.
with tempfile.TemporaryDirectory() as tmp:
    for ref,f in fp.items():
        if ref not in fitted:b.RemoveNative(f)
    stage=Path(tmp)/pcb.name
    k.SaveBoard(str(stage),b)
    run("pcb","export","gerbers",*opts,"--layers","F.Paste","-o",tmp+"/",stage)
    dest=layers/"PA300-F_Paste.gtp"
    dest.write_bytes((Path(tmp)/dest.name).read_bytes())
# The job and empty NC file are not part of the job package.
for name in ("PA300-job.gbrjob","PA300-NPTH.drl"):
    p=layers/name
    if p.exists() and (name.endswith("gbrjob") or "\nX" not in p.read_text()):p.unlink()
