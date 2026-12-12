"""A/B comparison. C2 controller proxy, no cable impedance, new passives only."""
from multiprocessing import get_context
from loaded import ROOT, sim, sensing, replace, cases
from cable import rows, save

def deck(*args):
    # As in B3, combined film and head capacitance for the ideal periodic
    # initialization, then distinct parts on the same ideal output node.
    source=sensing.without_branch(*args)
    v=sim.freewheel(args[0],args[1],args[3],4447)[1]
    source=replace(source,".save time",".save i(L1) time")
    return replace(source,"Chead h 0 4447n",f"Cfilm h 0 4400n ic={v}\nRbleed h 0 495k\nChead h 0 47n")

def init():
    global run
    run=sim.engine(deck,damped=False,extra_metrics=sensing.metrics)

def one(x):
    a=(*x[:5],1,0,0,0,4447)
    y=run(a)
    return [*x[:5],y[5],y[12],y[13],y[14],y[15]]

if __name__=="__main__":
    original={tuple(r[k] for k in sim.FIELDS[:5]):r for r in rows("../../pa300-b3/as_drawn") if r["maxstep_ns"]==1}
    with get_context("spawn").Pool(6,initializer=init) as pool:
        runs=pool.map(one,list(cases("request")))
    data=[]
    for r in runs:
        old=original[tuple(r[:5])]
        data.append([*r[:5],old["head_V"],old["load_last_W"],*r[5:]])
    save("matched","vin ohm leak_x edge_ns charge_x C2_V C2_last_W C3_V C3_last_W load_peak_A L1_peak_A worst_cycle_W",data)
    print("C3 passives only",len(data),max(r[7] for r in data),max(r[8] for r in data),sum(r[8]>300 for r in data))
