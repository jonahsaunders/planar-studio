"""Audit this project's KiCad 10 CAM, fixture, assembly and model outputs. Python 3.10+."""
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
import csv
import json
import re
import struct
import sys

ROOT = Path(__file__).resolve().parent
BUILD = Path(sys.argv[1]) if len(sys.argv) == 2 else ROOT
MFG = BUILD / "manufacturing"
REV = BUILD / "review"
if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")


def mm(x, y):
    return round(x * 1e6), round(y * 1e6)


def table(f):
    with f.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def edge(p, q):
    return tuple(sorted((p, q)))


def strokes(body, width):
    """Read the simple circular strokes in these metric, absolute 4.6 plots."""
    assert "%FSLAX46Y46*%" in body and "%MOMM*%" in body
    widths = {int(n): float(w) for n, w in re.findall(r"%ADD(\d+)C,([\d.]+)\*%", body)}
    out = Counter()
    here = tool = None
    area = False
    for line in body.splitlines():
        if line in ("G36*", "G37*"):
            area = line == "G36*"
        if m := re.fullmatch(r"D(\d+)\*", line):
            tool = int(m[1])
        if m := re.fullmatch(r"X(-?\d+)Y(-?\d+)D0(\d)\*", line):
            x, y, op = map(int, m.groups())
            if op == 1 and not area and widths.get(tool) == width:
                out[edge(here, (x, y))] += 1
            here = (x, y)
    return out


def flashes(body):
    return Counter((int(x), int(y)) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)D03\*", body))


def holes(body, size):
    assert re.findall(r"^T\d+C([\d.]+)", body, re.M) == [size] and "METRIC" in body
    return Counter(mm(float(x), float(y)) for x, y in re.findall(r"^X([\d.]+)Y([\d.]+)", body, re.M))


def take(seen, pair):
    # Integer nm conversion can truncate one coordinate by 1 nm.
    if not seen[pair]:
        near = [e for e in seen if max(abs(i-j) for v, w in zip(pair, e)
                                       for i, j in zip(v, w)) <= 1]
        assert len(near) == 1, pair
        pair = near[0]
    assert seen.pop(pair) == 1, pair


with ZipFile(MFG / "Crossover-Gerbers.zip") as z:
    assert z.testzip() is None and len(z.namelist()) == 9
    files = {name.removeprefix("Crossover-"): z.read(name).decode() for name in z.namelist()}
    assert "F_Silkscreen.gbr" in files
front, back = (files[x + "_Cu.gbr"] for x in "FB")
layers = [strokes(body, .95) for body in (front, back)]
plated = holes(files["PTH.drl"], "0.350")
mounts = holes(files["NPTH.drl"], "3.200")
assert mounts == Counter(mm(x, y) for x in (4, 96) for y in (4, 156))
assert plated == flashes(back) and plated <= flashes(front) and len(plated) == 64
outline = list(zip([1.5, 98.5, 100, 100, 98.5, 1.5, 0, 0],
                   [160, 160, 158.5, 1.5, 0, 0, 1.5, 158.5]))
assert strokes(files["Edge_Cuts.gbr"], .05) == Counter(
    edge(mm(*p), mm(*q)) for p, q in zip(outline, outline[1:] + outline[:1]))
print("Profile 100 x 160 mm, 64 plated vias, 4 nonplated mounting holes")
for r, k in enumerate("ABS"):
    data = json.loads((ROOT / "model" / (k + ".json")).read_text())
    path = data["path"]
    assert data["w"] == .95
    for x0 in (32, 80):
        def pos(pt):
            return mm(x0 + pt[0], 134 - r*36 + pt[1])
        nv = 0
        for p, q in zip(path, path[1:]):
            if p[2] != q[2]:
                assert pos(p) == pos(q) and plated.pop(pos(p)) == 1
                nv += 1
            else:
                take(layers[int(p[2] < 0)], edge(pos(p), pos(q)))
        print(k, "powered" if x0 == 32 else "passive", len(path)-nv-1,
              "matched winding segments,", nv, "matched winding vias")
