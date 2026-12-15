"""Check DFM4 receiver margins and passive decay. No powered IC transient model."""
from itertools import product
from math import log
from pathlib import Path
import csv
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/"pa300-review"))
from check_networks import Simulator, Network, require


def run():
    a = Network("pa300-dfm4/hardware/PA300.kicad_sch","PRI_GND")
    g = Network("pa300-guard/hardware/PA300_Guard.kicad_sch","P_RET")
    require([a.node("U8",p) for p in (2,3,4,5)] == ["ext_en","0","permit","vhot"],"U8")
    require(a.node("J4",3) == "ext_en" and a.node("J4",2) == "0" and
            a.node("J4",1) == "vhot", "Bias tail")
    require([a.node(ref,p) for ref,p in (("U1",4),("U2",4),("U3",10))] == ["permit"]*3,
            "Local enables")
    require([g.node("J8"),g.node("R24",2),g.node("R26")] == ["permit"]*3 and
            g.node("U10",4) == g.node("R24") and g.node("R26",2) == "0","G1 connector")
    require(a.node("C37") == "vhot" and a.node("C37",2) == "0" and
            abs(a.value("C37")-100e-9)<1e-14,"Bypass")
    input_pulls = ("R49","R50")
    output_pulls = ("R17","R47","R48")
    for ref in input_pulls + output_pulls:
        require(a.node(ref)==("ext_en" if ref in input_pulls else "permit") and
                a.node(ref,2)=="0" and a.value(ref)==1000,ref)
    require(abs(g.value("R24")-4.7)<1e-8 and g.value("R26")==10000,"Guard passives")
    series = 1.01*g.value("R24")
    remote = .99*g.value("R26")
    # Budget the remote shunt as a parallel load on the far end. This
    # conservatively adds the harness drop to the R26 current.
    def high(src, z, pulls, bias, guard):
        conductance = sum(1/(a.value(r)*.99) for r in pulls) + (1/remote if guard else 0)
        v = (src-z*bias)/(1+z*conductance)
        return v, v*conductance+bias

    dc = []
    for cable, offset, supply in product((0,5), (0,.1), (4.75,5,5.25)):
        limit = max(2.7,.7*supply)
        old,_ = high(3.8,series+cable,output_pulls,30e-6,True)
        ext,in_i = high(3.8,series+cable,input_pulls,5e-6,True)
        # Subtract the entire reference shift after resistive loss.
        old -= offset
        ext -= offset
        # Include an additional one ohm of local source-to-load routing.
        en,out_i = high(3.8,1,output_pulls,30e-6,False)
        ext_low = .55+offset+(series+cable)*5e-6
        local_low = .55+210e-6
        require(min(ext-3.33, en-limit, 1.51-ext_low, 1.2-local_low)>0 and
                max(in_i,out_i)<.032,"Receiver corner")
        dc.append([cable,offset,supply,old-limit,ext-3.33,en-limit,1.51-ext_low,
                   1.2-local_low,in_i*1000,out_i*1000])
    require(min(r[3] for r in dc)<0,"Lost prior failure case")
    print("High margins (V), previous, input, local",np.round(np.min(dc,axis=0)[3:6],5))
    write("receiver-dc", "cable_ohm return_V VHOT_V old_margin_V input_margin_V "
          "local_margin_V input_low_margin_V local_low_margin_V request_mA local_mA", dc)
    # Cable goes open or buffer output is high impedance. Do not assume
    # that the output is high impedance through every power transition.
    deck, nodes, cases = [], [], []
    for label,pulls,ua,threshold in [("input",input_pulls,5,1.51),
                                     ("local",output_pulls,220,1.2)]:
        for missing,cap in product(("none",*pulls),(50,200,500,1000)):
            idx = len(nodes)
            node = f"x{idx}"
            nodes.append(node)
            rs = [1.01*a.value(r) for r in pulls if r!=missing]
            for j,r in enumerate(rs):
                deck.append(f"R{idx}_{j} {node} 0 {r}")
            deck.extend([f"I{idx} 0 {node} {ua}u",f"C{idx} {node} 0 {cap}p ic=5.25"])
            eq = 1/sum(1/r for r in rs)
            floor = eq*ua*1e-6
            us = eq*cap*1e-6*log((5.25-floor)/(threshold-floor))
            cases.append([label,missing,cap,ua,threshold,floor,us])
    t,*signals = Simulator().run(deck,12e-6,1e-9,nodes)
    for row,v in zip(cases,signals,strict=True):
        level = row[4]
        actual = np.interp(level,v[::-1],t[::-1])*1e6
        require(v[0]>level>v[-1] and abs(actual-row[-1])<.0001,"RC mismatch")
        row.append(actual)
    for label in ("input","local"):
        print(label,"maximum passive crossing us",max(row[-1] for row in cases if row[0]==label))
    write("receiver-release","node open pF bias_uA target_V asymptote_V math_us spice_us",cases)


def write(name,header,rows):
    with (ROOT/f"evidence/{name}.csv").open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(header.split())
        for row in rows:
            w.writerow([x if isinstance(x,str) else f"{x:.8g}" for x in row])


if __name__ == "__main__":
    run()
