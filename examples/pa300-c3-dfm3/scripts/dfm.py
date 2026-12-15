"""PA300 C3 manufacturing review. KiCad 10 Python and kicad-cli. Never emit order files."""
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import csv
import io
from itertools import combinations
import json
import math
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "hardware/PA300.kicad_pcb"
REVIEW = ROOT / "manufacturing"
DNP = {"J7", "R31", "R32", "R33", "R34"}
PTH = set("C4 C8 C35 C36 D3 D4 D5 D6 D7 D8 Q1 Q2 Q3 Q4 R41 R42 R43 R44 R45 R46".split())
EDGES = [(10, 105), (121, 355), (371, 474)]
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def reference(ref):
    name, num = re.fullmatch(r"([A-Z]+)(\d+)", ref).groups()
    return name, int(num)


def check_paste(text, expected):
    """Compare individual KiCad X2 flashes including repeated pads, in nanometres."""
    require("%MOMM*%" in text and "%FSLAX46Y46*%" in text and
            "%TF.FileFunction,Paste,Top*%" in text, "Unexpected paste file or units")
    actual = Counter()
    ref = None
    for line in text.splitlines():
        if line.startswith("%TO.C,"):
            ref = line[6:-2]
        elif line == "%TD*%":
            ref = None
        elif line.startswith("X"):
            match = re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*", line)
            require(match and ref and ref not in DNP, f"Unexpected paste at {ref} {line}")
            actual[ref, int(match[1]), int(match[2])] += 1
    require(actual == expected, f"Paste missing {expected-actual}, extra {actual-expected}")
    return actual.total()


def drill_hits(text, *, classified=False):
    """KiCad metric Excellon with G85 slots. Retain the actual diameters and centres."""
    require("METRIC" in text and "G90" in text and "decimal" in text, "Drill format changed")
    tools, hits = {}, Counter()
    tool = kind = None
    for line in text.splitlines():
        if line.startswith("; #@! TA.AperFunction,"):
            kind = line.rsplit(",", 1)[-1]
        if line.startswith("T"):
            name, sep, diameter = line.partition("C")
            if sep:
                require(name not in tools, f"Duplicate tool {name}")
                tools[name] = round(float(diameter)*1000), kind
                kind = None
            else:
                tool, purpose = tools[name]
        if line.startswith("X"):
            match = re.fullmatch(r"X([\d.]+)Y([\d.]+)(?:G85X([\d.]+)Y([\d.]+))?", line)
            require(tool and match, f"Unexpected drill hit {line}")
            x, y, x2, y2 = [round(float(t)*1000) if t else None for t in match.groups()]
            if x2 is None:
                x2, y2 = x, y
            hit = ((x+x2)/2, (y+y2)/2, tool+abs(x-x2), tool+abs(y-y2))
            hits[(*hit, purpose) if classified else hit] += 1
    return hits


def qfn_area(paste, mask):
    """Read the actual KiCad RoundRect flashes, independent of D-code numbering."""
    def areas(text, sites):
        apertures, found = {}, {}
        code = ref = None
        for line in text.splitlines():
            definition = re.fullmatch(r"%ADD(\d+)RoundRect,([^*]+)\*%", line)
            if definition:
                apertures[definition[1]] = definition[2]
            if line.startswith("%TO.C,"):
                ref = line[6:-2]
            elif line == "%TD*%":
                ref = None
            select = re.fullmatch(r"D(\d+)\*", line)
            if select:
                code = select[1]
            flash = re.fullmatch(r"X(\d+)Y(\d+)D03\*", line)
            if ref != "U4" or not flash:
                continue
            xy = int(flash[1]), int(flash[2])
            if xy not in sites:
                continue
            require(code in apertures and xy not in found, "Unexpected U4 aperture")
            radius, *values, rotation = map(float, apertures[code].split("X"))
            side, nominal = sites[xy]
            d = round(side/2 - nominal, 6)
            corners = set(zip(values[::2], values[1::2]))
            require(radius == nominal and rotation % 90 == 0 and len(values) == 8 and
                    corners == {(x,y) for x in (-d,d) for y in (-d,d)}, "U4 aperture changed")
            found[xy] = side**2 - (4-math.pi)*radius**2
        require(found.keys() == sites.keys(), "Missing U4 exposed-pad openings")
        return sum(found.values())

    windows = {(x,y): (1.14,.2375) for x in (23350000,24650000) for y in (115350000,116650000)}
    return areas(paste, windows) / areas(mask, {(24000000,116000000): (3.4,.153)})


