"""Rebuild DFM4 engineering evidence. Temporary CAM only, no order package."""
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import argparse
import json
import re
import subprocess
import sys

import pcbnew as k

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / "pa300-c3-dfm3"
sys.path.insert(0, str(OLD / "scripts"))
import struct
import numpy as np
from itertools import combinations
import dfm
import legend
from dfm import require

BOARD = ROOT / "hardware/PA300.kicad_pcb"
SCHEMATIC = BOARD.with_suffix(".kicad_sch")


def cli(*args):
    result = subprocess.run(["kicad-cli", *args], capture_output=True)
    if result.returncode:
        print((result.stdout + result.stderr).decode(errors="replace")[-1600:])
        raise ValueError(args)


def nets(path, target):
    cli("sch", "export", "netlist", "--format", "kicadxml", "-o", target, path)
    doc = ET.parse(target)
    pinmap = Counter((p.get("ref"), p.get("pin"), n.get("name"))
                     for n in doc.findall("nets/net") for p in n.findall("node"))
    return doc, pinmap


def routes(board):
    records = Counter()
    for t in board.GetTracks():
        via = isinstance(t, k.PCB_VIA)
        records[t.GetNetname(), tuple(t.GetStart()), tuple(t.GetEnd()), t.GetLayer(),
                t.GetWidth(k.F_Cu) if via else t.GetWidth(), t.GetDrillValue() if via else 0] += 1
    return records


def delta(board, path):
    doc, new = nets(SCHEMATIC, path/"net.xml")
    _, old = nets(OLD/"hardware/PA300.kicad_sch", path/"previous.xml")
    expected = old.copy()
    del expected["J4","3","/PERMIT"]
    for ref, names in {"J4":{3:"/EXT_EN"}, "R49":{1:"/EXT_EN",2:"/PRI_GND"},
                       "R50":{1:"/EXT_EN",2:"/PRI_GND"}, "C37":{1:"/VHOT",2:"/PRI_GND"},
                       "U8":{1:"unconnected-(U8-NC-Pad1)",2:"/EXT_EN",3:"/PRI_GND",
                             4:"/PERMIT",5:"/VHOT"}}.items():
        for pin, net in names.items():
            expected[ref,str(pin),net] += 1
    require(len(new)==383 and expected == new, f"Pin difference {new-expected} {expected-new}")
    before, after = routes(k.LoadBoard(str(OLD/"hardware/PA300.kicad_pcb"))), routes(board)
    removed, added = before-after, after-before
    require(removed.total() == 5 and added.total() == 29, "Local reroutes changed")
    for net, a, b, _, _, _ in (removed+added):
        if net in ("/USB_DP", "/USB_DM", "/DGND"):
            local = all(0 < x <= 13000000 and 38000000 <= y <= 50000000 for x,y in (a,b))
        else:
            local = (net in ("/VHOT","/PRI_GND","/EXT_EN","/PERMIT")
                     and all(70000000 <= x <= 84000000 and 29000000 <= y <= 47000000
                             for x,y in (a,b)))
        require(local, f"Unexpected trace or via change {net} {a} {b}")
    print(len(new), "schematic pin assignments. Only J4.3 moved among existing pins.")
    return doc


def lands(fp):
    for ref in ("R49","R50","R47","R48","R17"):
        require(fp[ref].GetFieldText("MPN") == "0805W8F1001T5E" and fp[ref].GetValue() == "1k",
                "Enable network")
    require(fp["U8"].GetFieldText("MPN") == "SN74LVC1G17DBVR" and
            fp["C37"].GetValue() == "100n 50V", "Enable receiver")
    usb = fp["J3"]
    require((usb.GetFieldText("Manufacturer"), usb.GetFieldText("MPN")) ==
            ("Molex", "47346-0001"), "J3 source")
    pins = list(usb.Pads())
    require(len(pins) == 11 and all(p.GetDrillSize().x == 0 for p in pins), "J3 retention")
    sig = sorted((p.GetNumber(), p.GetNetname(), tuple(p.GetPosition()), tuple(p.GetSize()))
                 for p in pins if p.GetNumber() != "6")
    require(sig == [(str(i+1), name, (4110000, 42700000+i*650000), (450000,1380000))
                    for i,name in enumerate(("/VBUS","/USB_DM","/USB_DP",
                                             "unconnected-(J3-ID-Pad4)","/DGND"))], "J3 pinout")
    shell = [p for p in pins if p.GetNumber() == "6"]
    require(len(shell) == 6 and all(p.GetNetname() == "/DGND" for p in shell), "J3 shell")
    edge = min(p.GetPosition().x - p.GetSize().y/2 for p in shell)
    require(edge == 500000 and all(p.GetOrientationDegrees()%180 == 90 for p in pins),
            "J3 to board edge")
    for ref, arm in [("D1","A"),("D2","B")]:
        f = fp[ref]
        require((f.GetFieldText("Manufacturer"), f.GetFieldText("MPN")) ==
                ("Taiwan Semiconductor","ES2J"), ref)
        a,b = f.Pads()
        require(all(tuple(p.GetSize()) == (2500000,2300000) for p in (a,b))
                and abs(a.GetPosition().x - b.GetPosition().x) == 4300000
                and a.GetPosition().y == b.GetPosition().y, f"{ref} SMB geometry")
        require({p.GetNumber():p.GetNetname() for p in (a,b)} ==
                {"1":"/HB_"+arm,
                 "2":"/BOOT_"+arm}, f"{ref} polarity")


