"""Verify the C3 evidence, never authorize an order. Standard Python 3.10+."""
import csv
import hashlib
from itertools import product
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

def rows(name):
    with (ROOT/"checks"/(name+".csv")).open(encoding="utf8",newline="") as f:
        data=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(f)]
    if not data or not all(math.isfinite(v) for r in data for v in r.values()):
        raise ValueError(name)
    return data

def unique(data, keys, count):
    assert len(data)==count and len({tuple(r[k] for k in keys.split()) for r in data})==count

def switching(data):
    keys="vin ohm leak_x edge_ns charge_x"
    unique(data,keys,162)
    grid=set(product((115,125),(34,300,375),(1,2,3),(20,80,200),(.75,1,1.25)))
    assert {tuple(r[k] for k in keys.split()) for r in data}==grid

def limited(data):
    for r in data:
        assert r["target_W"]==min(290,315**2/r["ohm"])
        assert 0<r["board_V"]<=340 and 0<r["head_V"]<=340
        assert 250<r["load_last_W"]<=300 and 250<r["worst_cycle_W"]<=300
        assert 0<r["load_peak_A"]<=3 and 0<r["L1_peak_A"]<4
        assert 1<=r["worst_cycle"]<=r["cycles"]

def edges(data):
    unique(data,"load_ohm initial_V L1_mH stray_nF films loop_nH drive_us",960)
    for r in data:
        assert r["sample_V"]<=r["bound_V"]+1e-5 and r["check_error"]<1e-4
    old=[r for r in data if not r["load_ohm"] and r["drive_us"]<=2]
    revised=[r for r in data if r["load_ohm"] and r["drive_us"]<=2]
    assert len(old)==192 and sum(r["sample_V"]>340 for r in old)==32
    assert len(revised)==288 and all(r["bound_V"]<340 and r["bound_A"]<4 for r in revised)
    assert max(r["bound_A"] for r in data if r["load_ohm"] and r["drive_us"]==10)>4
    return max(r["bound_V"] for r in revised)

