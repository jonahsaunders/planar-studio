"""Independent ngspice transient check of a hypothetical load-side disconnect.

A stiff pre-event DC bus deliberately removes the converter dynamics. Every
actuator responds to measured voltages/current through an abstract trip latch.
No board implementation, gate-drive outputs or release authority.
"""
import csv
import sys
from itertools import product
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent / "pa300-review"))
from check_networks import Simulator, require

T = 1/130000
START = 2*T
DURATION = 10*T


def simulate(sim, r0, r1, dwell, lh, mode, step):
    # Use nominal feed components, +1% pre-current and the slower delay.
    j = min(1.03, (270/r0)**.5, 310/(r0+.62))*1.01
    h = j*(r0+.5)
    feed = j + h/50000
    b = h+.4*feed
    lag = 1 if mode == "single" else .75
    trigger = START+dwell*T if dwell else DURATION*2
    deck = [
        f"Vbank b 0 {b:.13g}",
        f"Vchange event 0 PWL(0 0 {START} 0 {START+5e-9} 1 {trigger} 1 {trigger+5e-9} 0)",
        # nF * V / mA gives us. The latch runs on after initial detection.
        "Ctime latch 0 1n ic=0",
        "Rtime latch 0 1g",
        "Bset 0 latch i={((abs(v(b,h))>2) || (i(vprobe)*1.02>1.16) || "
        "(v(b)>328) || (v(latch)>.005)) ? 1m : 0}",
        f"Ben en 0 v={{v(latch)<{lag} ? 1 : 0}}",
        f"Bdump drain 0 v={{v(latch)>{lag+.25} ? 1 : 0}}",
        "Vhold on 0 1",
        ".model pole sw(ron=.1 roff=1e10 vt=.5 vh=.05)",
        ".model bleed sw(ron=.03 roff=1e10 vt=.5 vh=.05)",
        ".model clamp d(is=1e-12 rs=.02 n=1.1)",
        "Sa b m "+("on" if mode in ("single","weld") else "en")+" 0 pole",
        "Sb m sw "+("on" if mode == "weld" else "en")+" 0 pole",
        f"Cpole sw 0 100p ic={b-.2*feed}",
        f"Cmid m 0 100p ic={b-.1*feed}",
        "Dfeed 0 sw clamp",
        "Vprobe sw p 0",
        "Rfeed p q .2",
        f"Lfeed q h 68.5u ic={feed}",
        f"Ch h 0 47n ic={h}",
        "Rleak h 0 50k",
        "Dh 0 h clamp",
        f"Lhead h a {lh}m ic={j}",
        "Vj a x 0",
        f"Bload x 0 i={{v(x)/({r0+.5}+({r1-r0})*v(event))}}",
        "Vdump h out 0",
        "Sd out d drain 0 bleed",
        "Rd d 0 20",
        "Bj j 0 v={i(vj)}",
        "Bi i 0 v={i(vprobe)}",
        "Bd y 0 v={i(vdump)}",
    ]
    if mode != "single":
        deck.extend(["Se out e drain 0 bleed","Re e 0 20"])
    t, event, head, amps, current, dump, en, shunt, sw, m = sim.run(
        deck,DURATION,step,["event","h","j","i","y","en","drain","sw","m"])
    def first(cond):
        valid = np.flatnonzero(cond & (t > START/2))
        require(len(valid) > 0,"Missing actuator request")
        return (t[valid[0]]-START)*1e6

    require(abs(np.interp(T,t,amps)-j) < 1e-4 and
            abs(np.interp(T,t,head)-h) < .01, "Initial response")
    watts = (r0+(r1-r0)*event)*amps**2
    def integral(y):
        return np.r_[0, np.cumsum(np.diff(t)*(y[1:]+y[:-1])/2)]

    # Interpolate the integral on both edges of every one-period window.
    energy = integral(watts)
    fixed = np.interp(START+np.arange(9)*T,t,energy)
    ends = np.unique(np.r_[t,t+T])
    ends = ends[(ends <= t[-1]) & (ends >= t[0]+T)]
    rolling = (np.interp(ends,t,energy)-np.interp(ends-T,t,energy))/T
    result = [first(en<.5),first(shunt>.5),max(head),max(abs(amps)),max(abs(current)),
              max(abs(dump)),integral(abs(head*dump))[-1]*1e3,max(np.diff(fixed))/T,
              max(rolling),max(max(abs(b-m)),max(abs(m-sw)))]
    require(np.isfinite(result).all() and 0 < result[0] < result[1], "Trip sequence")
    return np.array(result)


def run():
    sim = Simulator()
    data = []
    for mode in ("pair","single","weld"):
        for (r0,r1), dwell, lh in product([(34,375),(375,34),(300,34),(375,300)],
                                          (0,.25,.5,.75,1), (1.125,1.875)):
            a,b = [simulate(sim,r0,r1,dwell,lh,mode,dt) for dt in (20e-9,10e-9)]
            worst = np.maximum(a,b)
            error = abs(a[8]-b[8])
            trip = int(worst[2] > 340 or worst[3] > 3 or worst[7] > 300 or worst[8] > 300)
            data.append([mode,r0,r1,dwell,lh,trip,error,*worst])
        group = np.array([r[5:] for r in data if r[0] == mode])
        print(mode, "limit violations", sum(group[:,0]), "maxima",
              np.round(group.max(0),4),flush=True)
        require(len(group) == 40 and np.max(group[:,1]) < .1, "Resolution check")
        if mode == "weld":
            require(group[:,0].sum() > 0 and group[:,6].max()>30, "Lost fault control")
        else:
            require(group[:,0].sum()==0, "Proposed nominal case exceeded envelope")
    with (ROOT/"evidence/disconnect-spice.csv").open("w",newline="") as out:
        writer = csv.writer(out,lineterminator="\n")
        writer.writerow(("mode start_ohm event_ohm return_cycles head_mH failed delta_W "
                         "open_request_us dump_request_us head_V head_A feed_A dump_A dump_mJ "
                         "aligned_W rolling_W pole_V").split())
        for row in data:
            writer.writerow([row[0]]+[f"{v:.8g}" for v in row[1:]])


if __name__ == "__main__":
    run()