def special_drills(text):
    """Equal diameters can refer to radically different hole treatments."""
    require("; #@! TF.FileFunction,Plated,1,4,PTH" in text, "Expected plated through holes")
    hits = drill_hits(text, classified=True)
    kinds = Counter(h[-1] for h in hits.elements())
    require(kinds == {"ViaDrill": 259, "ComponentDrill": 81}, f"Drill purposes {kinds}")
    caps = {(x, y) for x in (22700, 24000, 25300) for y in (114700, 116000, 117300)}
    found = Counter((x, y) for x,y,w,h,kind in hits.elements()
                    if w == h == 250 and kind == "ComponentDrill")
    require(found == Counter(caps), "Wrong U4 fill locations or tool type")
    require(sum(w == h == 250 and kind == "ViaDrill"
                for x,y,w,h,kind in hits.elements()) == 66, "Check 0.25 mm vias")
    slots = Counter((x,y,w,h) for x,y,w,h,kind in hits.elements() if w != h and kind == "ComponentDrill")
    require(slots == Counter([(1720,113270,1400,700), (1720,118730,1400,700),
                              (4720,113580,1300,650), (4720,118420,1300,650)]), "Check J3 slots")
    mounts = Counter((x, y) for x,y,w,h,kind in hits.elements()
                     if w == h == 3400 and kind == "ComponentDrill")
    require(mounts == Counter((x,y) for x in (9000,155000,294000,475000) for y in (8000,152000)),
            "Check eight 3.4 mm finished mounting holes")


def stackup(job):
    """Verify the individual materials in the job, independently of total thickness."""
    specs = job["GeneralSpecs"]
    require((specs["ProjectId"]["Revision"], specs["LayerNumber"], specs["BoardThickness"],
             specs["Finish"], specs["EdgePlating"]) == ("C3 DFM3A", 4, 2, "ENIG", True), "Wrong job")
    layers = job["MaterialStackup"]
    build = [(item["Type"], item["Thickness"], item.get("Material"))
             for item in layers if item["Type"] in ("Copper", "Dielectric")]
    foil = ("Copper", .07, None)
    outer = ("Dielectric", .24, "FR4")
    require(build == [foil, outer, foil, ("Dielectric", 1.24, "FR4"), foil, outer, foil],
            f"Wrong copper or dielectric construction {build}")
    require([a["Color"] for a in layers if a["Type"] == "SolderMask"] == ["Black", "Black"],
            "Check mask colours")


def profile(text):
    require("%MOMM*%" in text and "%FSLAX46Y46*%" in text, "Profile units")
    edges = defaultdict(list)
    for line in text.splitlines():
        if not line.startswith("X"):
            continue
        m = re.fullmatch(r"X(\d+)Y(\d+)D0([12])\*", line)
        require(m, f"Expected a straight profile segment {line}")
        point = int(m[1])/1e6, int(m[2])/1e6
        if m[3] == "1":
            edges[start].append(point)
            edges[point].append(start)
        start = point
    boxes = []
    while edges:
        pending = [next(iter(edges))]
        points = set()
        while pending:
            p = pending.pop()
            if p not in points:
                points.add(p)
                adjacent = edges.pop(p)
                require(len(set(adjacent)) == len(adjacent) == 2, f"Open or forked cut {p}")
                pending.extend(adjacent)
        x, y = zip(*points)
        boxes.append((len(points), min(x), min(y), max(x), max(y)))
    require(sorted(boxes) == [(8, 0, 0, 484, 160), (8, 203.5, 26.5, 244.5, 39),
                              (8, 203.5, 71.5, 244.5, 88.5), (8, 203.5, 121, 244.5, 133.5)],
            f"Profile or cutouts changed {boxes}")