def check():
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    import runpy
    inventory=(ROOT/"SHA256SUMS").read_text().splitlines()
    files=set()
    for entry in inventory:
        digest,name=entry.split("  ",1)
        assert name not in files and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
        files.add(name)
    assert {"hardware/PA300.kicad_pcb","hardware/PA300.kicad_sch","checks/latched.csv",
            "scripts/verify.py","checks/edge.csv","checks/loaded.cir",
            "scripts/dfm.py","manufacturing/PA300-C3-JLCPCB.pdf","manufacturing/README.md",
            "manufacturing/stencil-review.gtp","manufacturing/bom-review.csv",
            "manufacturing/population-review.csv","hardware/PA300.kicad_dru",
            "hardware/PA300.kicad_pro","tests/test_dfm.py",
            "scripts/assembly_review.py","scripts/averaged.py","scripts/bodies.py",
            "scripts/open_steps.py","scripts/replay.py","scripts/supervisor.py","scripts/evidence.py",
            "checks/supervisor.cir","checks/supervisor.csv","checks/open-steps.csv",
            "checks/replay.csv","checks/averaged.csv","checks/assembly-gaps.csv",
            "hardware/models/B32652-envelope.step","manufacturing/smt-bom-review.csv",
            "manufacturing/smt-cpl-review.csv","manufacturing/catalog.csv",
            "tests/test_revision.py","VALIDATION.md"}<=files
    expected={"F_Cu.gtl","B_Cu.gbl","In1_Cu.g1","In2_Cu.g2","F_Mask.gts","B_Mask.gbs",
              "F_Silkscreen.gto","Edge_Cuts.gm1","PTH.drl"}
    cam=ROOT/"manufacturing/cam-review"
    assert {p.name for p in cam.iterdir()}=={"PA300-"+name for name in expected}
    assert {p.relative_to(ROOT).as_posix() for p in cam.iterdir()}<=files
    print(len(files),"files match their published SHA-256 digests")
    with (ROOT/"checks"/"pads.csv").open() as f:
        pads={(r["ref"],r["pin"]):r["net"] for r in csv.DictReader(f)}
    for ref in ("C35","C36"):
        assert (pads[ref,"1"],pads[ref,"2"])==("/OUT_P","/RECT_N")
    for j,letter in enumerate("AB"):
        nets=("/OUT_P","/BL_"+letter+"1","/BL_"+letter+"2","/RECT_N")
        for i in range(3):
            ref="R"+str(41+3*j+i)
            assert (pads[ref,"1"],pads[ref,"2"])==nets[i:i+2]
    drc=(ROOT/"checks"/"drc.rpt").read_text()
    assert all(f"Found 0 {name}" in drc for name in ["DRC violations","unconnected pads","Footprint errors"])
    assert "ERC messages: 0" in (ROOT/"checks"/"erc.rpt").read_text()
    runs=rows("matched")
    switching(runs)
    assert sum(r["C2_V"]>340 for r in runs)==18 and sum(r["C2_last_W"]>300 for r in runs)==76
    assert max(r["C3_V"] for r in runs)<340 and sum(r["C3_last_W"]>300 for r in runs)==71
    assert sum(r["worst_cycle_W"]>300 for r in runs)==91
    assert all(r["worst_cycle_W"]>=r["C3_last_W"]-1e-6 for r in runs)
    requested=rows("request")
    switching(requested)
    assert all(r["target_W"]==300 for r in requested)
    assert sum(r["worst_cycle_W"]>300 for r in requested)==40
    assert max(r["worst_cycle_W"] for r in rows("first-extended"))>301
    core,spread,long=rows("limited"),rows("spread"),rows("extended")
    switching(core)
    unique(spread,"vin ohm leak_x edge_ns charge_x gain voltage_gain tau_us bank_nF",144)
    assert len(long)==12 and sum(r["cycles"]==360 for r in long)==6
    revised=core+spread+long
    limited(revised)
    print("Limited warm screens",len(revised),"peak board V and cycle W",max(r["board_V"] for r in revised),max(r["worst_cycle_W"] for r in revised))
    bulk=rows("bulk")
    unique(bulk,"initial_V initial_A L1_mH stray_nF knee_V drive_us films",192)
    assert all(r["C2_V"]>340 and r["C3_V"]<=r["bound_V"]<340 for r in bulk)
    print("Revised cable-open envelope, up to 2 us",edges(rows("edge")),"V")
    fail=rows("no-trip")
    assert len(fail)==6 and sum(r["peak_V"]>340 for r in fail)==2
    assert all(r["ohm"]==375 for r in fail if r["peak_V"]>340)
    print("Failed screens: 91/162 above 300 W in any complete cycle. Open-cable peak V",
          max(r["peak_V"] for r in fail))
    assert min(r["first_limit_us"] for r in rows("stuck"))<5.1
    bound=rows("interlock")
    unique(bound,"load_ohm L1_mH bank_nF trip_V trip_A latency_us",576)
    selected=[r for r in bound if r["trip_V"]<=322 and r["latency_us"]==1]
    assert len(selected)==72 and all(r["ceiling_V"]<340 and r["stop_A"]<4 for r in selected)
    assert any(r["stop_A"]>4 or r["ceiling_V"]>340 for r in bound if r["latency_us"]==5)
    test=rows("latched")
    assert len(test)==12 and max(r["peak_V"] for r in test)<340
    assert all(r["stop_us"]<0 or r["residual_drive_V"]<1e-5 for r in test)
    assert all(r["stop_us"]>0 for r in test if r["raw_peak_V"]>340)
    assert sum(r["stop_us"]<0 for r in test)==4
    connected=rows("connected")
    assert len(connected)==306 and all(r["min_A"]>.8 and r["max_A"]<3 for r in connected)
    dropout=rows("dropout")
    assert len(dropout)==18 and all(r["residual_drive_V"]<1e-5 and 0<r["peak_V"]<340 and
            0<r["peak_A"]<4 and 1<r["stop_us"]<2.57 for r in dropout)
    assert max(r["stored_mJ"] for r in rows("decay"))>267
    runpy.run_path(str(ROOT/"scripts/assembly_review.py"))["check"]()
    runpy.run_path(str(ROOT/"scripts/evidence.py"))["studies"](rows)
    print("HOLD. Full command and failure cases remain unsafe. No independent trip in CAD.")

if __name__=="__main__":
    try:
        check()
    except (ArithmeticError,AssertionError,KeyError,ValueError,OSError) as e:
        print("Evidence check failed.",repr(e),file=sys.stderr)
        sys.exit(1)
    sys.exit(2 if "--check-order" in sys.argv else 0)
