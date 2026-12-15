"""Check top legend collisions and coverage by projected KiCad GLB models.
Run with KiCad 10 Python, NumPy and the GLB exported using --drill-origin.
"""
import argparse
import csv
from itertools import combinations
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def gap(a, b):
    return hypot(max(a[0]-b[2], b[0]-a[2], 0), max(a[1]-b[3], b[1]-a[3], 0))


def xy(v):
    return tuple(round(i/1e6, 6) for i in v)


def rect(item):
    b = item.GetBoundingBox()
    return xy(b.GetPosition()) + xy(b.GetEnd())


def closest(a, shapes):
    return min((gap(a, b), ref) for ref, b in shapes)


def check(board, model, k):
    from bodies import boxes
    top = k.F_SilkS
    labels, marks = [], []
    bodies = [(ref,(u[0],160+u[2],v[0],160+v[2])) for ref,(u,v) in boxes(model).items()]
    groups = [("board", board.GetDrawings())]
    groups.extend((f.GetReference(),list(f.GraphicalItems())+[f.Reference(),f.Value()])
                  for f in board.GetFootprints())
    for owner, items in groups:
        for d in items:
            if d.GetLayer()!=top:
                continue
            if hasattr(d, "GetText"):
                if d.IsVisible():
                    labels.append((owner, d.GetShownText(False), rect(d), d))
            else:
                marks.append((owner, rect(d), d))

    errors, rows = [], []
    def too_close(x, y):
        return x.GetEffectiveShape(top).GetClearance(y.GetEffectiveShape(top)) < 150000

    for (r,a,d),(s,b,e) in combinations(marks,2):
        if gap(a,b)>=.15 or (r==s and r!="board"):
            continue  # A library outline may include intersecting component strokes.
        if r==s and {xy(d.GetStart()),xy(d.GetEnd())} & {xy(e.GetStart()),xy(e.GetEnd())}:
            continue  # Explicitly joined endpoints, including the warning triangle.
        if too_close(d,e):
            errors.append(("crossing graphics",r,a,s,b))

    for i,(ref,word,a,d) in enumerate(labels):
        dist, near = closest(a,bodies)
        space, other = closest(a,[(owner+"/"+value,b)
                                   for j,(owner,value,b,_) in enumerate(labels) if i!=j])
        if dist<.2 or space<.2:
            errors.append(("covered or crowded",ref,word,a,near,dist,other,space))
        for owner,b,e in marks:
            if gap(a,b)<.15 and too_close(d,e):
                errors.append(("text and graphic",ref,word,a,owner,b))
        rows.append([ref,word,*a,near,round(dist,5),other,round(space,5)])
    if errors:
        raise ValueError(errors)
    if len(labels)!=136 or len(marks)!=572 or len(bodies)!=117:
        raise ValueError("Review new, missing or hidden legend items or bodies")
    if sum(t=="K" and r=="D8" for r,t,_,_ in labels)!=1:
        raise ValueError("D8 cathode marking")
    # A legible legend can still label the wrong land. Compare positions
    # with physical board pads (KiCad top view, positive Y down).
    for ref, word, net in (("TP1","C","/SWCLK"), ("TP2","D","/SWD"),
                           ("TP3","G","/DGND"), ("TP4","+","/VLOGIC")):
        pad, = board.FindFootprintByReference(ref).Pads()
        x,y = xy(pad.GetPosition())
        nearby = []
        for owner,t,_,d in labels:
            u,v = xy(d.GetPosition())
            if owner=="board" and hypot(u-x,v-y)<2.7:
                nearby.append(t)
        if pad.GetNetname()!=net or nearby!=[word]:
            raise ValueError(("SWD label",ref,net,nearby))
    cathode, = [d for r,t,_,d in labels if r=="D8" and t=="K"]
    dx,dy = xy(cathode.GetPosition())
    pads = {p.GetNumber():p for p in board.FindFootprintByReference("D8").Pads()}
    def distance(pin):
        x,y = xy(pads[pin].GetPosition())
        return hypot(dx-x,dy-y)
    if pads["1"].GetNetname()!="/OUT_P" or distance("1")>=distance("2"):
        raise ValueError("D8 polarity label on the wrong end")
    return sorted(rows)


def challenge(path, model, k):
    """Recreate three independent faults on in-memory boards."""
    for kind in ["crossing graphics","L1","D8","SWD label"]:
        b=k.LoadBoard(str(path))
        if kind=="crossing graphics":
            rule=next(d for d in b.GetDrawings() if d.GetClass()=="PCB_SHAPE" and
                      d.GetLayer()==k.F_SilkS and xy(d.GetStart())==(307,142))
            rule.SetEnd(k.VECTOR2I(402000000,142000000))
        elif kind=="SWD label":
            label=next(d for d in b.GetDrawings() if d.GetClass()=="PCB_TEXT" and d.GetText()=="D")
            label.SetText("C")
        elif kind=="L1":
            label=next(d for d in b.GetDrawings() if d.GetClass()=="PCB_TEXT" and d.GetText()=="L1")
            label.SetPosition(k.VECTOR2I(432000000,55000000))
        else:
            label=next(d for d in b.FindFootprintByReference("D8").GraphicalItems()
                       if d.GetLayer()==k.F_SilkS and hasattr(d,"GetText") and d.GetText()=="K")
            label.SetPosition(k.VECTOR2I(467600000,90000000))
        try:
            check(b,model,k)
        except ValueError as e:
            if kind not in str(e):
                raise
            print("Rejected",kind)
        else:
            raise AssertionError(kind)


if __name__=="__main__":
    import pcbnew as k
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb")
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--negative",action="store_true")
    args=parser.parse_args()
    data=check(k.LoadBoard(str(ROOT/"hardware/PA300.kicad_pcb")),args.glb,k)
    if args.negative:
        challenge(ROOT/"hardware/PA300.kicad_pcb",args.glb,k)
    out=ROOT/"checks/legend.csv"
    header="owner text left_mm top_mm right_mm bottom_mm nearest_body body_gap_mm nearest_label text_gap_mm".split()
    if args.write:
        with out.open("w",encoding="utf8",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow(header)
            w.writerows(data)
    with out.open(encoding="utf8",newline="") as f:
        if list(csv.reader(f)) != [header]+[list(map(str,r)) for r in data]:
            raise ValueError("Legend report does not match CAD and models")
    print(len(data),"visible labels. Minimum projected body and text distances in mm",
          min(r[7] for r in data),min(r[9] for r in data))
