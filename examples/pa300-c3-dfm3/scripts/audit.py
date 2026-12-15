"""PA300 C3. Run with KiCad 10 Python and kicad-cli on PATH, without -O."""
import ast
import csv
import math
import os
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
import pcbnew as k

if not __debug__:
    raise RuntimeError("Enable Python assertions for this check")
os.chdir(Path(__file__).resolve().parents[1])
project = Path("hardware/PA300")
with tempfile.TemporaryDirectory() as tmp:
    xml = Path(tmp)/"c1.xml"
    def cli(*args):
        subprocess.run(["kicad-cli", *args], check=True, stdout=subprocess.DEVNULL)
    cli("sch","erc","--exit-code-violations","-o",str(Path(tmp)/"erc.txt"),str(project.with_suffix(".kicad_sch")))
    cli("pcb","drc","--schematic-parity","--all-track-errors","--refill-zones","--exit-code-violations",
        "-o",str(Path(tmp)/"drc.txt"),str(project.with_suffix(".kicad_pcb")))
    cli("sch","export","netlist","--format","kicadxml","-o",str(xml),str(project.with_suffix(".kicad_sch")))
    tree = ET.parse(xml)
sch = {t.get("ref")+"."+t.get("pin"):n.get("name") for n in tree.findall("nets/net") for t in n}
b = k.LoadBoard(str(project.with_suffix(".kicad_pcb")))
fp = {f.GetReference():f for f in b.GetFootprints()}
assert len(fp)==len(b.GetFootprints()) and "A1" not in fp
def xy(p):
    return tuple(round(v/1e6,6) for v in p)
def mm(v):
    return round(v/1e6,6)
def pads(f):
    return sorted((p.GetNumber(),p.GetNetname(),xy(p.GetPosition()),xy(p.GetSize()),xy(p.GetDrillSize())) for p in f.Pads())
pins = {}
for ref,f in fp.items():
    for no,n,*_ in pads(f):
        if not no or ref.startswith("FID"):continue
        key=ref+"."+no
        assert pins.setdefault(key,n)==n
assert sch==pins, set(sch.items())^set(pins.items())
print(k.GetBuildVersion(), "ERC, DRC and parity passed.",len(fp),"footprints,",len(pins),"numbered terminals")
def expect(ref, mapping):
    for no,net in mapping.items():
        key=ref+"."+str(no)
        assert pins[key]=="/"+net,(key,net,pins[key])
g="DGND"
v="VLOGIC"
expect("J3",{1:"VBUS",2:"USB_DM",3:"USB_DP",5:g,6:g})
expect("U5",{1:"VBUS",2:g,3:"VBUS",5:v})
expect("U4",{1:v,6:"CORE",11:v,20:v,21:"XIN",22:"XOUT",23:"CORE",24:"SWCLK",25:"SWD",
             26:"RUN",30:v,38:v,39:"CORE",44:v,45:v,46:"VREG_AVDD",47:g,48:"VREG_LX",
             49:v,50:"CORE",51:"DM",52:"DP",53:v,54:v,55:"QSPI_SD3",56:"QSPI_SCLK",
             57:"QSPI_SD0",58:"QSPI_SD2",59:"QSPI_SD1",60:"QSPI_SS",61:g,9:"TEST_N"})
expect("U6",dict(enumerate(["FLASH_SS","QSPI_SD1","QSPI_SD2",g,"QSPI_SD0","QSPI_SCLK","QSPI_SD3",v],1)))
expect("L2",{1:"CORE",2:"VREG_LX"})
expect("SW1",{1:g,2:"BOOT_N"})
expect("SW2",{1:"RESET_R",2:"RUN"})
expect("SW3",{1:g,2:"TEST_N"})
expect("U7",{1:"TEST_N",4:"TEST_N",10:"TEST_N",13:"TEST_N",14:v,7:g})
expect("U3",{1:v,2:g,8:g,10:"PERMIT",15:"PRI_GND",16:"VHOT"})
expect("J4",{3:"PERMIT",4:"BIAS"})
for i,net in enumerate(("SWCLK","SWD",g,v),1):expect(f"TP{i}",{1:net})
for r,val,a,c in [(21,"10k",v,"FLASH_SS"),(22,"1k","XOUT","XTAL2"),(24,"1k","RESET_R",g),
                   (25,"33",v,"VREG_AVDD"),(26,"1k","QSPI_SS","BOOT_N"),(27,"27","USB_DP","DP"),
                   (28,"27","USB_DM","DM"),(30,"0","QSPI_SS","FLASH_SS"),(39,"4k7",v,"TEST_N")]:
    assert fp[f"R{r}"].GetValue()==val
    expect(f"R{r}",{1:a,2:c})
