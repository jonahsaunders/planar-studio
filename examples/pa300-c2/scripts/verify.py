"""C2 integrity and release status. Standard Python. Run with assertions enabled."""
import csv
import hashlib
import math
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PROTO=ROOT/"prototype"

def rows(name):
    with (ROOT/name).open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))

def check_population(bom,cpl,omit):
    expected=set("D9 J3 L2 SW1 SW2 SW3 U4 U5 U6 U7 Y1".split())
    expected.update("C"+str(i) for i in [*range(11,29),*range(30,35)])
    expected.update("R"+str(i) for i in [9,10,11,12,21,22,24,25,26,27,28,30,*range(35,41)])
    placed=[r["Designator"] for r in cpl]
    parts={}
    for item in bom:
        refs=item["Designator"].split(",")
        assert len(refs)==int(item["Quantity"])
        for r in refs:
            assert r not in parts and item["Candidate MPN"]
            parts[r]=item
    assert set(placed)==set(parts)==expected and len(placed)==len(expected)==52
    assert set(omit).isdisjoint(expected)
    assert set("U1 U2 U3 J1 J2 J4 J5 J6 J7 T1 L1 R31 R32 R33 R34".split())<=set(omit)
    assert all(p["Layer"]=="T" for p in cpl)
    assert parts["D9"]["Candidate MPN"]=="APT1608LSECK/J3-PRV"
    assert parts["R40"]["Value"]=="1k"
    assert parts["L2"]["Candidate MPN"]=="AOTA-B201610S3R3-101-T"

def power():
    source=ROOT.parent/"pa300-b3"
    for filename,digest in [("as_drawn.csv","4b6981c30814a1df94fbb94d3e95f37132646920c1bd6bdaf9660725060d8eac"),
                            ("disconnect.csv","f65748ec2263e223c5bb5675c3e28fb1304d514352c7814d077de3623a4409ec")]:
        assert hashlib.sha256((source/filename).read_bytes()).hexdigest()==digest
    full=rows(source/"as_drawn.csv")
    grid=[v for v in full if float(v["maxstep_ns"])==1]
    cable=[v for v in rows(source/"disconnect.csv") if float(v["dump_us"])<0]
    assert (len(full),len(grid),len(cable))==(168,162,96)
    failed=sum(float(r["head_V"])>340 for r in grid)
    high=sum(float(r["load_last_W"])>300 for r in grid)
    disconnected=sum(float(r["peak_V"])>340 for r in cable)
    print(f"Base grid over 340 V {failed}/162, over 300 W {high}/162. D8 alone over 340 V {disconnected}/96.")
    assert (failed,high,disconnected)==(18,76,96)
    print("Maximum inlet and cable-open voltage",max(float(r["head_V"]) for r in full),max(float(r["peak_V"]) for r in cable))

def main():
    if not __debug__:raise RuntimeError("Enable Python assertions")
    entries=(ROOT/"SHA256SUMS").read_text().splitlines()
    for line in entries:
        digest,name=line.split("  ",1)
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    print(len(entries),"review files match their SHA-256 digests")
    check_population(rows("prototype/BOM.csv"),rows("prototype/CPL.csv"),[r["Reference"] for r in rows("prototype/omit.csv")])
    assert len(rows("checks/paste.csv"))==199 and len(rows("checks/drills.csv"))==324
    assert len(rows("checks/feedthrough.csv"))==360
    assert len(list((PROTO/"layers").iterdir()))==11
    print("USB-only parts, exclusions and CAM inventory match")
    if (ROOT.parent/"pa300-b3").is_dir():power()
    else:print("Power sweep comparison requires the full repository")
    print("HOLD. Data integrity is not a high-voltage build or operation release.")
    return 2 if "--check-order" in sys.argv else 0

if __name__=="__main__":
    sys.exit(main())
