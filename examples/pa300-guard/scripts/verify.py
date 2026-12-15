"""Offline engineering checks for the PA300 G1 study. No release path."""
import csv
from itertools import product
from math import isfinite, log
from pathlib import Path
from shutil import copytree
from subprocess import run, PIPE, STDOUT
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from design import CAD, ROOT, parts

PROJ = "PA300_Guard"
DATA = ROOT/"evidence"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def cli(*args, fail=False):
    result = run(["kicad-cli",*args], stdout=PIPE, stderr=STDOUT)
    check(result.returncode == (5 if fail else 0), result.stdout.decode(errors="replace")[-1000:])


def netlist(xml):
    root = ET.parse(xml)
    nodes = {}
    components = root.findall("./components/comp")
    check({c.get("ref") for c in components} == set(parts) and len(components)==84, "component inventory")
    for c in components:
        r = c.get("ref")
        p = parts[r]
        check((c.findtext("value"),c.findtext("footprint"),c.findtext("fields/field[@name='MPN']"))==
              (p["value"],p["fp"],p["mpn"]), r)
    for n in root.findall("./nets/net"):
        for t in n.findall("node"):
            key = t.get("ref"),int(t.get("pin"))
            check(key not in nodes, ("duplicate pin",key))
            if n.get("name").startswith("unconnected-"):
                check(len(n.findall("node"))==1 and "no_connect" in t.get("pintype"),key)
                nodes[key] = "-"
            else:
                nodes[key] = n.get("name").removeprefix("/")
    check(nodes == {(r,k):net for r,p in parts.items() for k,net in enumerate(p["nets"],1)},
          "pin, net or disconnection mismatch")
    print(len(nodes),"schematic pins,",len(components),"components and wire lands")
    return nodes


def pcb(board, write=False):
    import pcbnew as k
    b = k.LoadBoard(str(board))
    check(b.GetCopperLayerCount()==4 and len(b.Zones())==4 and
          all(z.IsFilled() for z in b.Zones()), "missing layer or zone fill")
    refs = {f.GetReference():f for f in b.GetFootprints()}
    check(set(refs)==set(parts)|{"H1","H2","H3","H4"} and len(list(b.GetFootprints()))==88,"inventory")
    domains = {}
    inventory = [["ref","value","candidate_mpn","footprint","x_mm","y_mm","rotation_deg","status"]]
    for r in sorted(parts,key=lambda s:(s[0],int(s[1:]))):
        p,f = parts[r],refs[r]
        q = f.GetPosition()
        check((q.x,q.y)==(round(p["x"]*1e6),round(p["y"]*1e6)) and
              f.GetOrientationDegrees()==p["angle"] and f.GetLayer()==k.F_Cu,r+" location")
        check((f.GetValue(),f.GetFPIDAsString(),f.GetFieldText("MPN"))==(p["value"],p["fp"],p["mpn"]),r)
        inventory.append([r,p["value"],p["mpn"],p["fp"],p["x"],p["y"],p["angle"],
                          "land only" if r[0]=="J" else "review only"])
        check(f.GetPadCount()==len(p["nets"]),r+" pad count")
        for pad in f.Pads():
            n = int(pad.GetNumber())
            name = p["nets"][n-1]
            net = pad.GetNetname()
            check(net=="/"+name if name!="-" else net.startswith("unconnected-("+r+"-"), (r,n))
            secondary = n<=8 if r=="U7" else p["x"]<94
            check(domains.setdefault(net,secondary)==secondary, ("cross-domain net",net))
            if r=="U7":
                x = 94+(-1 if n<=8 else 1)*8.1875
                y = 45+(n-4.5 if n<=8 else 12.5-n)*1.27
                check(tuple(pad.GetPosition())==(round(x*1e6),round(y*1e6)) and
                      tuple(pad.GetSize())==(1875000,600000),(r,n))
    # Check the full X projection of pads, tracks, vias and zone outlines.
    # Domain membership comes from the end points, independent of the .dru.
    left,right = 0,180000000
    for item in [*b.Zones(),*b.GetTracks(),*(p for r in parts for p in refs[r].Pads())]:
        box = item.GetBoundingBox()
        if domains[item.GetNetname()]:
            left = max(left,box.GetRight())
        else:
            right = min(right,box.GetX())
    check(right-left>=12000000,(left,right))
    print("Copper domain projection gap, mm",round((right-left)*1e-6,4))
    path = DATA/"inventory.csv"
    if write:
        with path.open("w",newline="") as stream:
            csv.writer(stream,lineterminator="\n").writerows(inventory)
    with path.open(newline="") as stream:
        check(list(csv.reader(stream))==[list(map(str,row)) for row in inventory],"stale inventory")


