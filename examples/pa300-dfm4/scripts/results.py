"""Engineering regressions only. A missing failure control is an error."""
import csv
from collections import Counter
from math import exp, isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(name,n):
    with (ROOT/"evidence"/(name+".csv")).open(encoding="utf8") as f:
        data = list(csv.DictReader(f))
    if len(data)!=n or any(None in r or None in r.values() for r in data):
        raise ValueError(name)
    return data


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def verify():
    require("ENGINEERING HOLD" in (ROOT/"README.md").read_text(encoding="utf8"),"Missing warning")
    parts = rows("population",137)
    bom = rows("bom",42)
    require(all(r["Status"]=="HOLD" for r in parts+bom),"Assembly release")
    require(sum(int(r["Qty"]) for r in bom)==106 and
            sum(int(r["Paste flashes"]) for r in parts)==313,"Inventory")
    require({r["Reference"] for r in parts if r["Process"]=="DNP"} ==
            {"R31","R32","R33","R34","J7"},"Isolation links")
    for r in rows("receiver-release",28):
        require(0<float(r["spice_us"])<1.27 and
                abs(float(r["spice_us"])-float(r["math_us"]))<.0001,"Passive release")
    dc=rows("receiver-dc",12)
    require(min(float(r["old_margin_V"]) for r in dc)<-.08,"Old harness corner")
    for r in dc:
        require(float(r["input_margin_V"])>.29 and float(r["local_margin_V"])>.11,"Logic margin")
    cable=rows("cable",116)
    require(Counter(r["mode"] for r in cable) ==
            {"pilot":102,"pilot_drive_stuck":6,"ovp":6,"no_stop":2},"Cable coverage")
    for r in cable:
        if r["mode"]=="pilot":
            require(float(r["peak_V"])<=340 and float(r["choke_A"])<4
                    and 0<float(r["elapsed_us"])<7 and float(r["late_drive_V"])<.001,"Pilot")
        if r["mode"]=="no_stop":
            require(float(r["peak_V"])>340,"Missing unconstrained cable failure")
        if r["mode"]=="pilot_drive_stuck":
            require(float(r["late_drive_V"])>1,"Missing stuck drive")
    require(sum(float(r["stop_us"])<0 for r in cable if r["mode"]=="ovp")==2,
            "Voltage-only misses")
    models=rows("limiter",357)
    failures = {"limited":0,"single_path":0,"late":104,"no_dump":96,
                "welded":1514,"unchanged_request":1280,"no_break":1520}
    for mode,count in failures.items():
        group=[r for r in models if r["mode"]==mode]
        require(len({(r["initial_ohm"],r["final_ohm"],r["return_cycles"]) for r in group})==51,mode)
        require(sum(int(r["failed"]) for r in group)==count,mode)
        for r in group:
            require(int(r["cases"])==64 and int(r["unstable"])==0 and
                    all(isfinite(float(v)) for k,v in r.items() if k!="mode"),mode)
            if count==0:
                require(float(r["rolling_W"])<=300 and float(r["aligned_W"])<=300 and
                        float(r["head_V"])<=340 and float(r["bank_V"])<=340 and
                        float(r["head_A"])<=3 and float(r["choke_A"])<4,mode)
                if r["initial_ohm"]!=r["final_ohm"]:
                    require(int(r["no_response"])==0,mode)
    spice=rows("disconnect-spice",120)
    for mode,count in [("pair",0),("single",0),("weld",9)]:
        group=[r for r in spice if r["mode"]==mode]
        require(len(group)==40 and sum(int(r["failed"]) for r in group)==count,mode)
        require(max(float(r["delta_W"]) for r in group)<.1,"ngspice resolution")
    # Lower bound for a nonnegative head voltage after a full-power 34 to
    # 375 ohm step. Even an instant ideal clamp to 0 V cannot reset current.
    z=(375+.5)/(130000*1.875e-3)
    floor=375*(300/34)*(1-exp(-2*z))/(2*z)
    require(floor>1000,"Passive contradiction")
    print(f"Ideal 0 V clamp. First cycle at least {floor:.2f} W. "
          f"Necessary pre-event bound for this step {300*300/floor:.2f} W.")
    print("Evidence consistent, including the failures. ENGINEERING HOLD.")


if __name__=="__main__":
    verify()
