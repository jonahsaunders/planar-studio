"""Offline PA300 cable fault tests. No board I/O. The model deliberately has
no current-sensor trip. The output driver, latching and source interruption
are represented by a delay. This is not device-level timing qualification.
"""
import csv
from pathlib import Path
from multiprocessing import get_context
import sys
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent/"pa300-c3-dfm3"/"scripts"))
from supervisor import deck as supervisor
from loaded import KEYS, replace, sim
from loss import open_deck
from cable import rows


def circuit(case, ohm, mode, phase, cap_nf, delay_us, step, unused):
    # An open cable with a stuck-high current reading. Only the independent
    # pilot or measured voltage can trip the circuit. Test each path alone.
    pilot = mode.startswith("pilot")
    if pilot:
        src = supervisor(case, "redundant", phase, .1, delay_us, step)
        a = src.index("Bpilot cont")
        b = src.index("Bset 0 latched")
        src = src[:a]+f"""* Insulated pilot loop. Open at the cable contact event.
Bloop loop 0 i={{(v(loop)-5)*(1-v(event))/100}}
Rloop loop 0 680
Cloop loop 0 {cap_nf}n ic=4.358974
Btrip trip 0 v={{max(0,min(1,(1.50-v(loop))*50))}}
"""+src[b:]
        # Preserve the original actuator. Expose its input for the timing audit.
        if mode == "pilot_drive_stuck":
            src = replace(src, "Bctrl ctrl 0 v={v(permit)*v(demandraw)}", "Bctrl ctrl 0 v={v(demandraw)}")
        return replace(src, ".save v(permit)", ".save v(loop) v(permit)")
    args = [case[k] for k in KEYS]
    args[5] = step
    src = open_deck(*args)
    # One divider open. Leave only the surviving ladder on the bus.
    src = replace(src, "Bdrive ctrl 0", "Bdrive demandraw 0")
    v0 = case["start_V"]
    extra = f"""* Conservative high trip corner. 22 pF plus parasitic load.
Rtop board vs 258k
Rbot vs 0 2k
Csense vs 0 45p ic={v0/130}
Btrip trip 0 v={{max(0,min(1,(v(vs)-{phase/130})*1000))}}
Bset 0 latched i={{.1*v(trip)*(1-v(latched))}}
Cmem latched 0 1n ic=0
Rmem latched 0 1g
Rprop latched lag 1meg
Cprop lag 0 {delay_us/np.log(2)}p ic=0
Bpermit permit 0 v={{max(0,min(1,(.505-v(lag))*100))}}
Bctrl ctrl 0 v={{{'1' if mode=='no_stop' else 'v(permit)'}*v(demandraw)}}
"""
    src = replace(src, "Edrive src", extra+"Edrive src")
    return replace(src, ".save v(board)", ".save v(permit) v(ctrl) v(latched) v(board)")


def metrics(vec,args):
    t=vec("time")*1e6
    v,i,latched,permit,drive=[vec(k) for k in ("v(board)","i(l1)","v(latched)","v(permit)","v(ctrl)")]
    if not np.isfinite([t,v,i,latched,permit,drive]).all():
        raise ArithmeticError("Non-finite waveform")
    def first(condition):
        hit = np.flatnonzero(condition)
        return float(t[hit[0]]) if len(hit) else -1
    event = first(vec("v(event)")>.5) if args[2].startswith("pilot") else 0
    trip, stop = first(latched>.5), first(permit<.001)
    if event<0 or t[-1]<event+60:
        raise ValueError("Incomplete event")
    if stop>=0 and stop+1>=t[-1]:
        raise ValueError("Incomplete trip")
    tail = max(abs(drive[t>stop+.01])) if stop>=0 else -1
    return [event,trip,stop,stop-event if stop>=0 else -1,max(v),max(abs(i)),tail,
            max(permit[t>stop+.01]) if stop>=0 else -1]


def cases():
    for r in rows("no-trip"):
        for angle in range(0,360,45):
            for cap in (.22,1.0):
                yield r,r["ohm"],"pilot",angle,cap,1.,2,0
        yield r,r["ohm"],"pilot",90,1.,1.,.5,0
        yield r,r["ohm"],"pilot_drive_stuck",90,1.,1.,2,0
        yield r,r["ohm"],"ovp",329,0,2.,2,0
        if r["ohm"]==375:
            yield r,r["ohm"],"ovp",329,0,2.,1,0
            yield r,r["ohm"],"no_stop",329,0,2.,2,0


def init():
    global run
    run=sim.engine(circuit,damped=False,extra_metrics=metrics)


def solve(job):
    r,ohm,mode,x,c,d,dt,_=job
    return [ohm,r["bank_nF"],mode,x if mode.startswith("pilot") else 0,
            0 if mode.startswith("pilot") else x,c,d,dt,*run(job)[-8:]]


if __name__=="__main__":
    tasks=list(cases())
    with get_context("spawn").Pool(3,initializer=init) as pool:
        data=[]
        for j,vals in enumerate(pool.imap(solve,tasks),1):
            data.append(vals)
            if j%10==0 or vals[2]=="ovp":
                print(j,vals,flush=True)
    out=ROOT/"evidence"
    out.mkdir(exist_ok=True)
    with (out/"cable.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow("ohm bank_nF mode phase_deg threshold_V loop_nF actuator_us step_ns event_us trip_us stop_us elapsed_us peak_V choke_A late_drive_V reenable".split())
        for row in data:
            w.writerow([f"{x:.10g}" if not isinstance(x,str) else x for x in row])
