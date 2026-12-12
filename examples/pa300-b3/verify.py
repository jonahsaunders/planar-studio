"""Check the published B3 study without CAD dependencies. This is never a release test."""
import argparse
import csv
import hashlib
from itertools import product
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

BASE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audited_files():
    seen = set()
    for line in (BASE/"MANIFEST.sha256").read_text().splitlines():
        digest, path = line.split("  ", 1)
        file = BASE/path
        require(file.resolve().is_relative_to(BASE) and file.is_file(), path)
        require(path not in seen, f"duplicate manifest path {path}")
        require(hashlib.sha256(file.read_bytes()).hexdigest() == digest, f"changed file {path}")
        seen.add(path)
    files = {p.relative_to(BASE).as_posix() for p in BASE.rglob("*") if p.is_file()
             and p.name != "MANIFEST.sha256" and "__pycache__" not in p.parts
             and p.suffix not in (".pyc", ".kicad_prl", ".lck") and not p.name.startswith("~")}
    require(files == seen, f"manifest mismatch {files ^ seen}")
    print(len(seen), "file digests agree")


def rows(name, count):
    with (BASE/name).open(newline="", encoding="utf-8-sig") as stream:
        data = list(csv.DictReader(stream))
    require(len(data) == count, f"{name} has {len(data)} records, expected {count}")
    return data


def cad():
    erc = (BASE/"checks/erc.rpt").read_text()
    drc = (BASE/"checks/drc.rpt").read_text()
    require("ERC messages: 0  Errors 0  Warnings 0" in erc and "    - None" in erc, "ERC")
    for check in ("DRC violations", "unconnected pads", "Footprint errors"):
        require(f"Found 0 {check}" in drc, check)
    pin = {(p["ref"], p["pin"]):p["net"] for p in rows("checks/pads.csv", 163) if p["pin"]}
    require(len(pin) == 160, "pin count")
    netlist = ET.parse(BASE/"checks/netlist.xml")
    mapped = set()
    for net in netlist.findall("nets/net"):
        for node in net.findall("node"):
            key = (node.get("ref"), node.get("pin"))
            require(key not in mapped and pin[key] == net.get("name").lstrip("/"), f"wrong net {key}")
            mapped.add(key)
    require(mapped==set(pin), "netlist does not cover the full board")
    for i, side in enumerate("AB", 1):
        boot, hb, sw = [n+side for n in ("BOOT_", "HB_", "SW_")]
        for ref, expected in [(f"R{17+i}", ["BIAS", boot]), (f"D{i}", [hb, boot]),
                              ("C1" if i==1 else "C5", [hb, sw])]:
            require([pin[ref, p] for p in "12"] == expected, ref)
        require([pin[f"U{i}", p] for p in ("4","7","11","13")] == ["PERMIT","BIAS",sw,hb], side)
    require([pin["J4", p] for p in "1234"] == ["VHOT","PRI_GND","PERMIT","BIAS"], "J4")
    parts = {p["Designator"]:p for p in rows("checks/parts.csv", 44)}
    cpl = {p["Designator"] for p in rows("manufacturing/PA300-CPL.csv", 44)}
    placed = set()
    for row in rows("manufacturing/PA300-BOM.csv", 14):
        refs = row["Designator"].split(",")
        require(len(refs) == int(row["Qty"]), str(refs))
        for ref in refs:
            p = parts[ref]
            require(ref not in placed and p["LCSC"] == row["LCSC Part #"], ref)
            require(p["Footprint"].split(":")[-1] == row["Footprint"], ref)
            require(all(p[k] == row[k] for k in ("Manufacturer","MPN","Comment")), ref)
            placed.add(ref)
    require(placed == cpl == set(parts) and len(placed) == 44 and not cpl & {"J3","J4","J7"}, "placement set")
    models = [p["file"] for p in rows("checks/models.csv", 64) if p["file"]]
    require(len(models)==60 and len(set(models))==17, "model inventory")
    require(all((BASE/"design/PA300/models"/m).is_file() for m in models), "missing model")
    require(all(float(p["radial_room_mm"])>0 for p in rows("checks/fit.csv", 52)), "nominal fit")
    require(all(float(p["min_body_gap_mm"])>0 for p in rows("checks/assembly-gaps.csv", 86)), "body gap")
    rows("checks/drills.csv", 179)
    rows("checks/paste.csv", 102)
    with zipfile.ZipFile(BASE/"manufacturing/PA300-B3-CAM-REVIEW.zip") as z:
        require(len(z.namelist()) == len(set(z.namelist())) == 11, "CAM contents")
        for name in z.namelist():
            require(Path(name).name == name and z.read(name) == (BASE/"manufacturing/layers"/name).read_bytes(), name)
    print("KiCad reports, nets, placements, fit tables and CAM archive agree")


