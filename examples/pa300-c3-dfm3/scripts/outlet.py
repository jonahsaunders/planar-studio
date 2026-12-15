"""PA300 C3 external fault-limiter experiment. No equivalent parts on this board.
Keep both the cable/head and the two charged board capacitors in the transient.
"""
from multiprocessing import get_context
from itertools import product
from math import log

import numpy as np
from backup import build, replace, sim, ROOT, rows, save

MODES = ("attached","downstream","local","fail_closed")


def circuit(case, ohm, mode, phase, inductance, delay, step, unused):
    base = "normal" if mode=="attached" else "internal_short"
    src = build(case,ohm,base,phase,1,-1,step,0)
    v0 = src.split("Cterminal board 0 5n ic=")[1].splitlines()[0]
    i0 = src.split("Lcable tail line 0.5u ic=")[1].splitlines()[0]
    # The load-side cable and its charged capacitance can feed a fault
    # in reverse, even after the series switch disconnects the board.
    branch = f"""
* Hypothetical external series stage. Precharged, no startup or arc model.
Vfeed board breaker 0
Bswitch breaker sw i={{v(breaker,sw)*(1e-8+20*{"1" if mode=="fail_closed" else "v(run)"})}}
.model return D(Is=1e-10 N=1.5 Rs=.05)
Dreturn 0 sw return
Csn sw 0 200p ic={v0}
Lfeed sw series {inductance}u ic={i0}
Rfeed series port .08
Cport port 0 250p ic={v0}
* Measure the voltage across the branch rather than the event generator.
Berror err 0 v={{max(0,min(1,(v(board,port)-20)*.5))}}
Bstore 0 tripped i={{.1*v(err)*(1-v(tripped))}}
Ctrip tripped 0 1n ic=0
Rtrip tripped 0 1g
Ropening tripped wait 1meg
Copening wait 0 {delay/log(2)}p ic=0
Brun run 0 v={{max(0,min(1,(.51-v(wait))*50))}}
Bgap port sense i={{v(port,sense)*(1e-8+100*v(contact))}}"""
    src=replace(src,"Bgap board sense i={v(board,sense)*(1e-8+100*v(contact))}",branch)
    if mode!="local":
        src=replace(src,"Bfault board fault i={v(board,fault)","Bfault port fault i={v(port,fault)")
    # The external trip also requests a source cut through the backup path.
    src=replace(src,"Bhold 0 memory i={0.1*v(cmp)", "Bhold 0 memory i={0.1*max(v(cmp),v(err))")
    return replace(src,".save v(armed)",".save i(Vfeed) i(Lfeed) i(Lcable) v(port) v(sw) v(run) v(armed)")


def metrics(vec, args):
    t=vec("time")
    event, board, cmd, current, downstream, cable, choke, port, sw, fault, actual = (
        vec(n) for n in ("v(event)","v(board)","v(run)","i(vfeed)","i(lfeed)",
                         "i(lcable)","i(l1)","v(port)","v(sw)","i(lfault)","v(actual)"))
    if not np.isfinite([t,event,board,cmd,current,downstream,cable,choke,port,sw,fault,actual]).all():
        raise ArithmeticError("non-finite outlet result")
    at=np.flatnonzero(event>.5)[0]
    stop=np.flatnonzero(cmd<.001)
    if t[-1]-t[at]<60e-6 or (stop.size and stop[0]<at):
        raise ArithmeticError("short trace or premature inhibit")
    dt = (t[stop[0]]-t[at])*1e6 if stop.size else -1
    after = t>=t[at]+10e-6
    energy = np.trapezoid(np.maximum(0,board[at:]*current[at:]),t[at:])*1000
    return [dt,max(board),max(abs(choke)),max(abs(port)),max(abs(board-sw)),
            max(abs(current)),max(abs(downstream)),max(-cable),max(abs(fault)),energy,
            max(abs(current[after])),max(abs(actual[after]))]


def init():
    global run
    run=sim.engine(circuit,damped=False,extra_metrics=metrics)


def solve(job):
    c,r,mode,phase,l,delay,step,_=job
    return [r,c["bank_nF"],MODES.index(mode),phase,l,delay,step,*run(job)[-12:]]


def jobs():
    for c in rows("no-trip"):
        for mode in MODES:
            yield (c,c["ohm"],mode,90,150,.5,2,0)
        for l,delay,phase in product((120,180),(.25,1),(0,180)):
            yield (c,c["ohm"],"downstream",phase,l,delay,2,0)
        yield (c,c["ohm"],"downstream",90,150,.5,.5,0)


if __name__=="__main__":
    tasks=list(jobs())
    with get_context("spawn").Pool(4,initializer=init) as pool:
        data=list(pool.imap(solve,tasks))
    save("outlet","ohm bank_nF mode phase_deg feed_uH delay_us step_ns open_us board_V choke_A "
         "port_V switch_V feed_A series_A reverse_A fault_A delivered_mJ late_feed_A late_source_V",data)
    sample=next(j for j in tasks if j[1]==375 and j[0]["bank_nF"]==4180 and j[6]==.5)
    (ROOT/"checks/outlet.cir").write_text(circuit(*sample)+"\n",newline="\n")
    for k,m in enumerate(MODES):
        a=np.array([r[7:] for r in data if r[2]==k])
        print(m,len(a),np.round(a.max(0),5))
