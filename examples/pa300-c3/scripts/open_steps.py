"""Unprotected cable fault step-size sensitivity. B3 shared ngspice required."""
from itertools import product
from multiprocessing import get_context

from cable import rows,save
from loaded import KEYS
from loss import init,one


if __name__=="__main__":
    cases = []
    for r,dt in product(rows("no-trip"),(.5,1,2)):
        args = [r[k] for k in KEYS]
        args[5] = dt
        cases.append(args)
    with get_context("spawn").Pool(3,initializer=init) as p:
        data=p.map(one,cases)
    save("open-steps"," ".join(KEYS)+" start_V peak_V peak_A above_340_us above_4A_us last_V",data)
    for step in (.5,1,2):
        group=[r for r in data if r[5]==step]
        print(step,len(group),sum(r[-5]>340 for r in group),max(r[-5] for r in group))