def assembly(fp, doc, write):
    parts = {s.get("ref"):s for s in doc.findall("components/comp")}
    require(len(fp) == 137 and set(parts) == set(fp)-{"FID1","FID2","FID3"}, "References")
    require({r for r,f in fp.items() if f.IsDNP()} == dfm.DNP, "Open links and J7")
    rows, bom, paste = [], defaultdict(list), Counter()
    for ref in sorted(fp, key=dfm.reference):
        f = fp[ref]
        value, footprint = f.GetValue(), f.GetFPIDAsString()
        vendor = mpn = ""
        if ref in parts:
            s = parts[ref]
            flags = {p.get("name") for p in s.findall("property")}
            require((s.findtext("value"), s.findtext("footprint"), "dnp" in flags,
                     "exclude_from_bom" in flags) ==
                    (value, footprint, f.IsDNP(), f.IsExcludedFromBOM()), ref)
        if ref in dfm.DNP:
            process = "DNP"
        elif f.IsExcludedFromBOM():
            process = {"H":"Chassis", "J":"Harness", "T":"Magnetics", "L":"Magnetics",
                       "FID":"Fiducial", "TP":"Probe pad"}[dfm.reference(ref)[0]]
        else:
            process = "Through-hole" if ref in dfm.PTH else "SMT"
            vendor, mpn = [f.GetFieldText(key).strip() for key in ("Manufacturer","MPN")]
            require(vendor and mpn and all(s.findtext(f"fields/field[@name='{key}']") == part
                    for key,part in [("Manufacturer",vendor), ("MPN",mpn)]), f"Source {ref}")
            bom[process, value, footprint, vendor, mpn].append(ref)
        count = 0
        for pad in f.Pads():
            needed = process == "SMT" and not (ref == "U4" and pad.GetNumber() == "61")
            require(pad.IsOnLayer(k.F_Paste) == needed and not pad.IsOnLayer(k.B_Paste),
                    f"Paste layer {ref}.{pad.GetNumber()}")
            if needed:
                p = pad.GetPosition() + pad.GetOffset()
                paste[ref, p.x, 160000000-p.y] += 1
                count += 1
        if ref in ("U4","J3"):
            require(count == {"U4":64, "J3":11}[ref], f"Stencil {ref}")
        p = f.GetPosition()
        require(not f.IsFlipped(), f"Assembly side {ref}")
        rows.append(["HOLD", ref, process, value, footprint, vendor, mpn,
                     p.x/1e6, (160000000-p.y)/1e6, f.GetOrientationDegrees(), count])
    require(Counter(row[2] for row in rows) ==
            {"SMT":86,"Through-hole":20,"DNP":5,"Probe pad":8,
             "Fiducial":3,"Chassis":8,"Magnetics":2,"Harness":5}, "Population")
    grouped = [["HOLD"," ".join(refs),len(refs),*key] for key,refs in bom.items()]
    dfm.table("population.csv", ["Status","Reference","Process","Value","Footprint",
              "Manufacturer","Candidate MPN","Origin X mm","Origin Y mm","Angle deg","Paste flashes"],
              rows, write)
    dfm.table("bom.csv", ["Status","References","Qty","Process","Value","Footprint",
              "Manufacturer","Candidate MPN"], grouped, write)
    print(len(grouped), "lines, 86 SMT and 20 through-hole candidates")
    return paste