def study(name, n):
    data = [{k:float(v) for k,v in row.items()} for row in rows(name+".csv", n)]
    require(all(math.isfinite(v) for row in data for v in row.values()), name)
    parameters = {"control":3, "bias":7, "reservoir":6, "cooling":6, "damping":8,
                  "paired":6, "diversion":6, "interruption":6}.get(name,10)
    keys = [tuple(r.values())[:parameters] for r in data]
    require(len(set(keys))==n, f"{name} duplicated cases")
    return data


def results():
    for name, count in [("switching",168), ("regulation",166), ("duration",9), ("tolerance",144)]:
        data = study(name, count)
        grid = [p for p in data if p["maxstep_ns"] == 1]
        if name in ("switching", "regulation"):
            mid = 270 if name=="switching" else 300
            keys = ("vin","ohm","leak_x","edge_ns","charge_x")
            expected = set(product((115,125),(34,mid,375),(1,2,3),(20,80,200),(.75,1,1.25)))
            require(len(grid)==162 and {tuple(p[k] for k in keys) for p in grid}==expected, name)
        over = sum(p["head_V"]>340 for p in grid)
        require(over == (46 if name=="switching" else 0), f"{name} overvoltage count {over}")
        if name != "switching":
            require(all(p["head_V"]<340 and p["load_peak_A"]<3 and 280<p["load_last_W"]<=300
                        for p in data), name+" load regression")
        print(name, len(grid), "cases,", over, "above 340 V, max", max(p["head_V"] for p in data), "V")
    bias = study("bias",1152)
    require(all(10 <= p["minimum_V"] <= p["upper_rail_V"] <= 17 and p["first_20us_V"] >= 10 for p in bias), "bias")
    startup = study("reservoir",480)
    require(sum(p["capacitance_ratio"] >= 10 for p in startup)==320 and
            all(min(p["VDD_min_V"],p["HB_HS_20us_V"])>=10 for p in startup), "finite startup")
    control = study("control",150)
    require(sum(p["cases"] for p in control)==60750 and sum(p["B2_unstable"] for p in control)==446, "baseline")
    require(all(max(p["B3_rho"],p["worst_error_rho"]) < 1 and
                p["B3_unstable"] == p["unstable_at_four_error_corners"] == 0 for p in control), "poles")
    require(max(p["peak_V"] for p in study("damping",576)) < 1200, "damping regression")
    require(max(p["uneven_Tj_C"] for p in study("cooling",432)) < 155, "thermal regression")
    short = study("interruption",288)
    require(3.66 < min(p["continuous_4A_us"] for p in short) < 3.67 and
            sum(p["A_4us"]>=4 for p in short)==24, "forced short baseline")
    single, paired = study("diversion",144), study("paired",144)
    require(sum(p["bus_peak_V"]>340 for p in single)==87, "single path baseline")
    require(all(p["bus_peak_V"]<340 and p["gap_peak_V"]<925 and p["dump_mJ"]>0
                and p["inlet_mJ"]>0 for p in paired), "paired path regression")
    print("Bias, poles, damping, temperature and first-interruption studies match the review")


def replay():
    # Use the saved SPICE decks, without regenerating them from the circuit templates.
    import switching
    for name, file, count, metric in [
        ("switching", "bridge.cir", 168, lambda r:max(r[f"D{i}_V"] for i in range(3,8))),
        ("regulation", "regulated.cir", 166, lambda r:r["head_V"]),
    ]:
        data = study(name, count)
        case = max((r for r in data if r["maxstep_ns"]==1), key=metric)
        inputs = tuple(case[k] for k in switching.FIELDS[:10])
        source = (BASE/file).read_text(encoding="ascii")
        run = switching.engine(lambda *args:source)
        values = run(inputs)
        require(len(values)==len(switching.FIELDS)-10, "replay field count")
        for key, calculated in zip(switching.FIELDS[10:], values):
            require(math.isclose(case[key], calculated, rel_tol=2e-6, abs_tol=1e-8),
                    f"{file} {key} stored {case[key]} replay {calculated}")
        print(file, "reproduced", len(values), "metrics")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-order", action="store_true", help="exit 2 on engineering hold")
    parser.add_argument("--regenerated", action="store_true", help="skip byte comparison on a regenerated copy")
    parser.add_argument("--replay", action="store_true", help="run both stored ngspice decks")
    args = parser.parse_args()
    if not args.regenerated:
        audited_files()
    cad()
    results()
    if args.replay:
        replay()
    print("HOLD. No fabrication or energization approval. Read README.md.")
    return 2 if args.check_order else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        sys.exit(f"HOLD. Verification failed: {exc}")
