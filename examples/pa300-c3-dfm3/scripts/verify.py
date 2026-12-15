"""Verify the C3 evidence, never authorize an order. Standard Python 3.10+."""
import csv
from itertools import product
import math
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

# Only the unchanged power-stage reference data may come from the earlier
# study. Missing current CAD, assembly and protection evidence must fail.
REFERENCE = ROOT.parent / "pa300-c3"
PRIOR = frozenset(("matched request first-extended limited spread extended bulk edge stuck "
                   "interlock latched connected dropout decay").split())


def rows(name):
    base = REFERENCE if name in PRIOR else ROOT
    with (base/"checks"/(name+".csv")).open(encoding="utf8",newline="") as f:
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

def qfn_windows(text):
    """Pin both the library footprint and the copy embedded in the board."""
    pattern = (r'\(pad "" smd roundrect\s+\(at (-?[\d.]+) (-?[\d.]+)(?: 90)?\)'
               r'\s+\(size 1\.3 1\.3\)\s+\(layers "F.Paste"\)'
               r'\s+\(roundrect_rratio 0\.1538461538\)')
    actual = sorted((float(x),float(y)) for x,y in re.findall(pattern,text))
    if actual != list(product((-.775,.775),repeat=2)):
        raise ValueError("Stale or missing U4 stencil window")


def source():
    import runpy
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    runpy.run_path(str(ROOT/"scripts/assembly_review.py"))["check"]()
    runpy.run_path(str(ROOT/"scripts/permit.py"))["validate"]()
    fp = ROOT/"hardware/CTRL.pretty/RP2350-QFN-60-1EP_7x7_P0.4mm_EP3.4x3.4mm_ThermalVias.kicad_mod"
    qfn_windows(fp.read_text(encoding="utf8"))
    for ext in ("pcb", "sch"):
        text = (ROOT/"hardware"/("PA300.kicad_"+ext)).read_text(encoding="utf8")
        assert '(rev "C3 DFM3B")' in text
        assert text.count('"PA:MountingHole_3.4mm_M3_Pad"') == 8
        if ext == "pcb":
            assert 'LAB HOLD   /   C3 DFM3B"' in text and '(useauxorigin yes)' in text
            assert text.count('(drill 3.4)') == 8
            qfn_windows(text)
        uuids = re.findall(r'\(uuid\s+"?([0-9a-f-]{36})"?\)', text)
        assert uuids and len(uuids) == len(set(uuids)), f"Duplicate object IDs in {ext}"
        for ref in ("R17", "R47", "R48"):
            reftext = '(property "Reference" "'+ref+'"'
            assert text.count(reftext) == 1, ref
            props = text.split(reftext)[1].split('(property "Reference"')[0]
            for key, value in (("Value","1k"),("MPN","0805W8F1001T5E"),("LCSC","C17513")):
                assert f'(property "{key}" "{value}"' in props, (ref,key)
    with (ROOT/"manufacturing/population-review.csv").open(encoding="utf8") as f:
        pop = list(csv.DictReader(f))
    assert len({r["Reference"] for r in pop}) == len(pop) == 133
    assert {r["Reference"] for r in pop if r["Process"]=="DNP"} == {"J7","R31","R32","R33","R34"}
    assert sum(int(r["Paste flashes"]) for r in pop) == 298
    assert all(r["Paste flashes"]=="0" for r in pop if r["Process"]=="DNP")
    assert (ROOT/"checks/no-trip.csv").read_bytes() == (REFERENCE/"checks/no-trip.csv").read_bytes()
    print("HOLD. Source inventory and passive bias only. No fabrication or power release.")


def check():
    import runpy
    expected={"F_Cu.gtl","B_Cu.gbl","In1_Cu.g1","In2_Cu.g2","F_Mask.gts","B_Mask.gbs",
              "F_Silkscreen.gto","Edge_Cuts.gm1","PTH.drl"}
    cam=ROOT/"manufacturing/cam-review"
    assert {p.name for p in cam.iterdir()}=={"PA300-"+name for name in expected}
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
    print("Failed screens: 91/162 above 300 W in any complete cycle. Reference open-cable peak V",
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
    runpy.run_path(str(ROOT/"scripts/second_pass.py"))["check"](rows)
    print("HOLD. Full command and failure cases remain unsafe. No independent trip in CAD.")

if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", action="store_true", help="also verify the rebuilt CAD and new simulation tables")
    parser.add_argument("--check-order", action="store_true", help="exit 2 on the engineering hold")
    args = parser.parse_args()
    try:
        source()
        if args.results:
            check()
    except (ArithmeticError,AssertionError,KeyError,ValueError,OSError) as e:
        print("Evidence check failed.",repr(e),file=sys.stderr)
        sys.exit(1)
    sys.exit(2 if args.check_order else 0)
