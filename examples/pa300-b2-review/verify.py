"""Verify the archived PA300 B2 evidence. A successful audit still means HOLD."""
import argparse
import csv
import hashlib
import math
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
B2 = HERE.parent / "planar-plasma-300w"
INDEX = "ca40040f12b63843aae76c5142b31a440b8d520290747b410985128853fa04ba"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check_archive(src):
    manifest = src / "MANIFEST.sha256"
    check(hashlib.sha256(manifest.read_bytes()).hexdigest() == INDEX, "Wrong B2 manifest or line endings")
    entries = manifest.read_text().splitlines()
    check(len(entries) == 170, "Missing B2 files")
    for row in entries:
        check(hashlib.sha256((src/row[66:]).read_bytes()).hexdigest() == row[:64], row[66:])
    print("170 archived files match the B2 manifest")


def cam(src):
    fab = src / "manufacturing"
    with zipfile.ZipFile(fab/"PA300-B2-CAM-REVIEW.zip") as z:
        check(len(z.namelist()) == len(set(z.namelist())) == 11, "Wrong CAM member set")
        for name in z.namelist():
            check(z.read(name) == (fab/"layers"/name).read_bytes(), name)
        return set(z.namelist())


def artwork(data):
    headers = ("%TF.CreationDate,", "%TF.GenerationSoftware,", "G04 Created by KiCad",
               "; DRILL file KiCad", "; #@! TF.CreationDate,", "; #@! TF.GenerationSoftware,")
    return [s for s in data.read_text().splitlines() if not s.startswith(headers)]


def compare(src, rerun):
    check(src.resolve() != rerun.resolve(), "Use a separate regenerated directory")
    check(cam(src) == cam(rerun), "Changed CAM member names")
    for name in cam(src):
        path = Path("manufacturing/layers")/name
        check(artwork(src/path) == artwork(rerun/path), f"Changed artwork in {name}")
    for name in ("BOM","CPL"):
        path = Path("manufacturing") / f"PA300-{name}.csv"
        check(table(src/path) == table(rerun/path), name)
    count = 0
    for f in sorted((src/"analysis").glob("*.csv")):
        old = table(f)
        new = table(rerun/"analysis"/f.name)
        check(len(old) == len(new) and old, f.name)
        count += len(old)
        for i, (a,b) in enumerate(zip(old,new), 2):
            check(list(a) == list(b), f.name)
            for key, value in a.items():
                if value != b[key]:
                    check(math.isclose(float(value), float(b[key]), rel_tol=1e-6, abs_tol=1e-8),
                          f"{f.name}, row {i}, {key}")
    check(count == 14793, "Unexpected number of simulation rows")
    print("BOM, CPL, 11 CAM members and", count, "analysis rows agree")


def hold(src):
    def data(stem):
        return table(src/"analysis"/(stem+".csv"))

    corners = data("corners")
    ring = data("driven-ringing")
    boot = data("bootstrap")
    gap = data("gap-opening")
    cases = data("sensors")
    check(len(corners) == 192 and all(int(r["within_model"]) == 1 for r in corners), "Rated results")
    check(len(ring) == 72 and sum(float(r["peak_V"]) > 1700 for r in ring) == 5, "Ringing changed")
    check(len(boot) == 162 and sum(float(r["steady_low_V"]) <= 8.05 for r in boot) == 6, "Bias changed")
    check(sum(float(r["first_charge_V"]) < 9 for r in boot) == 136, "Startup changed")
    check(len(gap) == 24 and sum(int(r["reached_6kV"]) for r in gap) == 6, "Gap model changed")
    check(sum(int(r["cases"]) for r in cases) == 60750, "Incomplete sensor sweep")
    check([int(r["stable"]) for r in cases if tuple(float(r[k]) for k in
          ("IL_tau_us","electrode_tau_us","delay_cycles")) == (1,10,2.5)] == [360], "Sensor sweep changed")
    bounds = table(HERE/"limits.csv")
    check(len(bounds) == 18 and all(int(r["cases"]) == 384 for r in bounds), "Incomplete limits sweep")
    check([int(r["head_over_340"]) for r in bounds if float(r["W"]) == 300 and
           float(r["load_Vrms"]) >= 338] == [0,288,384], "High voltage boundary changed")
    thermal = table(HERE/"thermal.csv")
    check(len(thermal) == 432 and sum(float(r["Tj_C"]) > 175 for r in thermal) == 25,
          "Thermal sensitivity changed")
    spikes = table(HERE/"bridge.csv")
    base = [r for r in spikes if float(r["maxstep_ns"]) == 1]
    key = ("vin","ohm","leak_x","edge_ns","charge_x")
    check(len(base) == len({tuple(r[k] for k in key) for r in base}) == 108, "Incomplete bridge sweep")
    check(len(spikes) == 112, "Expected four convergence runs")
    reverse = max(float(r[f"D{d}_V"]) for r in spikes for d in range(3,8))
    check(1260 < reverse < 1264 and sum(float(r["head_V"]) > 340 for r in base) == 51,
          "Bridge stress results changed")
    check(367 < max(float(r["head_V"]) for r in spikes) < 368, "Head peak changed")
    print(f"ngspice peak reverse estimate {reverse:.2f} V, "
          f"{sum(float(r['head_V']) > 340 for r in base)}/108 transient cases over 340 V")
    print("HOLD B2 | 5/72 ringing flags, 6/162 bias flags, 6/24 gap stops, 45/405 unstable")
    print("HOLD B2 | all 384 full-power 340 V requests exceed the head input target")
    print("HOLD B2 | 25/432 recovery and cooling combinations exceed 175 C")
    print("No supplier approval, first article, measured stress, protection or insulation release.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=B2, help="Untouched B2 tree with original bytes")
    parser.add_argument("--rerun", type=Path, help="Compare a regenerated B2 tree to the archive")
    parser.add_argument("--check-order", action="store_true", help="Exit 2 for the B2 engineering hold")
    args = parser.parse_args()
    check_archive(args.source)
    cam(args.source)
    if args.rerun:
        compare(args.source, args.rerun)
    hold(args.source)
    if args.check_order:
        raise SystemExit(2)
