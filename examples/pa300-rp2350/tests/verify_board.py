"""Run with KiCad 10 Python and kicad-cli on PATH. Reads but never edits the board."""
import csv
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pcbnew

BASE = Path(__file__).resolve().parents[1]
project = BASE / "hardware" / "PA300-Logic"
board = pcbnew.LoadBoard(str(project.with_suffix(".kicad_pcb")))
pins = {}
parts = {}
for item in board.GetFootprints():
    ref = item.GetReference()
    parts[ref] = item.GetValue(),item.GetFPIDAsString()
    for pad in item.Pads():
        key = ref,int(pad.GetNumber())
        assert key not in pins
        pins[key] = pad.GetNetname().lstrip("/")
assert board.GetCopperLayerCount()==2
assert len(parts)==18 and len(pins)==90
with (BASE/"hardware/parts.csv").open(newline="",encoding="utf-8-sig") as f:
    bom={r["Designator"]:(r["Value"],r["Footprint"]) for r in csv.DictReader(f)}
assert parts==bom
with TemporaryDirectory() as tmp:
    path=Path(tmp)/"logic.xml"
    subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml",
                    "-o",str(path),str(project.with_suffix(".kicad_sch"))],check=True)
    schematic={(node.get("ref"),int(node.get("pin"))):net.get("name").lstrip("/")
               for net in ET.parse(path).findall("nets/net") for node in net.findall("node")}
    assert pins==schematic

g,v,e="DGND","VLOGIC","TEST_N"
required={("A1",i):g for i in (3,8,13,18,23,28,38)}
required.update({("A1",36):v,("A1",9):e,("J2",1):e,("J2",2):g,("J1",1):v,("J1",2):g,
                 ("C1",1):v,("C1",2):g,("U1",14):v,("U1",7):g,("R13",1):v,("R13",2):e})
for i,channel in enumerate(("AH","AL","BH","BL")):
    raw="P_"+channel
    driven="B_"+channel
    output="IN_"+channel
    en,a,y=((1,2,3),(4,5,6),(10,9,8),(13,12,11))[i]
    required.update({("A1",4+i):raw,("U1",en):e,("U1",a):raw,("U1",y):driven,
                     ("J1",3+i):output,("R"+str(1+i),1):driven,("R"+str(1+i),2):output,
                     ("R"+str(5+i),1):raw,("R"+str(5+i),2):g,("R"+str(9+i),1):output,
                     ("R"+str(9+i),2):g})
for key,net in pins.items():
    if key in required:
        assert required[key]==net,(key,net)
    else:
        assert key[0]=="A1" and net.startswith("unconnected-"),(key,net)
assert all(parts[f"R{i}"][0]==("100R" if i<5 else "4k7") for i in range(1,14))
assert parts["U1"][0]=="SN74LVC125ADR" and parts["C1"][0]=="100nF"
print("18 footprints, 90 pins, all nets and parts match the schematic and pin schedule.")
b3=BASE.parent/"pa300-b3/checks/pads.csv"
if b3.is_file():
    with b3.open(newline="") as f:
        j3={int(p["pin"]):p["net"] for p in csv.DictReader(f) if p["ref"]=="J3"}
    assert j3=={i:pins["J1",i] for i in range(1,7)}
    print("All six J1 nets match PA300 B3 J3 in order. No J4 or PERMIT connection.")
else:
    print("Standalone archive. To compare with B3 place this project beside pa300-b3.")