params={a.targets[0].id:a.value.value for a in ast.parse(Path("firmware/pa300.py").read_text()).body if isinstance(a,ast.Assign)}
assert (params["BASE"],params["REQUEST_N"],params["CLOCK"])==(2,6,150000000)
assert params["DEBUG_LED"]==25
expect("U4",{37:"DBG_LED"})
expect("R40",{1:"DBG_LED",2:"LED_A"})
expect("D9",{1:g,2:"LED_A"})
assert fp["R40"].GetValue()=="1k" and fp["D9"].GetValue()=="APT1608LSECK/J3-PRV"
for line,keys in [("/DBG_LED",{"U4.37","R40.1"}),("/LED_A",{"R40.2","D9.2"})]:
    assert {key for key,n in pins.items() if n==line}==keys
    assert all(t.GetLayer()==k.F_Cu and not isinstance(t,k.PCB_VIA) for t in b.GetTracks() if t.GetNetname()==line)
assert all(not fp[r].IsDNP() for r in ("D9","R40","U4"))
print("GP25 -> 1k -> D9 anode, cathode -> DGND. Top layer only.")
for i,ch in enumerate(("AH","AL","BH","BL")):
    p,y,signal="P_"+ch,"B_"+ch,"IN_"+ch
    expect("U4",{[4,5,7,8][i]:p})
    expect("U7",{[2,5,9,12][i]:p,[3,6,8,11][i]:y})
    expect(f"R{35+i}",{1:p,2:g})
    expect(f"TP{5+i}",{1:y})
    expect(f"R{31+i}",{1:y,2:signal})
    expect(f"R{9+i}",{1:signal,2:g})
    expect("U3",{3+i:signal})
    expect(f"C{31+i}",{1:signal,2:g})
    assert fp[f"C{31+i}"].GetValue()=="220p" and not fp[f"C{31+i}"].IsDNP()
    assert fp[f"R{31+i}"].IsDNP() and fp[f"R{9+i}"].GetValue()=="10k"
    assert {key for key,n in pins.items() if n=="/"+signal}=={f"U3.{3+i}",f"R{31+i}.2",f"R{9+i}.1",f"C{31+i}.1"}
assert "PERMIT" not in [n.strip("/") for key,n in pins.items() if key.startswith(("U4.","U7."))]
print("USB, regulator, QSPI, boot, SWD, test contact, firmware and four open output paths matched")
layers=[k.F_Cu,k.In1_Cu,k.B_Cu]
grounds=[z for z in b.Zones() if z.GetNetname()=="/DGND" and z.GetAssignedPriority()==0]
assert {z.GetLayer() for z in grounds}==set(layers)
assert next(z for z in grounds if z.GetLayer()==k.In1_Cu).GetFilledPolysList(k.In1_Cu).OutlineCount()==1
expected={(round(1.75+2.48*i,6),y) for y in (24.4,91.4) for i in range(16)}
for x in (1.75,38.95):
    for i in range(1,26):
        y=round(24.4+67*i/26,2)
        if x<3 and 38<y<50 or x>36 and 73<y<87:continue
        expected.add((x,y))
fence=[]
for t in b.GetTracks():
    if not isinstance(t,k.PCB_VIA):continue
    p=t.GetPosition()
    if xy(p) not in expected:continue
    assert t.GetNetname()=="/DGND" and t.GetWidth(k.F_Cu)==750000 and t.GetDrillValue()==350000
    assert all(t.IsOnLayer(z.GetLayer()) and z.HitTestFilledArea(z.GetLayer(),p) for z in grounds)
    fence.append(xy(p))
assert len(set(fence))==len(fence)==len(expected)==72 and expected==set(fence)
print(len(fence),"perimeter vias in three filled digital ground layers")
logic={n for key,n in pins.items() if fp[key.split(".")[0]].GetFPIDAsString().startswith("CTRL:")}
assert not logic.intersection({"/PRI_GND","/CASE_N","/CASE_S","/PERMIT","/VHOT","/BIAS"})
for layer in ("DM","DP"):
    ts=[t for t in b.GetTracks() if t.GetNetname() in ("/"+layer,"/USB_"+layer)]
    assert all(not isinstance(t,k.PCB_VIA) and t.GetLayer()==k.F_Cu for t in ts)
    print("USB",layer,"trace length excluding series part",round(sum(t.GetLength() for t in ts)/1e6,3),"mm")
with open("checks/placement-review.csv",newline="") as f:
    places=list(csv.DictReader(f))
assert {r["Designator"] for r in places}=={r for r,f in fp.items() if not f.IsDNP() and not f.IsExcludedFromPosFiles()}
assert len(places)==len(set(r["Designator"] for r in places))
for r in places:
    f=fp[r["Designator"]]
    x,y=xy(f.GetPosition())
    assert math.dist((x,160-y),(float(r["Mid X"]),float(r["Mid Y"])))<.00001
    assert abs(math.remainder(float(r["Rotation"])-f.GetOrientationDegrees(),360))<.00001
    assert r["Layer"]==("B" if f.IsFlipped() else "T")
