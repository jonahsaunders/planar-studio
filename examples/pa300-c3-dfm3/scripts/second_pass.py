"""Dependency-free checks on the DFM3 studies. All release holds remain active."""
import csv
from itertools import product
from pathlib import Path
import runpy

ROOT=Path(__file__).resolve().parents[1]
grid=runpy.run_path(str(ROOT/"scripts/evidence.py"))["check_grid"]


def require(condition,why):
    if not condition:
        raise ValueError(why)


def legend():
    with (ROOT/"checks/legend.csv").open(encoding="utf8") as f:
        labels = list(csv.DictReader(f))
    require(len(labels)==136 and all(float(r["body_gap_mm"])>=.2 and
            float(r["text_gap_mm"])>=.2 for r in labels),"Legend crowded")
    require(sum(r["owner"]=="D8" and r["text"]=="K" for r in labels)==1, "D8 mark")
    for t in ("L1","2.2 mH    /    4 A","CUSTOM MAGNETIC"):
        require(any(r["text"]==t and float(r["bottom_mm"])<33 for r in labels), t)


def backup(data):
    cases=set()
    for r,c,m in product((34,300,375),(4180,4620),range(5)):
        for phase in (range(0,360,90) if m in (1,2) else [90]):
            for sign in (-1,1):
                cases.add((r,c,m,phase,1,sign,2))
        if m in (1,2):
            cases.update(((r,c,m,90,1,-1,.5),(r,c,m,90,5,-1,2)))
    grid(data,"ohm bank_nF mode phase_deg delay_us sign step_ns",cases)
    late=0
    for a in data:
        m=a["mode"]
        if m==0:
            require(a["stop_us"]==a["detect_us"]==-1,"Unrequested stop")
            continue
        require(a["event_us"]<=a["detect_us"]<a["stop_us"] and a["reenable"]<.001 and
                abs(a["stop_us"]-a["event_us"]-a["elapsed_us"])<1e-5,"Missing or premature trip")
        if m==3:
            require(a["residual_V"]>400 and a["choke_A"]>4,"Stuck source was masked")
        else:
            require(a["residual_V"]==0,"Source still present")
        if m in (1,2) and a["delay_us"]==1:
            require(a["board_V"]<=340 and a["choke_A"]<4,"Fast case exceeded limit")
            if m==1:
                require(a["elapsed_us"]<2,"Disconnect detection exceeded budget")
        if m==2 and a["delay_us"]==5:
            late+=int(a["choke_A"]>=4)
        if m==4:
            require(a["local_fault_A"]>100,"Internal storage current missing")
    require(late==2,"Slow negative control changed")


def outlet(data):
    expected=set()
    for r,c in product((34,300,375),(4180,4620)):
        expected.update((r,c,m,90,150,.5,2) for m in range(4))
        expected.update((r,c,1,p,l,d,2) for p,l,d in product((0,180),(120,180),(.25,1)))
        expected.add((r,c,1,90,150,.5,.5))
    grid(data,"ohm bank_nF mode phase_deg feed_uH delay_us step_ns",expected)
    for a in data:
        if a["mode"]==0:
            require(a["open_us"]==-1,"Spurious cable interruption")
        if a["mode"]==1:
            require(0<a["open_us"]<1.1 and a["late_feed_A"]<.001 and
                    a["late_source_V"]==0 and a["board_V"]<=340 and a["choke_A"]<4,
                    "Downstream current not interrupted")
            require(a["fault_A"]>3,"Unresolved downstream peak was hidden")
        if a["mode"]==2:
            require(a["fault_A"]>100,"Direct capacitor short missing")
        if a["mode"]==3:
            require(a["late_feed_A"]>1,"Failed-closed current missing")


def step(data):
    expected=product((115,125),(34,300,375),(34,300,375),(1.76,2.64),
                     (4227,4667),(1.125,1.875),(-1,1),(0,1),(.25,.5,1,2))
    grid(data,"vin initial_ohm final_ohm L1_mH total_nF head_mH sense_sign delay_cycles latency_us",
         (x for x in expected if x[1]!=x[2]))
    for a in data:
        require((a["first_cycle_floor_W"]>300)==(a["initial_ohm"]==34),
                "First-cycle lower bound changed")
        if a["latency_us"]==.25:
            require(a["event_cycle_W"]<300 and
                    ((a["rolling_W"]>300)==(a["initial_ohm"]==34)),"Transfer sensitivity changed")


def check(rows):
    legend()
    runpy.run_path(str(ROOT/"scripts/permit.py"))["validate"]()
    backup(rows("backup"))
    outlet(rows("outlet"))
    step(rows("head-step"))
    print("DFM3 retains failed-switch, internal storage and load-step blockers. HOLD.")
