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


def return_paths(data):
    # Same event grid with an extra head diode and two energy return paths.
    outlet(data)
    stress = [a["reverse_diode_V"] for a in data if a["mode"] == 1]
    require(max(stress) > 700, "Reverse diode stress missing")
    require(all(a["abs_head_V"] > 0 for a in data), "Head voltage not recorded")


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


def stored_energy(data, steps):
    keys = "vin initial_ohm final_ohm L1_mH total_nF head_mH sense_sign delay_cycles"
    def ident(r):
        return tuple(r[k] for k in keys.split())
    inputs = {ident(a):a for a in steps if a["latency_us"] == .25}
    grid(data,keys,inputs)
    for r in data:
        s = inputs[ident(r)]
        r0, r1 = r["initial_ohm"], r["final_ohm"]
        require(abs(r["bank_mJ"]-.5e-6*r["total_nF"]*s["board_V"]**2)<1e-5 and
                abs(r["head_mJ"]-s["stored_head_mJ"])<1e-5, "Wrong stored energy")
        require(0 < r["delivered_mJ"] <= r["bank_mJ"]+r["head_mJ"] and
                0 <= r["balance_nJ"] <= 1, "Discharge balance")
        require(r["peak_cycle_W"] >= r["first_W"] >= s["first_cycle_floor_W"] and
                (r["first_W"] > 300) == (r0 == 34) and
                (r["peak_cycle_W"] > 300) == ((r0,r1) != (300,375)) and
                (r["peak_A"] > 3) == (r1 == 34), "Ideal isolation failure changed")
    print("Perfect source cut, bank connected:",sum(r["peak_cycle_W"]>300 for r in data),
          "of 384 exceed 300 W. Peak cycle W",max(r["peak_cycle_W"] for r in data))


def cable_replay(data, baseline):
    inputs = "vin ohm leak_x edge_ns charge_x cycles target_W DCR_ohm gain offset_A voltage_gain tau_us bank_nF"
    def key(r):
        return tuple(r[k] for k in inputs.split())
    grid(data,inputs+" maxstep_ns",(key(r)+(dt,) for r in baseline for dt in (.5,1,2)))
    for r in data:
        failed = r["ohm"] == 375
        require(0 < r["peak_A"] < 4 and r["above_4A_us"] == -1 and
                0 < r["start_V"] <= r["peak_V"] and (r["peak_V"] > 340) == failed and
                (r["above_340_us"] > 0) == failed, "Check open-cable replay")
    print("Open cable, failures in 18 replays:", sum(r["peak_V"]>340 for r in data),
          "peak V", max(r["peak_V"] for r in data))


def check(rows):
    legend()
    runpy.run_path(str(ROOT/"scripts/permit.py"))["validate"]()
    backup(rows("backup"))
    outlet(rows("outlet"))
    return_paths(rows("return-paths"))
    cable_replay(rows("open-steps"),rows("no-trip"))
    steps = rows("head-step")
    step(steps)
    stored_energy(rows("stored-energy"),steps)
    print("DFM3 retains failed-switch, internal storage and load-step blockers. HOLD.")