print(len(places),"exported poses matched the PCB and assembly exclusions")
base=k.LoadBoard("../pa300-b3/design/PA300/PA300.kicad_pcb")
# Only the specified finished bores may differ on inherited power footprints.
bores = {**{f"H{i}": (3.2, 3.4) for i in range(1,9)},
         "C4": (1.2, 1.6), "C8": (1.2, 1.6), "D8": (1.6, 1.8),
         **{f"Q{i}": (1.8, 2.1) for i in range(1,5)},
         **{f"D{i}": (1.8, 2.0) for i in range(3,8)}}
for f in base.GetFootprints():
    r=f.GetReference()
    if r=="J3":continue
    expected=pads(f)
    if r in bores:
        old,new=bores[r]
        assert all(pin[-1] == (old,old) for pin in expected),r
        expected=[pin[:-1]+((new,new),) for pin in expected]
    assert expected==pads(fp[r]) and f.GetValue()==fp[r].GetValue(),r
def fixed(board):
    out=[]
    for t in board.GetTracks():
        n=t.GetNetname()
        if n in logic:continue
        a=(t.GetClass(),n,t.GetLayer(),xy(t.GetStart()),xy(t.GetEnd()))
        out.append(a+((t.GetWidth(k.F_Cu),t.GetDrillValue()) if isinstance(t,k.PCB_VIA) else (t.GetWidth(),0)))
    return Counter(out)
def cut(board):
    return Counter((d.GetClass(),xy(d.GetStart()),xy(d.GetEnd()),d.GetWidth()) for d in board.GetDrawings() if d.GetLayer()==k.Edge_Cuts)
# DFM3A moves only the two 0.6 mm HS return doglegs on the bridge.
# Keep the entire rest of the reference routing locked, including the 3.6 mm trunks.
def returns(shift):
    tracks = Counter()
    for branch, dy in (("A", 0), ("B", 58)):
        path = [(98, 51.41+dy), (round(116.49-shift, 2), 51.41+dy),
                (round(118.9-shift, 2), 49+dy), (121.9, 49+dy)]
        for a, end in zip(path, path[1:]):
            tracks[("PCB_TRACK", "/SW_"+branch, k.F_Cu, a, end, 600000, 0)] += 1
    return tracks

inherited, revised = fixed(base), fixed(b)
assert inherited-revised == returns(0) and cut(b)==cut(base)
assert not (returns(.5) - (revised-inherited))
extra = revised-inherited-returns(.5)
local=Counter()
for dy in (0,58):
    for net,x,y,ex,ey in (("/PERMIT",82.1125,50.4,83.5,50.4),
                          ("/PERMIT",83.5,50.4,83.7,50.6),
                          ("/PRI_GND",80.2875,50.4,80.6,50.7125),
                          ("/PRI_GND",80.6,50.7125,80.6,52.36)):
        local[("PCB_TRACK",net,k.F_Cu,(x,round(y+dy,5)),(ex,round(ey+dy,5)),320000,0)]+=1
assert not (local-extra),local-extra
extra-=local
assert sum(extra.values())==9 and all(k[1] in ("/OUT_P","/BL_A1","/BL_A2","/BL_B1","/BL_B2") for k in extra)
assert len(fp)==133 and len(pins)==372
for ref,driver in (("R47","U1"), ("R48","U2")):
    expect(ref,{1:"PERMIT",2:"PRI_GND"})
    expect(driver,{4:"PERMIT",3:"PRI_GND",5:"PRI_GND"})
    assert fp[ref].GetValue()=="4k7" and fp[ref].GetFieldText("MPN")=="0805W8F4701T5E"
    assert not fp[ref].IsDNP() and not fp[ref].IsExcludedFromBOM()
    assert math.dist(xy(fp[ref].GetPosition()), xy(fp[driver].GetPosition())) < 10
expect("R17",{1:"PERMIT",2:"PRI_GND"})
assert fp["R17"].GetValue()=="1k" and not fp["R17"].IsDNP()
print("Three enable returns, including the two new local gate-driver pulls, verified.")
for r in ("C35", "C36"):
    expect(r,{1:"OUT_P",2:"RECT_N"})
    assert all(pin[-1] == (1.8,1.8) for pin in pads(fp[r]))
    assert fp[r].GetValue()=="2u2 630V" and fp[r].GetFieldText("MPN")=="B32774P6225J000"
for i,letter in enumerate(("A","B")):
    nets = ["OUT_P","BL_"+letter+"1","BL_"+letter+"2","RECT_N"]
    for j in range(3):
        r="R"+str(41+3*i+j)
        expect(r,{1:nets[j],2:nets[j+1]})
        assert fp[r].GetValue()=="330k" and fp[r].GetFieldText("MPN")=="MRS25000C3303FCT00"
    for n in nets[1:3]:
        assert list(pins.values()).count("/"+n)==2
print("C35/C36 and two separate three-resistor bleed paths match the model")
print((inherited & revised).total(), "unchanged power tracks and vias, six revised return segments. Drills and cuts checked.")
print("Engineering hold. No powered tests, EMC measurement or procurement release.")