def assembly(board, xml, k):
    parts = {s.get("ref"): s for s in xml.findall("components/comp")}
    fp = {f.GetReference(): f for f in board.GetFootprints()}
    require(len(fp) == len(board.GetFootprints()) == 133 and
            set(parts) == set(fp) - {"FID1", "FID2", "FID3"}, "Reference mismatch")
    require({r for r, f in fp.items() if f.IsDNP()} == DNP, "Check open links and J7")
    rows, bom, paste = [], defaultdict(list), Counter()
    for ref in sorted(fp, key=reference):
        f = fp[ref]
        value, footprint = f.GetValue(), f.GetFPIDAsString()
        manufacturer = mpn = ""
        if ref in parts:
            s = parts[ref]
            flags = {p.get("name") for p in s.findall("property")}
            require((s.findtext("value"), s.findtext("footprint"), "dnp" in flags,
                     "exclude_from_bom" in flags) ==
                    (value, footprint, f.IsDNP(), f.IsExcludedFromBOM()), f"CAD mismatch {ref}")
        if ref in DNP:
            process = "DNP"
        elif f.IsExcludedFromBOM():
            process = {"H": "Chassis", "J": "Harness", "T": "Magnetics", "L": "Magnetics",
                       "FID": "Fiducial", "TP": "Probe pad"}[reference(ref)[0]]
        else:
            process = "Through-hole" if ref in PTH else "Mixed" if ref == "J3" else "SMT"
            manufacturer, mpn = [f.GetFieldText(key).strip() for key in ("Manufacturer", "MPN")]
            require(manufacturer and mpn and all(s.findtext(f"fields/field[@name='{key}']") == item
                    for key, item in [("Manufacturer", manufacturer), ("MPN", mpn)]),
                    f"Missing or conflicting sourcing data {ref}")
            bom[process, value, footprint, manufacturer, mpn].append(ref)

        count = 0
        for pad in f.Pads():
            pin = pad.GetNumber()
            require(not pad.IsOnLayer(k.B_Paste), f"Unexpected underside paste {ref}")
            needed = process in ("SMT", "Mixed")
            if ref == "U4":
                needed = pin != "61"  # Centre copper has four separate unnumbered windows.
            if ref == "J3" and pin == "6":
                needed = pad.GetPosition().x == 1450000  # Two inner shell lands only.
            require(pad.IsOnLayer(k.F_Paste) == needed, f"Paste layer {ref}.{pin}")
            if needed:
                p = pad.GetPosition() + pad.GetOffset()  # J3 shell lands have 50 um offsets.
                paste[ref, p.x, 160000000-p.y] += 1
                count += 1
        if ref in ("U4", "J3"):
            require(count == {"U4": 64, "J3": 7}[ref], f"Paste windows {ref}")
        p = f.GetPosition()
        require(not f.IsFlipped(), f"Unexpected back placement {ref}")
        rows.append(["HOLD", ref, process, value, footprint, manufacturer, mpn,
                     p.x/1e6, 160-p.y/1e6, f.GetOrientationDegrees(), count])
    require(Counter(row[2] for row in rows) ==
            Counter({"SMT": 81, "Mixed": 1, "Through-hole": 20, "DNP": 5, "Probe pad": 8,
                     "Fiducial": 3, "Chassis": 8, "Magnetics": 2, "Harness": 5}), "Population changed")
    grouped = [["HOLD", " ".join(refs), len(refs), *key] for key, refs in bom.items()]
    return rows, grouped, paste


def drilling(board, k):
    hits = Counter()
    for f in board.GetFootprints():
        for p in f.Pads():
            d = p.GetDrillSize()
            if d.x:
                require(p.GetAttribute() == k.PAD_ATTRIB_PTH, "Unexpected NPTH")
                dx, dy = d.x, d.y
                if round(p.GetOrientationDegrees()) % 180:
                    dx, dy = dy, dx
                pos = p.GetPosition()
                hits[pos.x/1000, 160000-pos.y/1000, dx/1000, dy/1000] += 1
    for t in board.GetTracks():
        if isinstance(t, k.PCB_VIA):
            p, d = t.GetPosition(), t.GetDrillValue()/1000
            hits[p.x/1000, 160000-p.y/1000, d, d] += 1
    require(hits.total() == 340 and sum(q for (*_, w, h), q in hits.items() if w != h) == 4,
            "Drill or slot count changed")
    for x in (22700, 24000, 25300):
        for y in (114700, 116000, 117300):
            require(hits[x, y, 250, 250] == 1, "Check U4 filled and capped holes")
    return hits


def compare_drills(holes, wanted):
    # KiCad Excellon has 1 um resolution. Accept either rounding of a half unit.
    remaining = holes.copy()
    for x, y, w, h in wanted.elements():
        matches = [(u, v, a, b) for u, v, a, b in remaining
                   if (a, b) == (w, h) and abs(u-x) <= 0.5 and abs(v-y) <= 0.5]
        require(len(matches) == 1, f"Missing or ambiguous drill at {x}, {y} um")
        remaining[matches[0]] -= 1
        if not remaining[matches[0]]:
            del remaining[matches[0]]
    require(not remaining, f"Unexpected drills {remaining}")