def logic(pins):
    # Combinational evaluation on actual net names, with a persisted dual
    # latch. This assumes valid rails and settled inputs at the clock edge.
    inputs = ["UNDER_A","UNDER_B","S_GOOD","LOOP_OK","P_RAIL","EXT_OK","STOP_OK"]
    def step(health, arm, last, q):
        s = dict(zip(inputs,health))
        s.update(P_5V=1, ARM_IN=arm)
        def read(u,n):
            return s[pins["U"+str(u),n]]
        def output(u,n,y):
            s[pins["U"+str(u),n]]=y
        for i in range(4):
            output(7,14-i,read(7,i+3) and read(7,10))
        output(8,6,all(read(8,n) for n in [1,2,4,5]))
        output(8,8,all(read(8,n) for n in [9,10,12,13]))
        output(13,4,read(13,2))
        next_q=[]
        for state,(clr,d,clk,pre,y) in zip(q,[(1,2,3,4,5),(13,12,11,10,9)]):
            check(read(9,pre),"preset")
            bit = read(9,clr) and (read(9,d) if read(9,clk) and not last else state)
            output(9,y,bit)
            next_q.append(bit)
        for u in (10,11):
            output(u,4,read(u,1) and read(u,2))
            ref = "R"+str(u+14)
            s[pins[ref,2]]=s[pins[ref,1]]
        return tuple(next_q),(s[pins["J8",1]],s[pins["J10",1]])
    healthy = [1]*7
    for v in product([0,1],repeat=11):
        health,arm,last,q = v[:7],v[7],v[8],v[9:]
        expected = tuple(bool(all(health) and (bit or (arm and not last))) for bit in q)
        check(step(health,arm,last,q)==(expected,expected),v)
    for i in range(7):
        bad = healthy.copy()
        bad[i]=0
        last, q = 0,(0,0)
        for h,a,want in [(healthy,0,0),(healthy,1,1),(bad,1,0),(healthy,1,0),(healthy,0,0),(healthy,1,1)]:
            q,out = step(h,a,last,q)
            check(out==(want,want),inputs[i])
            last=a
    for r,wire in zip([28,29,30],["STOP_OK","EXT_OK","ARM_IN"]):
        check(parts["R"+str(r)]["nets"]==[wire,"P_RET"],wire)
    print("2048 logic states and seven trip / held-arm / re-arm sequences")


def margins():
    check(parts["U9"]["mpn"]=="SN74AHC74DR" and parts["U7"]["mpn"]=="ISO7840FDWWR","rail or fail-state substitution")
    check(all(parts[f"R{i}"]["value"]=="43k" for i in [*range(1,7),*range(8,14)]) and
          all(parts[f"R{i}"]["value"]=="2k" for i in (7,14)), "divider values")
    check(parts["R18"]["mpn"]=="CRCW0805100RFKEAHP" and parts["R19"]["value"]=="680","pilot BOM")
    trip=[]
    for a,b,c,d,e in product([-1,1],repeat=5):
        top = 258000*(1+a*(.001+25e-6*60))
        bottom = 2000*(1+b*(.001+25e-6*60))
        ref = 2.5*(1+c*(.002+20e-6*60))
        trip.append((ref+d*.007)*(1+top/bottom)+e*10e-9*top)
    print("Divider screening interval V",min(trip),max(trip))
    check(min(trip)>317.93 and max(trip)<329,"trip allocation")
    check(5.25**2/99<.5 and 4.75*673.2/(673.2+101)>3.33,"pilot")
    print("Pilot short W / RC to 1.50 V at 1 nF, us",5.25**2/99,.6868*log(5.25/1.5))
    def margin(z,delta):
        r=4.7*1.01+z
        return (3.8-r*30e-6)/(1+r*(3/990+1/9900))-.7*5.25-delta
    check(0<margin(0,0)<.1 and margin(5,.1)<0,"J4 sensitivity")
    print("J4 modeled high margin V, local / impaired harness",margin(0,0),margin(5,.1))


def table(name,keys):
    out={}
    with (DATA/(name+".csv")).open(newline="") as f:
        for r in csv.DictReader(f):
            row = {k:v if k=="mode" and name=="cable" else float(v) for k,v in r.items()}
            check(all(isinstance(x,str) or isfinite(x) for x in row.values()),name)
            key = tuple(row[k] for k in keys.split())
            check(key not in out,key)
            out[key]=row
    return out