def drilling(board, text, write):
    require("; #@! TF.FileFunction,Plated,1,4,PTH" in text, "Drill span")
    hits = dfm.drill_hits(text, classified=True)
    require(Counter(h[-1] for h in hits.elements()) == {"ViaDrill":265, "ComponentDrill":77},
            "Drill classes")
    require(all(w == h for x,y,w,h,kind in hits), "Slot found")
    caps = [(x,y) for x in (22700,24000,25300) for y in (114700,116000,117300)]
    holes = Counter((x,y) for x,y,w,h,kind in hits.elements() if w == 250 and kind == "ComponentDrill")
    require(holes == Counter(caps), "U4 cap locations")
    require(sum(w == 250 and kind == "ViaDrill" for x,y,w,h,kind in hits.elements()) == 66,
            "Ordinary vias with same drill")
    mounts = Counter((x,y) for x,y,w,h,kind in hits.elements() if w == 3400 and kind == "ComponentDrill")
    require(mounts == Counter((x,y) for x in (9000,155000,294000,475000) for y in (8000,152000)),
            "Mounts")
    wanted = Counter()
    for f in board.GetFootprints():
        for p in f.Pads():
            d = p.GetDrillSize()
            if d.x:
                require(p.GetAttribute() == k.PAD_ATTRIB_PTH and d.x == d.y, "Round PTH")
                q = p.GetPosition()
                wanted[q.x/1000,160000-q.y/1000,d.x/1000,d.y/1000] += 1
    for t in board.GetTracks():
        if isinstance(t, k.PCB_VIA):
            q, d = t.GetPosition(), t.GetDrillValue()/1000
            wanted[q.x/1000,160000-q.y/1000,d,d] += 1
    dfm.compare_drills(dfm.drill_hits(text), wanted)
    dfm.table("u4-fill-review.csv", ["Status","Reference","X mm","Y mm","Drill mm","Treatment"],
              [["HOLD","U4.61",x/1000,y/1000,.25,"Proposed fill / planarize / copper cap"]
               for x,y in caps], write)


def cam(board, path, paste, write):
    dfm.check_edges(board,k)
    dfm.jlcpcb(board,k)
    cli("pcb", "export", "gerbers", "--use-drill-file-origin", "--check-zones",
        "--layers", dfm.LAYERS, "-o", path, BOARD)
    cli("pcb", "export", "drill", "--drill-origin", "plot", "--excellon-separate-th",
        "--excellon-units", "mm", "--excellon-oval-format", "alternate", "-o", path, BOARD)

    def read(suffix):
        return (path/("PA300-"+suffix)).read_text(encoding="utf8")

    job = json.loads(read("job.gbrjob"))
    s = job["GeneralSpecs"]
    require((s["ProjectId"]["Revision"],s["LayerNumber"],s["BoardThickness"],
             s["Finish"],s["EdgePlating"]) == ("C3 DFM4",4,2,"ENIG",True), "Job settings")
    stack = job["MaterialStackup"]
    require([(i["Type"],i["Thickness"],i.get("Material")) for i in stack
             if i["Type"] in ("Copper","Dielectric")] ==
            [("Copper",.07,None) if j%2 == 0 else ("Dielectric",1.24 if j == 3 else .24,"FR4")
             for j in range(7)], "Stack")
    require([a["Color"] for a in stack if a["Type"] == "SolderMask"] == ["Black","Black"], "Mask")
    for suffix in ("F_Cu.gtl","In1_Cu.g1","In2_Cu.g2","B_Cu.gbl","F_Mask.gts","B_Mask.gbs"):
        require(re.search(r"D0[13]\*", read(suffix)), suffix)
    dfm.profile(read("Edge_Cuts.gm1"))
    strokes = re.findall(r"%ADD\d+C,([\d.]+)\*%", read("F_Silkscreen.gto"))
    require(strokes and min(map(float,strokes)) >= .15, "Thin legend")
    require(dfm.check_paste(read("F_Paste.gtp"), paste) == 313, "Stencil")
    require(not dfm.drill_hits(read("NPTH.drl")), "NPTH")
    area = dfm.qfn_area(read("F_Paste.gtp"),read("F_Mask.gts"))
    drilling(board,read("PTH.drl"),write)
    print(f"342 round plated holes. 313 stencil apertures. U4 centre {area:.2%}.")