def check_edges(board, k):
    expected = Counter((layer, net, x, end, y)
                       for layer in (k.F_Cu, k.B_Cu)
                       for net, y in [("/CASE_N", 1.7), ("/CASE_S", 158.3)]
                       for x, end in EDGES)
    actual = Counter()
    for t in board.GetTracks():
        if isinstance(t, k.PCB_VIA) or t.GetNetname() not in ("/CASE_N", "/CASE_S"):
            continue
        if t.GetWidth() == 3400000 and t.GetStartY() == t.GetEndY():
            x1, x2 = sorted([t.GetStartX()/1e6, t.GetEndX()/1e6])
            actual[t.GetLayer(), t.GetNetname(), x1, x2, t.GetStartY()/1e6] += 1
    require(actual == expected, "Check the six selective edge spans")


def jlcpcb(board, k):
    """Project checks against the published four-layer, 2 oz process limits."""
    require(board.GetCopperLayerCount() == 4, "Check stack")
    pads = [(f.GetReference(), p) for f in board.GetFootprints() for p in f.Pads()]
    for ref, p in pads:
        if p.GetDrillSize().x:
            ring = min(a-b for a, b in zip(p.GetSize(), p.GetDrillSize())) / 2e6
            require(ring >= 0.254, f"Annular ring {ref}.{p.GetNumber()}")
    settings = json.loads(BOARD.with_suffix(".kicad_pro").read_text(encoding="utf8"))
    rules = settings["board"]["design_settings"]["rules"]
    require(min(rules["min_clearance"], rules["min_track_width"]) >= .16, "2 oz floor")
    require(all(min(z.GetLocalClearance(),z.GetMinThickness()) >= 160000
                for z in board.Zones()), "Pour rules below fabrication floor")
    for t in board.GetTracks():
        if not isinstance(t, k.PCB_VIA):
            require(t.GetWidth() >= 160000, f"Trace width {t.GetNetname()}")
    # Screen the two distinct parallel legs before their intentional junctions.
    # Ordinary net-to-net clearance rules do not catch a thin same-net channel.
    for branch in ("A", "B"):
        net = "/SW_"+branch
        tracks = [t for t in board.GetTracks() if not isinstance(t, k.PCB_VIA)
                  and t.GetNetname() == net and t.GetLayer() == k.F_Cu]
        diagonal = next(t for t in tracks if t.GetWidth() == 600000
                        and abs(t.GetEndY()-t.GetStartY()) == 2410000)
        trunk = next(t for t in tracks if t.GetWidth() == 3600000
                     and abs(t.GetEndY()-t.GetStartY()) == 5450000)
        gap = diagonal.GetEffectiveShape(k.F_Cu).GetClearance(trunk.GetEffectiveShape(k.F_Cu))
        require(gap >= 250000, f"{net} HS return channel below 0.25 mm")
        print(net, "parallel gap (mm)", gap/1e6)
    # The three fiducials have enlarged mask openings.
    for layer, mask in [(k.F_Cu, k.F_Mask), (k.B_Cu, k.B_Mask)]:
        windows = []
        for ref, p in pads:
            if p.IsOnLayer(mask) and p.IsOnLayer(layer):
                margin = p.GetSolderMaskExpansion(mask)
                require(margin == (1000000 if ref.startswith("FID") else 0), f"Mask at {ref}")
                windows.append(((ref, p.GetNumber()), p.GetEffectiveShape(layer), margin))
        for (a, x, mx), (b, y, my) in combinations(windows, 2):
            if a != b:
                require(x.GetClearance(y) - mx - my >= 200000, f"Mask web {a} to {b}")
    print("JLCPCB four-layer screen. 0.16 mm minimum track width. Confirm 0.20 mm QFN lands with CAM.")


def table(name, header, rows, write):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    data = out.getvalue().encode("utf-8")
    path = REVIEW / name
    if write:
        path.write_bytes(data)
    else:
        require(path.read_bytes() == data, f"Stale {name}")


