"""Conservative 3D body separation from KiCad 10 binary glTF. Dimensions in mm.
Run after pcb export glb --drill-origin --cut-vias-in-body without --no-dnp.
This screens model pairs only. Use fit.py for solid and board intersections.
"""
import csv
from itertools import combinations
import json
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def boxes(path):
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

    with (ROOT/"checks/models.csv").open() as f:
        poses = {r["ref"]:r for r in csv.DictReader(f)}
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
        out[ref] = (a.min(axis=0), a.max(axis=0))
    if set(out)!=set(poses) or len(out)!=115:
        raise ValueError(set(poses)^set(out))
    return out


def gaps(bounds):
    for a,b in combinations(sorted(bounds),2):
        u,v = bounds[a]
        p,q = bounds[b]
        gap = np.linalg.norm(np.maximum(0,np.maximum(u-q,p-v)))
        yield (a,b,round(float(gap),5))


def main(path):
    pairs = list(gaps(boxes(path)))
    print(len(pairs),"model pairs. Closest", sorted(pairs,key=lambda x:x[2])[:5])
    data = [r for r in pairs if r[2]<=12]
    if any(d<=0 for _,_,d in data):
        raise ValueError("Check overlapping boxes with a solid model")
    if next(d for a,b,d in data if (a,b)==("C16","U4")) < 1:
        raise ValueError("C16 must clear the QFN")
    with (ROOT/"checks/assembly-gaps.csv").open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(["ref_a","ref_b","box_gap_mm"])
        w.writerows(data)


if __name__=="__main__":
    main(sys.argv[1])
