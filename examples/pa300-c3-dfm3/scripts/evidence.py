"""Sanity-check C3 DFM3 studies. Expected failures are blockers, never passes for release."""
from itertools import product
from pathlib import Path
import csv

BASE = Path(__file__).resolve().parents[1]


def check_grid(data, keys, expected):
    actual = [tuple(r[k] for k in keys.split()) for r in data]
    if len(set(actual))!=len(actual) or set(actual)!=set(expected):
        raise ValueError("Missing, duplicated or unexpected condition: "+keys)


def averaged(data):
    values = product((115,125),(34,300,375),(34,300,375),(1.76,2.64),
                     (4227,4667),(1.125,1.875),(-1,1),(0,1),(0,1))
    check_grid(data,"vin initial_ohm final_ohm L1_mH total_nF head_mH sense_sign delay_cycles planned_pause",
               [v for v in values if v[1]!=v[2] or v[-1]==0])
    count = 0
    for r in data:
        fail = r["peak_W"]>300 or r["peak_V"]>340 or r["peak_A"]>=4 or r["peak_head_A"]>3
        if fail != (r["first_limit_ms"]>=0) or not 250<r["final_W"]<=300:
            raise ValueError("Inconsistent transient failure or final power")
        if fail:
            if r["initial_ohm"]==r["final_ohm"] or r["planned_pause"]:
                raise ValueError("Regression in fixed or planned load cases")
            count += 1
    if count!=320:
        raise ValueError("Unannounced impedance change result needs review")
    return count


def supervisor(data):
    expected = set()
    for load, bank, mode in product((34,300,375),(4180,4620),range(12)):
        for angle in (range(0,360,45) if mode in (1,9,10) else (90,)):
            for pole,delay in ((.1,.5),(.5,1)):
                expected.add((load,bank,mode,angle,pole,delay,2))
        if mode in (1,6,7,9):
            expected.add((load,bank,mode,90,.5,1,.5))
    check_grid(data,"ohm bank_nF mode phase_deg pole_us delay_us step_ns",expected)
    missed = 0
    for r in data:
        m = r["mode"]
        if r["inhibit_us"] < 0:
            if m not in (0,2) or r["latch_us"]!=-1 or r["residual_V"]!=-1:
                raise ValueError("Missing inhibit")
            missed += int(m==2)
            continue
        if m==0 or not r["event_us"]<=r["latch_us"]<r["inhibit_us"]:
            raise ValueError("Unexpected inhibit or incorrect event order")
        if abs(r["inhibit_us"]-r["event_us"]-r["elapsed_us"])>1e-5 or r["reenable"]>.001:
            raise ValueError("Latch or latency error")
        if m in (7,8):
            if r["residual_V"]<400 or (m==7 and r["L1_A"]<4):
                raise ValueError("Negative control failed to reproduce stuck drive")
        elif r["residual_V"]!=0 or r["L1_A"]>=4 or r["board_V"]>340:
            raise ValueError("Drive or output envelope changed")
        if m in (9,10,11) and r["elapsed_us"]>2:
            raise ValueError("Pilot study missed model budget")
        if m==6 and r["fault_A"]<100:
            raise ValueError("Recheck local short and storage path")
    if missed!=8:
        raise ValueError("Stuck-current-sensor failures changed")
    return missed


def studies(rows):
    a = averaged(rows("averaged"))
    b = supervisor(rows("supervisor"))
    step = rows("open-steps")
    check_grid(step,"ohm bank_nF maxstep_ns",product((34,300,375),(4180,4620),(.5,1,2)))
    if any((x["peak_V"]>340)!=(x["ohm"]==375) for x in step):
        raise ValueError("Open-cable failure sensitivity changed")
    with (BASE.parent/"pa300-c3/checks/replay.csv").open() as f:
        table = list(csv.DictReader(f))
    if sum({r["study"]:int(r["cases"]) for r in table}.values())!=3064:
        raise ValueError("Incomplete rerun")
    with (BASE/"checks/assembly-gaps.csv").open() as f:
        gaps={(r["ref_a"],r["ref_b"]):float(r["box_gap_mm"]) for r in csv.DictReader(f)}
    if gaps["C16","U4"]<1 or min(gaps.values())<=0:
        raise ValueError("Model clearance")
    print("HOLD.",a,"of 384 abrupt load changes outside limits.",b,"of 12 stuck-high cases missed.")