def cam_content(text):
    """Only export dates may differ for a repeat plot with the same KiCad."""
    return [l for l in text.splitlines() if not l.startswith((
        "%TF.CreationDate,", "G04 Created by KiCad (PCBNEW ",
        "; #@! TF.CreationDate,", "; DRILL file KiCad "))]


def run(write=False):
    import pcbnew as k
    board = k.LoadBoard(str(BOARD))
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        def cli(*args):
            subprocess.run(["kicad-cli", *args], check=True, stdout=subprocess.DEVNULL)
        cli("sch", "export", "netlist", "--format", "kicadxml", "-o", path/"net.xml",
            BOARD.with_suffix(".kicad_sch"))
        rows, bom, expected = assembly(board, ET.parse(path/"net.xml"), k)
        check_edges(board, k)
        jlcpcb(board, k)
        cli("pcb", "export", "gerbers", "--use-drill-file-origin", "--check-zones",
            "--layers", LAYERS, "-o", tmp, BOARD)
        cli("pcb", "export", "drill", "--drill-origin", "plot", "--excellon-separate-th",
            "--excellon-units", "mm", "--excellon-oval-format", "alternate", "-o", tmp, BOARD)
        def read(name):
            return (path/("PA300-"+name)).read_text(encoding="utf8")
        stackup(json.loads(read("job.gbrjob")))
        for file in ("F_Cu.gtl", "In1_Cu.g1", "In2_Cu.g2", "B_Cu.gbl", "F_Mask.gts",
                     "B_Mask.gbs", "F_Silkscreen.gto"):
            require("D03*" in read(file) or "D01*" in read(file), f"Empty {file}")
        profile(read("Edge_Cuts.gm1"))
        strokes = re.findall(r"%ADD\d+C,([\d.]+)\*%", read("F_Silkscreen.gto"))
        require(strokes and min(map(float, strokes)) >= 0.15, "Thin legend stroke")
        require(check_paste(read("F_Paste.gtp"), expected) == 298, "Paste count changed")
        require(not drill_hits(read("NPTH.drl")), "Unexpected NPTH holes")
        coverage = qfn_area(read("F_Paste.gtp"), read("F_Mask.gts"))
        print(f"U4 nominal aperture area {coverage:.2%}. Confirm the stencil with the assembler.")
        special_drills(read("PTH.drl"))
        holes = drill_hits(read("PTH.drl"))
        wanted = drilling(board, k)
        compare_drills(holes, wanted)
        if write:
            # Bare-board review only. Keep the stencil outside the board artwork.
            dest = REVIEW / "cam-review"
            dest.mkdir(parents=True, exist_ok=True)
            for suffix in ("F_Cu.gtl", "In1_Cu.g1", "In2_Cu.g2", "B_Cu.gbl", "F_Mask.gts",
                           "B_Mask.gbs", "F_Silkscreen.gto", "Edge_Cuts.gm1", "PTH.drl"):
                shutil.copyfile(path/("PA300-"+suffix), dest/("PA300-"+suffix))
            shutil.copyfile(path/"PA300-F_Paste.gtp", REVIEW/"stencil-review.gtp")
        else:
            dest = REVIEW / "cam-review"
            for saved in [*dest.iterdir(), REVIEW/"stencil-review.gtp"]:
                suffix = "F_Paste.gtp" if saved.parent==REVIEW else saved.name.removeprefix("PA300-")
                require(cam_content(saved.read_text(encoding="utf8")) == cam_content(read(suffix)),
                        f"Review plot differs from CAD: {saved.name}")
            check_paste((REVIEW/"stencil-review.gtp").read_text(), expected)
            compare_drills(drill_hits((REVIEW/"cam-review/PA300-PTH.drl").read_text()), wanted)
            profile((REVIEW/"cam-review/PA300-Edge_Cuts.gm1").read_text())
    table("population-review.csv", ["Status", "Reference", "Process", "Value", "Footprint",
          "Manufacturer", "Candidate MPN", "Origin X mm", "Origin Y mm", "Angle deg", "Paste flashes"], rows, write)
    table("bom-review.csv", ["Status", "References", "Qty", "Process", "Value", "Footprint",
          "Manufacturer", "Candidate MPN"], bom, write)
    print(f"C3 HOLD. {len(rows)} footprints, {len(bom)} candidate lines, 298 paste flashes, "
          "340 plated hits including 4 slots. Engineering review only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh review tables, artwork and stencil")
    run(parser.parse_args().write)
