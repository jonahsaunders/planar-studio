"""Check the exported Field Buck files against the model and each other.
Run from the directory containing study.json. Only supports this KiCad 10 plot subset.
"""
from collections import defaultdict
import csv
import json
import math
from pathlib import Path
import re
import zipfile
import sys

if not __debug__:
    raise RuntimeError("Run without -O so all assertions are checked")

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / 'manufacturing'
with open('study.json') as stream:
    data = json.load(stream)

with zipfile.ZipFile(folder / 'FieldBuck-Gerbers.zip') as archive:
    assert archive.testzip() is None and len(archive.namelist()) == 9
    plots = {n.split('FieldBuck-')[1]: archive.read(n).decode() for n in archive.namelist()}


def parse(plot):
    assert '%FSLAX46Y46' in plot and '%MOMM*%' in plot
    assert not any(s in plot for s in ('G02*', 'G03*', '%LPC*'))
    widths = {int(d): float(w) for d, w in re.findall(r'%ADD(\d+)C,([0-9.]+)', plot)}
    paths, flashes, region, component = defaultdict(list), defaultdict(list), False, ''
    for line in plot.splitlines():
        select = re.fullmatch(r'D(\d+)\*', line)
        if select:
            tool = int(select[1])
        if line.startswith('%TO.C,'):
            component = line[6:-2]
        if line == '%TD*%':
            component = ''
        if line == 'G36*':
            region = True
        if line == 'G37*':
            region = False
        match = re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*', line)
        if not match:
            continue
        point = (int(match[1]), int(match[2]))
        if match[3] == '1' and not region:
            paths[widths[tool]].append((previous, point))
        if match[3] == '3':
            flashes[component].append(point)
        previous = point
    return paths, flashes


def points(flashes):
    return {point for group in flashes.values() for point in group}


def covers(expected, actual):
    # KiCad may truncate when converting to 1 nm internal units.
    index = defaultdict(list)
    for p, q in actual:
        index[p[0]].append((p, q))
        index[q[0]].append((q, p))
    for p, q in expected:
        assert any(math.dist(p, u) < 5 and math.dist(q, v) < 5
                   for x in range(p[0]-4, p[0]+5) for u, v in index[x]), (p, q)


def edges(path, x, y, sign):
    pts = [(round((x+sign*a[0])*1e6), round(-(y+sign*a[1])*1e6)) for a in path]
    return [(p, q) for p, q in zip(pts, pts[1:]) if p != q]


outline = [(2, 0), (142, 0), (144, 2), (144, 194), (142, 196), (2, 196),
           (0, 194), (0, 2), (2, 0)]
profile = parse(plots['Edge_Cuts.gm1'])[0]
assert sum(map(len, profile.values())) == 8
covers(edges(outline, 0, 0, 1), profile[.05])
print('PASS  One 144 x 196 mm board profile with 2 mm corner chamfers.')

front, top = parse(plots['F_Cu.gtl'])
back, bottom = parse(plots['B_Cu.gbl'])
guards = []
for i, row in enumerate('ABCD'):
    y = 27.5 + 40.5*i
    for x, sign in [(35, 1), (109, -1)]:
        for layer, src in [(front, 'A'), (back, 'B')]:
            covers(edges(data['core'][src], x, y, sign), layer[.85])
        if row == 'A':
            continue
        ring = data['cases'][0 if row == 'B' else 13]['ring']
        for part in ([ring[:60], ring[69:]] if row == 'D' else [ring]):
            guards.extend(edges(part, x, y, sign))
assert len(back[2]) == len(guards) == 1516 and not front[2]
covers(guards, back[2])
print('PASS  All eight 0.85 mm spiral paths match both model layers.')
print('PASS  1516 back copper guard segments match the circular, offset and split patterns.')

def holes(which, diameter):
    drill = plots[which+'.drl']
    assert 'METRIC' in drill and re.findall(r'T\d+C([0-9.]+)', drill) == [diameter]
    return {(round(float(x)*1e6), round(float(y)*1e6))
            for x, y in re.findall(r'X([0-9.]+)Y(-[0-9.]+)', drill)}


vias = holes('PTH', '0.350')
mounts = holes('NPTH', '3.200')
assert mounts == {(x*1000000, -y*1000000) for x in (4, 140) for y in (4, 192)}
copper = points(top) & points(bottom)
assert len(vias) == 66 and all(any(math.dist(p, v) < 800 for p in copper) for v in vias)
print(f'PASS  All {len(vias)} via drills align to copper flashes on both sides within 0.8 um.')
print('PASS  Four non-plated 3.2 mm mounting holes in the expected positions.')

paste = parse(plots['F_Paste.gtp'])[1]
mask = parse(plots['F_Mask.gts'])[1]
assert points(parse(plots['B_Mask.gbs'])[1]) == mounts
assert len(points(paste)) == 90 and points(paste) <= points(mask) <= points(top) | mounts
assert set(mask) - set(paste) == {f'TP{i}' for i in range(1,44)} | {f'H{i}' for i in range(1,5)}
assert len(points(mask)) == 90 + 43 + 4
print('PASS  90 paste centers match mask and top copper. All 43 test points are paste-free.')

with open(folder / 'BOM.csv', newline='') as stream:
    bom = list(csv.DictReader(stream))
with open(folder / 'CPL.csv', newline='') as stream:
    cpl = list(csv.DictReader(stream))
refs = []
for row in bom:
    ids = row['Designator'].split(',')
    assert len(ids) == int(row['Quantity']) and re.fullmatch(r'C\d+', row['LCSC Part #'])
    refs.extend(ids)
assert len(bom) == 11 and len(refs) == len(cpl) == len(set(refs)) == 32
assert set(refs) == set(paste) == {r['Designator'] for r in cpl}
for row in cpl:
    assert row['Layer'] == 'T'
    coords = paste[row['Designator']]
    for axis, label in enumerate(['Mid X', 'Mid Y']):
        positions = [p[axis] for p in coords]
        assert abs((min(positions)+max(positions))/2 - float(row[label])*1e6) < 2
print('PASS  11 BOM groups cover all 32 top placements. CPL centers match paste extents.')
print('Scope excludes land-pattern approval, rotations in vendor libraries and electrical performance.')
