"""PA300 C3 offline supervisor study. Run with the B3 solver and ngspice 46.
No controller, latch, sensors, power disconnect or protection authority in CAD.
The time of a fault is prescribed. The time of inhibition is a simulation result.
"""
from multiprocessing import get_context
import math
from pathlib import Path

import numpy as np

from loaded import circuit, replace, sim, KEYS
from cable import rows, save

ROOT = Path(__file__).resolve().parents[1]
T = 1e6 / 130000
MODES = ("connected", "open", "sensor_high", "sensor_low", "bias_loss",
         "drive_high", "short", "stuck", "no_latch", "redundant", "dual_open", "wire_loss")


def deck(case, mode, phase, pole, delay, step):
    args = [case[k] for k in KEYS]
    args[5:7] = step, 14
    source = replace(circuit(*args), ".options reltol", ".options itl4=100 minbreak=1e-14 reltol")
    at = .25 + (3 + phase / 360) * T
    event = f"{at:.10f}u"
    # Cable contact opens at the board. Leave the head, 0.5 uH lead and
    # a deliberately explicit stray capacitance on each side of the break.
    opened = mode in ("open", "sensor_high", "no_latch", "redundant", "dual_open")
    shorted = mode == "short"
    failed = mode in ("drive_high", "stuck")
    bias = mode == "bias_loss"
    v0 = sim.freewheel(args[0], args[1], args[3], args[-1]+47, args[7])[1]
    il = sim.freewheel(args[0], args[1], args[3], args[-1]+47, args[7])[0]
    cable = "1" if mode in ("sensor_high","redundant") else (
        "i(Vout)*(1-v(event))" if mode == "sensor_low" else "i(Vout)")
    # Test a separate normally-closed cable pilot. This requires a new
    # connector and wiring. Test it broken with an intact power path too.
    pilot = mode in ("dual_open", "redundant", "wire_loss")
    circuit_add = f"""
* Proposed monitor. All gains, poles, references and latch are idealized.
Vevent event 0 PULSE(0 1 {event} 20n 20n 200u 400u)
Bcontact contact 0 v={{1-{int(opened)}*v(event)}}
Bgap board sense i={{v(board,sense)*(1e-8+100*v(contact))}}
Vout sense tail 0
Ctail tail 0 1n ic={v0}
Cterminal board 0 5n ic={v0}
Bshort short 0 v={{{int(shorted)}*v(event)}}
* Local terminal fault with explicit loop R and L. No extrapolation of
* component models is justified beyond a current or thermal rating.
Bfault board fault i={{v(board,fault)*(1e-8+100*v(short))}}
Lfault fault fl 100n ic=0
Rfault fl 0 .1
Bcurrent amp 0 v={{i(Vsensor)}}
Bcable lead 0 v={{{cable}}}
Bpilot cont 0 v={{1-{int(pilot)}*v(event)}}
Rpilot cont pm 1k
Cpilot pm 0 {pole}n ic=1
Rcur amp im 1k
Ccur im 0 {pole}n ic={il}
Rdet lead cm 1k
Cdet cm 0 {pole}n ic={v0/args[1]}
Evoltage volt 0 board 0 1
Rvolt volt vm 1k
Cvolt vm 0 {pole}n ic={v0}
* Monitor sees an established load. No turn-on blanking or reset.
Btrip trip 0 v={{max(0,min(1,max(max((v(vm)-322)*10,(abs(v(im))-3.4)*100),max((.20-v(cm))*100,max({int(bias)}*v(event),(.5-v(pm))*100)))))}}
Bset 0 latched i={{v(trip)*(1-v(latched))*.1}}
Cmemory latched 0 1n ic=0
Rmemory latched 0 1g
* First-order actuator whose nominal 50 percent delay is delay microseconds.
Rprop latched lag 1meg
Cprop lag 0 {delay/math.log(2)}p ic=0
Bpermit permit 0 v={{max(0,min(1,(.505-v(lag))*100))}}
"""
    source = replace(source, "Lcable board line", "Lcable tail line")
    source = replace(source, "Bdrive ctrl 0", "Bdrive demandraw 0")
    inhibit = "1" if mode in ("no_latch", "stuck") else "v(permit)"
    cmd = "(437.5*v(event)+(1-v(event))*v(demandraw))" if failed else "v(demandraw)"
    source = replace(source, "Edrive src", circuit_add +
                     f"Bctrl ctrl 0 v={{{inhibit}*{cmd}}}\nEdrive src")
    return replace(source, ".save v(board)", ".save v(permit) v(ctrl) v(latched) v(event) "
                   "v(tail) i(Vout) i(Lfault) v(board)")


