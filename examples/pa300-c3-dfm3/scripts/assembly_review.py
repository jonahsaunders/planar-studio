"""Review-only JLCPCB assembly lists, no ordering code. Standard Python."""
import csv
import io
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
M = ROOT/"manufacturing"


def rows(name):
    with (M/name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def placements(parts, catalog):
    # Preserve the uncorrected KiCad top-view angle and origin. Vendor
    # feeder conventions and the mechanical centre of J3 are unverified.
    result = []
    for part in parts:
        if part["Status"] != "HOLD":
            raise ValueError("Assembly release prohibited")
        if part["Process"] not in ("SMT","Mixed"):
            continue
        r = part["Reference"]
        mpn = part["Candidate MPN"]
        record = catalog[mpn]
        if not record["ID"] or r in ("J7","R31","R32","R33","R34"):
            raise ValueError(f"Check sourcing and DNP at {r}")
        x,y,angle = [float(part[key]) for key in ("Origin X mm","Origin Y mm","Angle deg")]
        if not (0<x<484 and 0<y<160 and angle%90==0):
            raise ValueError(r)
        result.append([r,f"{x:.6f}",f"{y:.6f}","T",int(angle%360),
                       "HOLD",mpn,record["ID"]])
    return result


def reconcile(parts, bom):
    """Cross-check every populated reference, including the through-hole BOM."""
    wanted = {p["Reference"]:p for p in parts if p["Process"] in ("SMT", "Mixed", "Through-hole")}
    if len(wanted) != 102 or len({p["Reference"] for p in parts}) != len(parts):
        raise ValueError("Missing or duplicated population")
    for line in bom:
        names = line["References"].split()
        if not names or len(names) != int(line["Qty"]):
            raise ValueError("Incorrect BOM quantity")
        for ref in names:
            part = wanted.pop(ref, None)
            keys = ("Status", "Process", "Value", "Footprint", "Manufacturer", "Candidate MPN")
            if not part or line["Status"] != "HOLD" or any(
                    not line[key] or part[key] != line[key] for key in keys):
                raise ValueError("Check BOM entry "+ref)
    if wanted:
        raise ValueError("Missing BOM entries "+str(sorted(wanted)))


def review():
    parts = rows("population-review.csv")
    bom = rows("bom-review.csv")
    reconcile(parts, bom)
    catalog = rows("catalog.csv")
    lookup = {r["MPN"]:r for r in catalog}
    if len(catalog)!=len(lookup) or set(lookup)!={p["Candidate MPN"] for p in bom}:
        raise ValueError("Catalog does not match current BOM")
    for r in catalog:
        kind,n,url = r["Catalog"],r["ID"],r["Source"]
        if kind=="Unmatched" and n==url=="":
            continue
        if not re.fullmatch("C[0-9]+",n) or not (
                (kind=="JLCPCB" and url.startswith("https://jlcpcb.com/partdetail/") and url.endswith("/"+n)) or
                (kind=="LCSC" and url==f"https://www.lcsc.com/product-detail/{n}.html")):
            raise ValueError(r)
    keys = [r["ID"] for r in catalog if r["ID"]]
    if len(set(keys))!=len(keys):
        raise ValueError("One supplier code matched two MPNs")
    poses = placements(parts,lookup)
    ids = {r[0]:r[6] for r in poses}
    table, refs = [], {}
    for row in bom:
        if row["Process"] not in ("SMT","Mixed"):
            continue
        mpn = row["Candidate MPN"]
        names = row["References"].split()
        if len(names)!=int(row["Qty"]) or row["Status"]!="HOLD":
            raise ValueError(row)
        for name in names:
            if name in refs:
                raise ValueError(name)
            refs[name] = mpn
        table.append([row["Value"],",".join(names),row["Footprint"],lookup[mpn]["ID"],
                      mpn,"HOLD",lookup[mpn]["Catalog"]])
    if len(poses)!=len(ids) or len(ids)!=82 or ids!=refs:
        raise ValueError("Review BOM/CPL mismatch")
    return {"smt-bom-review.csv":[["Comment","Designator","Footprint","LCSC Part #",
                                    "MPN","Status","Catalog"],*table],
            "smt-cpl-review.csv":[["Designator","Mid X","Mid Y","Layer","Rotation",
                                    "Status","MPN","Part candidate"],*poses]}


def check(write=False):
    for name, table in review().items():
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows(table)
        data = buf.getvalue().encode()
        if write:
            (M/name).write_bytes(data)
        elif (M/name).read_bytes()!=data:
            raise ValueError("Stale "+name)
        print("HOLD",name,len(table)-1)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    check(parser.parse_args().write)
