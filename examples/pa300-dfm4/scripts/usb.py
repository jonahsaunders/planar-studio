"""USB-C pin, routing and CC attachment regressions for the controller port.
Uses KiCad 10 Python with NumPy and the ngspice shared library.
"""
import csv
from collections import defaultdict
from itertools import product
from math import dist
from pathlib import Path
import sys

import pcbnew as k
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/"pa300-review"))
from check_networks import Network, Simulator, require


def table(name,columns,rows):
    with (ROOT/"evidence"/name).open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(columns.split())
        for row in rows:
            w.writerow([x if isinstance(x,str) else f"{x:.9g}" for x in row])


def routes(a):
    """Lengths of the actual copper centre lines to the 27 ohm resistors."""
    board=k.LoadBoard(str(ROOT/"hardware/PA300.kicad_pcb"))
    def point(ref,pin):
        p,=[p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber()==str(pin)]
        return tuple(p.GetPosition())

    def distance(net,start,end):
        graph=defaultdict(list)
        for t in board.GetTracks():
            if t.GetNetname()!=net:
                continue
            require(not isinstance(t,k.PCB_VIA) and t.GetLayer()==k.F_Cu,net)
            u,v=tuple(t.GetStart()),tuple(t.GetEnd())
            graph[u].append(v)
            graph[v].append(u)
        seen=set()
        search=[(start,0)]
        while search:
            u,value=search.pop()
            if u==end:
                return value
            if u in seen:
                continue
            seen.add(u)
            search.extend((v,value+dist(u,v)/1e6) for v in graph[u] if v not in seen)
        raise ValueError(("Missing route",net,start,end))

    records=[]
    for name,num,res,pin,entry,exit_pin in [("dm",7,"R28",51,1,6),("dp",6,"R27",52,3,4)]:
        net="usb_"+name
        require(a.value(res)==27 and a.node(res)==net and a.node(res,2)==a.node("U4",pin)==name,res)
        require(a.node("D10",entry)==a.node("D10",exit_pin)==net, "Protection path")
        pair=[side+str(num) for side in ("A","B")]
        require(all(a.node("J3",p)==net for p in pair),net)
        pads=[point("J3",p) for p in pair]
        bridge=distance("/"+net.upper(),*pads)
        require(0<bridge<=3.5,"Excess Type-C shorting trace")
        for letter,start in zip(pair,pads):
            nodes=[start,point("D10",entry),point("D10",exit_pin),point(res,1)]
            lengths=[distance("/"+net.upper(),i,j) for i,j in zip(nodes,nodes[1:])]
            route=distance("/"+net.upper(),start,nodes[-1])
            require(abs(sum(lengths)-route)<1e-6,"Protection bypass")
            records.append([letter,net,res,pin,bridge,*lengths,route])
    table("usb-routes.csv","J3 net resistor U4_pin join_mm to_D10_mm across_D10_mm from_D10_mm total_to_R_mm",records)
    print("J3 pin, join mm, length to resistor mm",[(r[0],round(r[4],4),round(r[-1],4)) for r in records])


def attach(a):
    # Illustrative 5 V pull-ups per TI SDAA284, figures 1-6 and 1-7.
    sources=[("default",56000,.20,.25,.61),("1.5A",22000,.05,.70,1.16),("3A",10000,.05,1.31,2.04)]
    for p in ("A4","A9","B4","B9"):
        require(a.node("J3",p)==a.node("D10",5)==a.node("U5",1)=="vbus","VBUS")
    for p in ("A1","A12","B1","B12","SH"):
        require(a.node("J3",p)==a.node("D10",2)=="0","Return")
    for p,r,cc in [("A5","R51","cc1"),("B5","R52","cc2")]:
        require(a.node("J3",p)==a.node(r)==cc and a.node(r,2)=="0" and a.value(r)==5100,r)
        require({key for key,n in a.names.items() if n.lower()==cc}=={("J3",p),(r,"1")},cc)
    sim=Simulator()
    rows=[]
    for fault in ("none","open","short","bridge"):
        corners=list(product((4.75,5.25),(-1,1),(-1,1),(50,200))) if fault=="none" else [(5,0,0,100)]
        runs=list(product(("A5","B5"),sources,corners))
        deck,nodes=[],[]
        for i,(side,source,corner) in enumerate(runs):
            volts,ps,ds,pf=corner
            hot,cold=(("R51","R52") if side=="A5" else ("R52","R51"))
            rp=source[1]*(1+source[2]*ps)
            rd=a.value(hot)*(1+.01*ds)
            # The other CC terminal is not connected to the remote pull-up.
            rd={"open":1e10,"short":.05}.get(fault,rd)
            x,y=f"a{i}",f"b{i}"
            deck.extend([f"V{i} p{i} 0 PWL(0 0 1n {volts})",f"Rp{i} p{i} {x} {rp}",
                         f"Rd{i} {x} 0 {rd}",f"Rt{i} {y} 0 {a.value(cold)}",
                         f"Cx{i} {x} 0 {pf}p ic=0",f"Cy{i} {y} 0 {pf}p ic=0"])
            if fault=="bridge":
                deck.append(f"Rb{i} {x} {y} .1")
            nodes.extend([x,y])
        t,*signals=sim.run(deck,120e-6,25e-9,nodes)
        for i,(side,(label,r,tol,lo,hi),(v,ps,ds,pf)) in enumerate(runs):
            x,y=signals[2*i:2*i+2]
            rp=r*(1+ps*tol)
            rd=5100*(1+.01*ds)
            valid=lo<=x[-1]<=hi and abs(y[-1])<1e-4
            require(valid==(fault=="none"),(fault,side,label,x[-1],y[-1]))
            us=-1
            if valid:
                expected=v*rd/(rp+rd)
                require(abs(x[-1]-expected)<1e-6,"DC divider")
                us=np.interp(.9*expected,x,t)*1e6
                require(abs(us-np.log(10)*rp*rd/(rp+rd)*pf*1e-6)<.005,"CC time constant")
            rows.append([side,label,fault,v,rp,ds,pf,x[-1],y[-1],us,int(valid)])
    require(len(rows)==114 and sum(r[-1] for r in rows)==96,"CC coverage")
    for name,*_ in sources:
        vals=[r[7] for r in rows if r[1]==name and r[-1]]
        print(name, len(vals), "active V", min(vals),max(vals))
    print("Max 90% rise us",max(r[-2] for r in rows),"18 invalid fault controls")
    table("usb-cc.csv","active_J3 source fault pullup_V Rp_ohm Rd_error_percent C_pF active_V inactive_V rise90_us valid",rows)


if __name__=="__main__":
    network=Network("pa300-dfm4/hardware/PA300.kicad_sch","DGND")
    routes(network)
    attach(network)