def evidence():
    c = table("cable","ohm bank_nF mode phase_deg threshold_V loop_nF actuator_us step_ns")
    for ohm,bank in product((34,300,375),(4180,4620)):
        pcases=[("pilot",x,n,2) for x,n in product(range(0,360,45),(.22,1))]
        pcases.extend([("pilot",90,1,.5),("pilot_drive_stuck",90,1,2)])
        for m,x,n,s in pcases:
            r=c.pop((ohm,bank,m,x,0,n,1,s))
            check(0<r["event_us"]<r["trip_us"]<r["stop_us"] and
                  abs(r["elapsed_us"]-r["stop_us"]+r["event_us"])<1e-5 and
                  1<r["elapsed_us"]<1.9 and r["reenable"]==0 and
                  0<r["choke_A"]<4 and 0<r["peak_V"]<340,m)
            check(r["late_drive_V"]==0 if m=="pilot" else r["late_drive_V"]>400,m)
        for m,s in [("ovp",2)]+([("ovp",1),("no_stop",2)] if ohm==375 else []):
            r=c.pop((ohm,bank,m,0,329,0,2,s))
            if ohm==34:
                check(r["stop_us"]==r["trip_us"]==-1 and 250<r["peak_V"]<329,m)
                continue
            check(0<r["trip_us"]<r["stop_us"] and 2<r["stop_us"]-r["trip_us"]<2.25 and
                  r["reenable"]==0 and 0<r["choke_A"]<4,m)
            if m=="no_stop":
                check(r["peak_V"]>340 and r["late_drive_V"]>400,"missing failure control")
            else:
                check(329<=r["peak_V"]<340 and r["late_drive_V"]==0,m)
    check(not c,"unexpected cable case")
    e=table("energy","mode initial_ohm step_ohm return_cycles")
    for mode in range(3):
        total=single=aligned=rapid=unstable=0
        for a,b in product((34,300,375),repeat=2):
            for dwell in ([-1] if a==b else [-1,1,2,4,8,16,32,64]):
                r=e.pop((mode,a,b,dwell))
                check(r["cases"]==64 and 0<=r["aligned_fail"]<=r["any_fail"]<=64 and
                      0<r["initial_min_W"]<=r["initial_max_W"]<=300 and
                      0<r["cycle_W"]<=r["rolling_W"]+.0001 and 0<r["peak_V"]<340 and
                      0<r["choke_A"]<4 and r["head_A"]>0, r)
                check((r["any_fail"]>0)==(r["head_A"]>3 or r["rolling_W"]>300),r)
                if a==b:
                    check(not r["any_fail"],"fixed load")
                elif dwell<0:
                    single += r["any_fail"]
                    aligned += r["aligned_fail"]
                else:
                    rapid += r["any_fail"]
                total += r["cases"]
                unstable += r["resolution_disagreements"]
        print("Mode",mode,"cases / aligned single / rolling-inclusive single / rapid / unstable",
              total,aligned,single,rapid,unstable)
        check(total==3264 and (aligned,single,rapid)==[(320,336,2416),(0,0,338),(0,0,0)][mode],mode)
        check(mode==1 or unstable==0,mode)
    check(not e,"unexpected energy case")
    print("118 cable cases including 8 failed-actuation controls. ENGINEERING HOLD")


def cad(write):
    with TemporaryDirectory() as path:
        tmp=Path(path)
        copytree(CAD,tmp/"hardware")
        src=tmp/"hardware"/PROJ
        sch=src.with_suffix(".kicad_sch")
        board=src.with_suffix(".kicad_pcb")
        cli("sch","erc","--exit-code-violations","-o",tmp/"erc.rpt",sch)
        cli("sch","export","netlist","--format","kicadxml","-o",tmp/"net.xml",sch)
        pins=netlist(tmp/"net.xml")
        logic(pins)
        drc=["pcb","drc","--refill-zones","--all-track-errors","--schematic-parity",
             "--exit-code-violations","-o",tmp/"drc.rpt",board]
        cli(*drc)
        pcb(board,write)
        # Demand a wider separation in a disposable copy. The same board
        # must fail on that named rule, rather than an unrelated DRC error.
        rule=src.with_suffix(".kicad_dru")
        rule.write_text(rule.read_text().replace("min 10mm","min 16mm"))
        cli(*drc,fail=True)
        check("G1 primary to secondary" in (tmp/"drc.rpt").read_text(encoding="utf8"),"isolation rule inactive")
        print("ERC, DRC, parity and forced spacing violation checked")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--inventory"],["--results"]):
        sys.exit("usage: verify.py [--inventory | --results]")
    if "--results" not in sys.argv:
        cad("--inventory" in sys.argv)
    margins()
    evidence()
