#!/usr/bin/env python3
"""Print an IC's pins grouped by package side, in order along each side, with
nets, for the IC's current rotation on the board.

usage: pin_sides.py [REF ...]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Adapted from KiStack 91834a1. MIT, see KiStack-MIT.txt.
# Use a saved board instead of live IPC. Only count the largest pad as
# central when it really is an exposed pad, not an arbitrary signal pin.
import pcbnew as k
from types import SimpleNamespace as Obj
from pathlib import Path
import json
def snapshot(f):
    pads=[]
    x,y=k.ToMM(f.GetPosition())
    for p in f.Pads():
        if not p.GetNumber():continue
        a,b=k.ToMM(p.GetSize())
        pads.append(Obj(poly=Obj(area=a*b),center=k.ToMM(p.GetPosition()),kind='thru_hole' if p.GetDrillSize().x else 'smd',num=p.GetNumber(),net=p.GetNetname()))
    return Obj(x=x,y=y,pads=pads)



def main():
    root=Path(__file__).resolve().parents[1]
    board=root/json.loads((root/'.backplane.json').read_text())['pcb']
    b=k.LoadBoard(str(board))
    by_ref={f.GetReference():f for f in b.GetFootprints()}
    for r in sys.argv[1:] or 'U4 U5 U321 U341 U361 U201 D401 D402 D403 D404'.split():
        print(r,by_ref[r].GetOrientationDegrees())
        sides_for(snapshot(by_ref[r]))

def sides_for(fp):
    cx, cy = fp.x, fp.y
    big = max(fp.pads, key=lambda p: p.poly.area)
    sides = {"left (-x)": [], "right (+x)": [], "top (-y)": [], "bottom (+y)": [], "centre": []}
    for p in fp.pads:
        dx, dy = p.center[0] - cx, p.center[1] - cy
        if (p is big and min(abs(dx),abs(dy))<.001 and max(abs(dx),abs(dy))<.01) or (abs(dx) < 1e-6 and abs(dy) < 1e-6) or p.kind == "thru_hole":
            sides["centre"].append(p)
        elif abs(dx) >= abs(dy):
            sides["right (+x)" if dx > 0 else "left (-x)"].append(p)
        else:
            sides["bottom (+y)" if dy > 0 else "top (-y)"].append(p)
    for name, ps in sides.items():
        if name == "centre":
            nets = sorted({str(p.net) for p in ps})
            print(f"{name}: {len(ps)} pads, nets {nets}")
            continue
        key = (lambda p: p.center[1]) if "x)" in name else (lambda p: p.center[0])
        print(f"{name}:")
        for p in sorted(ps, key=key):
            print(f"   pin {p.num:>3} {str(p.net):16} at ({p.center[0]:.3f}, {p.center[1]:.3f})")


if __name__ == "__main__":
    main()