assert len(plated) == 40
for y in (134, 98, 62, 26):
    take(layers[0], edge(mm(18.31, y+.68), mm(19.50, y+.68)))
assert not any(layers), [len(c) for c in layers]

parts = {}
for row in table(MFG / "BOM.csv"):
    group = row["Designator"].split(",")
    assert len(group) == int(row["Quantity"])
    for ref in group:
        assert ref not in parts
        parts[ref] = (row["LCSC Part #"], row["MPN"])
spec = {"U": ("C3189971", "TPS6282533DMQR"), "C": ("C15850", "CL21A106KAYNNNE"),
        "L": ("C668312", "DFE201612E-R47M=P2")}
centres = {"L4": (20.35, 26, -90), "L8": (68.35, 26, -90)}
for r in range(4):
    y = 134-36*r
    centres[f"U{r+1}"] = (16.45, y+.68, 0)
    centres[f"C{3*r+1}"] = (15.95, y+2.72, 0)
    centres[f"C{3*r+2}"] = (17.75, y-2.85, 0)
    centres[f"C{3*r+3}"] = (17.75, y-5.10, 0)
assert parts == {ref: spec[ref[0]] for ref in centres}
cpl = table(MFG / "CPL.csv")
assert Counter(r["Designator"] for r in cpl) == Counter(centres.keys())
paste = Counter()
for row in cpl:
    ref = row["Designator"]
    x, y, angle = centres[ref]
    assert row["Layer"] == "T" and float(row["Rotation"]) == angle
    assert mm(x, y) == mm(float(row["Mid X"]), float(row["Mid Y"]))
    offsets = {"U": [(i, j) for i in (-.65, .45) for j in (-.5, 0, .5)],
               "C": [(-.95, 0), (.95, 0)], "L": [(0, -.725), (0, .725)]}
    paste.update(mm(x+i, y+j) for i, j in offsets[ref[0]])
actual = flashes(files["F_Paste.gbr"])
assert len(actual) == actual.total() == len(paste) == 52
for px, py in paste:
    assert sum(max(abs(x-px), abs(y-py)) <= 1 for x, y in actual) == 1
paste = actual
fixture = table(ROOT / "review" / "Fixture.csv")
pads = Counter(mm(float(r["X_mm_right"]), 160-float(r["Y_mm_down"])) for r in fixture)
assert len(pads) == 32
assert flashes(files["F_Mask.gbr"]) == paste + pads + mounts
assert flashes(files["B_Mask.gbr"]) == mounts
assert (paste + pads) <= flashes(front)
assert strokes(files["F_Mask.gbr"], .52) == Counter(
    edge(mm(18.42, y+.68), mm(18.73, y+.68)) for y in (134, 98, 62, 26))
print("3 BOM lines, 18 top placements, 52 paste apertures, 32 fixture pads, 4 SW windows")
glb = (REV / "Crossover.glb").read_bytes()
scene = json.loads(glb[20:20 + struct.unpack_from("<I", glb, 12)[0]])
nodes = scene["nodes"]
refs = [node.get("name") for node in nodes if node.get("name") in centres]
assert Counter(refs) == Counter(centres.keys())
for node in nodes:
    if node.get("name") in centres:
        assert any("mesh" in nodes[c] for c in node["children"])
        x, y, angle = centres[node["name"]]
        gx, gz, gy = node["translation"]
        assert mm(1000*gx, -1000*gy) == mm(x, y) and .0015 < gz < .0017
step = (REV / "Crossover.step").read_text(encoding="ascii")
refs = re.findall(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\('\d+','([UCL]\d+)'", step)
assert Counter(refs) == Counter(centres.keys())
pcb = (ROOT / "kicad" / "Crossover.kicad_pcb").read_text(encoding="utf-8")
links = re.findall(r'\(model "\$\{KIPRJMOD\}/(models/[^"]+\.step)"', pcb)
assert len(links) == 18 and len(set(links)) == 3
assert all((ROOT / "kicad" / link).is_file() for link in links)
print("All 18 fitted references present in STEP and GLB, 3 project-local component models")
print("PASS for these file checks only. Supplier review and bench validation pending.")