# Adapted from DFM3B bodies.py for the new inventory and flange check.
def boxes(path, poses):
    raw = Path(path).read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, size, kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError("Expected KiCad GLB 2")
    scene = json.loads(raw[20:20+length])
    start = 28 + length
    if raw[start-4:start] != b"BIN\0":
        raise ValueError("Missing positions")

    def vertices(i):
        a = scene["accessors"][i]
        b = scene["bufferViews"][a["bufferView"]]
        if (a["componentType"], a["type"], b.get("byteStride",12), b["buffer"]) != (5126,"VEC3",12,0):
            raise ValueError("Unexpected position storage")
        offset = start + b.get("byteOffset",0) + a.get("byteOffset",0)
        return np.frombuffer(raw, "<f4", a["count"]*3, offset).reshape(-1,3)

    def walk(i):
        node = scene["nodes"][i]
        if "matrix" in node or "scale" in node:
            raise ValueError("Unsupported transform")
        x,y,z,w = node.get("rotation", [0,0,0,1])
        rot = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        points = [walk(j) for j in node.get("children",[])]
        if "mesh" in node:
            points.extend(vertices(p["attributes"]["POSITION"])
                          for p in scene["meshes"][node["mesh"]]["primitives"])
        return np.vstack(points) @ rot.T + node.get("translation",[0,0,0])

    out = {}
    for i in scene["nodes"][0]["children"]:
        node = scene["nodes"][i]
        if "translation" not in node:
            continue
        ref = node["name"]
        x, _, z = np.asarray(node["translation"])*1000
        r = poses[ref]
        if ref in out or abs(float(r["x"])-x)>.001 or abs(float(r["y"])+z)>.001:
            raise ValueError(f"Wrong placement at {ref}")
        a = walk(i)*1000
        if not np.isfinite(a).all():
            raise ValueError(ref)
        if ref == "J3":
            below = a[a[:,1]<1.979]
            require(len(below) and np.max(below[:,0]) < 0, "J3 below board plane")
            print("J3 furthest inboard vertex below seating plane, mm", np.max(below[:,0]))
        out[ref] = (a.min(axis=0), a.max(axis=0))
    if set(out)!=set(poses) or len(out)!=121:
        raise ValueError(set(poses)^set(out))
    return out


def gaps(bounds):
    for a,b in combinations(sorted(bounds),2):
        u,v = bounds[a]
        p,q = bounds[b]
        gap = np.linalg.norm(np.maximum(0,np.maximum(u-q,p-v)))
        yield (a,b,round(float(gap),5))



def geometry(board, fp, path, write):
    model = path/"board.glb"
    cli("pcb","export","glb","--force","--drill-origin","--cut-vias-in-body","-o",model,BOARD)
    poses = {ref:{"x":f.GetPosition().x/1e6, "y":160-f.GetPosition().y/1e6}
             for ref,f in fp.items() if len(f.Models())}
    box = boxes(model,poses)
    pairs = list(gaps(box))
    require(len(pairs) == 7260 and all(d > 0 for a,b,d in pairs), "Body collision")
    near = sorted((d, b if a == "J3" else a) for a,b,d in pairs if "J3" in (a,b))
    require(near[0][0] >= 2.5, "USB body clearance")
    shapes = [(ref,(u[0],160+u[2],v[0],160+v[2])) for ref,(u,v) in box.items()]
    items = list(board.GetDrawings())
    for f in fp.values():
        items.extend([*f.GraphicalItems(), f.Reference(), f.Value()])
    labels = [d for d in items if d.GetLayer() == k.F_SilkS and hasattr(d,"GetText") and d.IsVisible()]
    marks = [d for d in items if d.GetLayer() == k.F_SilkS and not hasattr(d,"GetText")]
    require((len(labels),len(marks)) == (140,581), "Top legend count")
    for d in labels:
        rect = legend.rect(d)
        require(legend.closest(rect,shapes)[0] >= .2, d.GetShownText(False))
        require(all(legend.gap(rect,legend.rect(e)) >= .2 for e in labels if d is not e),
                "Crowded legend")
        for m in marks:
            if legend.gap(rect,legend.rect(m)) < .15:
                require(d.GetEffectiveShape(k.F_SilkS).GetClearance(m.GetEffectiveShape(k.F_SilkS))
                        >= 150000, "Legend line crossing")
    print(len(pairs),"body pairs. Closest",min(pairs,key=lambda p:p[2]),"J3 closest",near[0])
    dfm.table("j3-gaps.csv",["Body","Box gap mm"],
              [[ref,round(d,3)] for d,ref in near if d <= 10], write)


def run(write):
    dfm.REVIEW, dfm.BOARD = ROOT/"evidence", BOARD
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        for group, cmd, source, extra in [
                ("sch","erc",SCHEMATIC,[]),
                ("pcb","drc",BOARD,["--refill-zones","--schematic-parity","--all-track-errors"])]:
            out = path/(cmd+".rpt")
            try:
                cli(group,cmd,*extra,"--exit-code-violations","-o",out,source)
            finally:
                if out.exists():
                    print(out.read_text(encoding="utf8")[:1500])
                    if write:
                        (dfm.REVIEW/out.name).write_bytes(out.read_bytes())
        board = k.LoadBoard(str(BOARD))
        doc = delta(board,path)
        fp = {f.GetReference():f for f in board.GetFootprints()}
        lands(fp)
        paste = assembly(fp,doc,write)
        cam(board,path,paste,write)
        geometry(board,fp,path,write)
        print("DFM4 engineering checks complete. HOLD.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true",help="refresh review tables and reports")
    run(parser.parse_args().write)
