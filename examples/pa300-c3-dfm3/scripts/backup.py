"""Secondary-side protection feasibility only. No hardware implementation or I/O.
The normal control path is deliberately bypassed in every fault case. Use an
independent KCL current estimate and an idealized second source interrupter.
"""
from itertools import product
from multiprocessing import get_context
import math
import numpy as np

from supervisor import deck, replace, sim, ROOT
from cable import rows, save

MODES = ("normal", "open_blind", "stuck", "stuck_no_cut", "internal_short")


def build(case, ohm, mode, angle, delay, sign, step, unused):
    base = {"normal":"connected","open_blind":"sensor_high","stuck":"stuck",
            "stuck_no_cut":"stuck","internal_short":"short"}[mode]
    src = deck(case, base, angle, .5, 1, step)
    # Keep the original permit waveform as evidence. Ignore its command.
    src = src.replace("Bctrl ctrl 0 v={v(permit)*", "Bctrl ctrl 0 v={1*")
    v0 = float(src.split("Cterminal board 0 5n ic=")[1].splitlines()[0])
    il = float(src.split("L1 p pick 2.2m ic=")[1].splitlines()[0])
    g = 1 + sign*.02
    # Opposite gain and offset errors deliberately degrade the current
    # subtraction. Include the board-terminal displacement current.
    q = f"""
* Independent measurements, latch and emergency source removal assumption
Bdiff rawd 0 v={{{g}*i(Vsensor)-{2-g}*i(Lfilm)+({sign*.02})}}
Rd rawd diff 1k
Cd diff 0 0.15n ic={v0/ohm}
Bi2 rawi 0 v={{{g}*i(Vsensor)+({sign*.01})}}
Ri2 rawi ib 1k
Ci2 ib 0 0.15n ic={il}
Bv2 rawb 0 v={{{1+sign*.005}*v(board)}}
Rv2 rawb vb 1k
Cv2 vb 0 0.15n ic={v0}
Bcmp cmp 0 v={{max(0,min(1,max(max((v(vb)-321)*10,(abs(v(ib))-3.35)*100),(.25-v(diff))*100)))}}
Bhold 0 memory i={{0.1*v(cmp)*(1-v(memory))}}
Cstore memory 0 1n ic=0
Rstore memory 0 1g
Rdelay memory delay 1meg
Cdelay delay 0 {delay/math.log(2)}p ic=0
Barmed armed 0 v={{max(0,min(1,(.505-v(delay))*100))}}
Bactual actual 0 v={{{"1" if mode=="stuck_no_cut" else "v(armed)"}*v(ctrl)}}
Edrive src b actual 0 1"""
    src = replace(src,"Edrive src b ctrl 0 1",q)
    return replace(src,".save v(permit)",".save v(armed) v(actual) v(memory) v(diff) v(permit)")


def metrics(vec,args):
    t = vec("time")*1e6
    event, latch, armed, actual, v, i, fault, tail = (
        vec(n) for n in ("v(event)","v(memory)","v(armed)","v(actual)","v(board)",
                         "i(l1)","i(lfault)","v(tail)"))
    if not np.isfinite([t,event,latch,armed,actual,v,i,fault,tail]).all():
        raise ArithmeticError("nonfinite trace")
    def first(check):
        k = np.flatnonzero(check)
        return float(t[k[0]]) if k.size else -1
    at, detect, stop = first(event>.5), first(latch>.5), first(armed<.001)
    if at<0 or t[-1]<at+64:
        raise ArithmeticError("incomplete simulation")
    after = t>stop+.02
    return [at,detect,stop,stop-at if stop>0 else -1,max(v),max(abs(i)),max(abs(fault)),
            max(abs(v-tail)),max(abs(actual[after])) if stop>0 else -1,
            max(armed[after]) if stop>0 else -1]


def init():
    global run
    run = sim.engine(build,damped=False,extra_metrics=metrics)


def solve(job):
    c,r,mode,angle,delay,sign,step,_ = job
    return [r,c["bank_nF"],MODES.index(mode),angle,delay,sign,step,*run(job)[-10:]]


def jobs():
    for c,m in product(rows("no-trip"),MODES):
        for phase in (range(0,360,90) if m in ("open_blind","stuck") else [90]):
            for sign in (-1,1):
                yield c,c["ohm"],m,phase,1,sign,2,0
        if m in ("stuck","open_blind"):
            yield c,c["ohm"],m,90,1,-1,.5,0
            yield c,c["ohm"],m,90,5,-1,2,0


if __name__=="__main__":
    cases=list(jobs())
    with get_context("spawn").Pool(5,initializer=init) as pool:
        data=list(pool.imap(solve,cases))
    save("backup","ohm bank_nF mode phase_deg delay_us sign step_ns event_us detect_us "
         "stop_us elapsed_us board_V choke_A local_fault_A contact_V residual_V reenable", data)
    example=next(x for x in cases if x[1]==375 and x[0]["bank_nF"]==4180 and x[2]=="stuck" and x[6]==.5)
    (ROOT/"checks/backup.cir").write_text(build(*example)+"\n",newline="\n")
    for code,m in enumerate(MODES):
        for lag in [1,5]:
            sub=np.array([r for r in data if r[2]==code and r[4]==lag])
            if len(sub):
                print(m,lag,len(sub),"missing trip",sum(sub[:,9]<0),"pretrip",sum((sub[:,8]>0)&(sub[:,8]<sub[:,7])),
                      "peaks",sub[:,10:].max(0).round(5))