def vectors(vec, args):
    t = vec("time")*1e6
    board, tail, amps, cmd, latch, permit, fault = (
        vec(n) for n in ("v(board)", "v(tail)", "i(l1)", "v(ctrl)", "v(latched)",
                         "v(permit)", "i(lfault)"))
    if not np.isfinite([t, board, tail, amps, cmd, latch, permit, fault]).all():
        raise ArithmeticError("non-finite trace")
    def first(hit):
        ii = np.flatnonzero(hit)
        return float(t[ii[0]]) if len(ii) else -1.
    at = first(vec("v(event)")>.5)
    detect = first(latch>.5)
    stop = first(permit<.001)
    if at < 0 or t[-1] < at+64:
        raise ArithmeticError("incomplete run")
    residual = float(np.max(abs(cmd[t>stop+.01]))) if 0<stop<t[-1]-.02 else -1
    since = t>=at
    return [at, detect, stop, stop-at if stop>0 else -1, max(board), max(abs(amps)),
            max(abs(fault)), max(abs(board[since]-tail[since])), residual,
            float(max(permit[t>stop+.01])) if residual>=0 else -1]


def for_engine(case, ohm, mode, deg, pole, delay, step, snubber):
    return deck(case, mode, deg, pole, delay, step)


def init():
    global run
    # Pass the load to the inherited metrics function. Only the final ten
    # additional metrics from this study are used.
    run = sim.engine(for_engine, damped=False, extra_metrics=vectors)


def solve(task):
    case, mode, deg, pole, delay, step = task
    y = run((case,case["ohm"],mode,deg,pole,delay,step,0))[-10:]
    return [case["ohm"],case["bank_nF"],MODES.index(mode),deg,pole,delay,step,*y]


def jobs():
    for c in rows("no-trip"):
        for m in MODES:
            for deg in (range(0,360,45) if m in ("open","dual_open","redundant") else [90]):
                for pole, delay in [(.1,.5),(.5,1)]:
                    yield (c,m,deg,pole,delay,2)
        for m in ("open","redundant","short","stuck"):
            yield (c,m,90,.5,1,.5)


def main():
    inputs = list(jobs())
    with get_context("spawn").Pool(5,initializer=init) as pool:
        data = list(pool.imap(solve,inputs))
    save("supervisor","ohm bank_nF mode phase_deg pole_us delay_us step_ns event_us "
         "latch_us inhibit_us elapsed_us board_V L1_A fault_A contact_V residual_V reenable",data)
    sample = next(j for j in inputs if j[0]["ohm"]==375 and j[0]["bank_nF"]==4180
                  and j[1]=="redundant" and j[2]==90 and j[-1]==.5)
    (ROOT/"checks/supervisor.cir").write_text(deck(*sample)+"\n",newline="\n")
    for code,mode in enumerate(MODES):
        s=[r for r in data if r[2]==code]
        print(mode,len(s),sum(r[9]<0 for r in s),"no inhibit command. Max delay, board V, choke A, "
              "fault A, contact V and residual V",*[round(max(float(r[i]) for r in s),5) for i in range(10,16)])


if __name__=="__main__":
    main()
