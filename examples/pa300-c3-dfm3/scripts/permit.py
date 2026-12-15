"""PA300 DFM3 passive EN screens. No claim for driven faults or open IC pins.
Single lumped capacitor, worst sourcing currents held constant below 5.25 V.
"""
import csv
from itertools import product
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
HEADER="open_ref attached_drivers isolator Rmax_ohm source_uA passive_V capacitance_pF low_us".split()


PULLS = {"R17": 1000, "R47": 1000, "R48": 1000}


def releases(pulls=PULLS):
    # R17 remains on the common node. A broken branch upstream of a local
    # pull leaves its resistor and one driver together on the island.
    for missing in ("none","R17","R47","R48","A_feed","B_feed","isolator_feed"):
        for cap in (50,200,500,1000):
            if missing in ("A_feed","B_feed"):
                local = "R47" if missing == "A_feed" else "R48"
                other = "R48" if local == "R47" else "R47"
                cases = [(1,0,[pulls[local]]), (1,1,[pulls[other],pulls["R17"]])]
            elif missing=="isolator_feed":
                cases = [(2,0,[pulls["R47"],pulls["R48"]]), (0,1,[pulls["R17"]])]
            else:
                cases = [(2,1,[v for r,v in pulls.items() if r!=missing])]
            for drivers,iso,parts in cases:
                ohm=1/sum(1/(1.01*r) for r in parts)
                bias=drivers*90+iso*30
                floor=ohm*bias*1e-6
                if floor>=1.2:
                    raise ArithmeticError("no guaranteed low margin in assumed model")
                delay=ohm*cap*1e-6*math.log((5.25-floor)/(1.2-floor))
                yield (missing,drivers,iso,round(ohm,6),bias,round(floor,7),cap,round(delay,7))


DRIVE_HEADER = "source_V VHOT_V source_ohm enable_V required_V margin_V source_mA".split()


def drive():
    # Sensitivity, not a source specification. Ignore the drivers' pull-up
    # assistance and budget 30 uA sink at U3. Use minimum pull resistances.
    g = sum(1/(r*.99) for r in PULLS.values())
    for src, rail, z in product((4.75,5,5.25), (4.75,5,5.25), (0,25,50,75,100,150,220)):
        v = (src-z*30e-6)/(1+z*g)
        high = max(2.7,.7*rail)
        yield (src,rail,z,round(v,6),round(high,6),round(v-high,6),round(v*g*1000+.03,6))


def transient():
    """Release 40 precharged, un-driven nodes simultaneously."""
    lines=["PA300 enable decay only. DFM3 on hold",
           ".options reltol=1e-7 vntol=1e-9 abstol=1e-12"]
    for i,(name,_,_,ohm,bias,_,cap,_) in enumerate(releases()):
        lines.extend([f"* {i} {name}",f"R{i} en{i} 0 {ohm}",
                      f"I{i} 0 en{i} {bias}u",f"C{i} en{i} 0 {cap}p ic=5.25"])
    return "\n".join([*lines,".tran 1n 12000n 0 1n uic",".end",""])


def validate():
    with (ROOT/"checks/permit.csv").open() as f:
        data=list(csv.reader(f))
    if (ROOT/"checks/permit.cir").read_text()!=transient():
        raise ValueError("Stale enable transient")
    if data!=[HEADER]+[list(map(str,r)) for r in releases()]:
        raise ValueError("Stale enable screen")
    with (ROOT/"checks/permit-drive.csv").open() as f:
        if list(csv.reader(f)) != [DRIVE_HEADER]+[list(map(str,r)) for r in drive()]:
            raise ValueError("Stale enable source sweep")
    with (ROOT/"checks/pads.csv").open() as f:
        pins={(row["ref"],row["pin"]):row["net"] for row in csv.DictReader(f)}
    with (ROOT/"manufacturing/population-review.csv").open() as f:
        pop={r["Reference"]:r for r in csv.DictReader(f)}
    for r in ("R17","R47","R48"):
        if [pins[r,str(p)] for p in (1,2)]!=["/PERMIT","/PRI_GND"]:
            raise ValueError("Incorrect enable return "+r)
        if (pop[r]["Value"],pop[r]["Process"],pop[r]["Candidate MPN"])!=(
            "1k","SMT","0805W8F1001T5E"):
            raise ValueError("Enable part mismatch "+r)
    if any(pins[k]!="/PERMIT" for k in (("U1","4"),("U2","4"),("U3","10"),("J4","3"))):
        raise ValueError("Missing enable node")


if __name__=="__main__":
    values=list(releases())
    with (ROOT/"checks/permit.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(HEADER)
        w.writerows(values)
    with (ROOT/"checks/permit-drive.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(DRIVE_HEADER)
        w.writerows(drive())
    (ROOT/"checks/permit.cir").write_bytes(transient().encode())
    validate()
    print(len(values),"open-path and lumped capacitance cases. Highest V, slowest us",
          max(x[5] for x in values),max(x[-1] for x in values))
    print("Worst pull current at 5.25 V, mA",sum(5250/(r*.99) for r in PULLS.values()))
