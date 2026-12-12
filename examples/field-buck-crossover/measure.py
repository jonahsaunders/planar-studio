"""Generate a scan sheet or score calibrated fundamental pickup on one board per CSV."""
import argparse
import csv
import math
from pathlib import Path

FIELDS = ("row", "dx_mm", "dy_mm", "z_mm", "X_right_mm", "Y_down_mm",
          "fundamental_Hz", "pickup_uVrms", "floor_uVrms", "mode")


def grid(rows):
    for row in rows:
        y = 26+36*"ABSC".index(row)
        for step in range(5):
            for i in range(-4, 5):
                for j in range(-4, 5):
                    yield row, i/8, j/8, 4.5+step/4, 32.4+i/8, y-j/8


def template(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        for row, dx, dy, z, x, y in grid(rows):
            writer.writerow([row, dx, dy, z, round(x, 3), y, "", "", "", ""])
    print(path, len(rows)*405, "powered scan points")


def number(record, name, line, allow_zero=False):
    v = float(record[name])
    if not math.isfinite(v) or v < 0 or (not allow_zero and not v):
        raise ValueError(f"line {line} invalid {name}")
    return v


def score(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not set(FIELDS).issubset(reader.fieldnames or []):
            raise ValueError("Missing columns, see template")
        records = list(reader)
    rows = {r["row"] for r in records}
    if not set("AB") <= rows <= set("ABSC"):
        raise ValueError("Expected complete rows A and B and optionally S or C")
    expected = {(r, dx, dy, z): (x, y) for r, dx, dy, z, x, y in grid(rows)}
    data = {r: [] for r in rows}
    for n, a in enumerate(records, 2):
        row = a["row"]
        key = (row, float(a["dx_mm"]), float(a["dy_mm"]), float(a["z_mm"]))
        if key not in expected:
            raise ValueError(f"line {n} repeated or invalid point {key}")
        x, y = expected.pop(key)
        if not (abs(number(a, "X_right_mm", n)-x) < 1e-5 and
                abs(number(a, "Y_down_mm", n)-y) < 1e-5):
            raise ValueError(f"line {n} inconsistent coordinates")
        mode = a["mode"].strip().upper()
        if mode != "PWM":
            raise ValueError(f"line {n} requires a steady PWM scan. Report other modes separately.")
        data[row].append((number(a, "pickup_uVrms", n, True), key[1:],
                          number(a, "floor_uVrms", n), number(a, "fundamental_Hz", n)))
    if expected:
        raise ValueError(f"Missing {len(expected)} grid points")
    peaks = {}
    for row in sorted(rows):
        v, point, _, _ = max(data[row])
        floor = max(p[2] for p in data[row])
        freq = [p[3] for p in data[row]]
        print(f"{row} peak {v:.4g} uVrms at {point} mm, highest floor {floor:.4g} uVrms, "
              f"frequency {min(freq):g} to {max(freq):g} Hz")
        if v <= floor:
            print(f"{row} unresolved relative to its maximum floor")
        else:
            peaks[row] = v
            if v < 3.163*floor:
                print(f"{row} less than 10 dB above floor, check measurement uncertainty")
    if not set("AB").issubset(peaks):
        raise ValueError("A or B unresolved. Improve sensitivity before scoring.")
    result = 20*math.log10(peaks["A"]/peaks["B"])
    print(f"{path.name}   A/B fundamental reduction {result:.3f} dB   target >= 10 dB")
    print("Check uncertainty, regulation, efficiency and temperature separately.")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["template", "score"])
    parser.add_argument("file", type=Path)
    parser.add_argument("--rows", choices=["AB", "ABSC"], default="ABSC")
    args = parser.parse_args()
    if args.action == "template":
        template(args.file, args.rows)
    else:
        score(args.file)

