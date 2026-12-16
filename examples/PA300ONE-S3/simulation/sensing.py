"""Victim coupling and trigger qualification screens. Neither model proves safe insulation."""
from sweep import *
def sense(lib,cross=0.01,bus=230,extra=220,polarity=1):
    netlist=net(bus=bus,step=2)
    # Victim input parasitic coupling is a stress injection, not an extraction.
    start=bus/130
    new=f"""
Vrail rail5 0 5
Rdiv bank sense 258k
Rbottom sense 0 2k
Cv sense 0 {22+extra}p ic={start}
Bx stray 0 V={polarity}*(V(hot)-{bus})
Cx stray sense {cross}p ic={-start}
Dlo 0 sense sch ic={-start}
Dhi sense rail5 sch ic={start-5}
.model sch D(IS=100n N=1.2 RS=6 Cjo=0)
.ic v(sense)={start} v(rail5)=5 v(stray)=0
"""
    t,m=lib.run(netlist.replace('.tran',new+'.tran'),'time v(sense)')
    return dict(pF=cross,bus_V=bus,extra_pF=extra,polarity=polarity,max_V=round(float(m.max()),5),min_V=round(float(m.min()),5),
                crosses_trip=int(m.max()>=2.5),outside_rails=int(m.min()<0 or m.max()>5))
def gate(lib,v,cap,r,req):
    # Input to high-pass is already level-shifted. Downstream Schmitt thresholds are a screening allocation.
    nt=f"""RC edge transfer
Vcmd raw 0 PULSE(0 {v} 1u 5n 5n {req}u 500u)
R206 raw lead {1000*r}
C204 lead inp {cap}n
R207 inp 0 {10000*r}
D203 0 inp reset
.model reset D(Is=100n N=1.15 Rs=3 Cjo=10p)
.tran 10n 145u
.end
"""
    t,m=lib.run(nt,'time v(inp)')
    first=t[np.flatnonzero(m>=3.1)[0]]
    widths=[]
    for threshold in (1.1,1.9):
        drop=np.flatnonzero((t>first)&(m<=threshold))
        widths.append(round(float((t[drop[0]]-first)*1e6),3))
    return dict(v=v,nF=cap,r_scale=r,request_us=req,long_us=widths[0],short_us=widths[1],peak=float(m.max()),negative=float(m.min()))
def main():
    e=Engine()
    inputs=[sense(e,*p) for p in itertools.product((.001,.005,.01,.05,.1,.5,1),(230,300,320),(0,220),(-1,1))]
    save('sense.csv',inputs)
    gates=[gate(e,*p) for p in itertools.product((4.85,5.1,5.35),(.95,1,1.05),(.99,1.01),(.5,5,50,110))]
    save('edge.csv',gates)
    # Lower-bound input filter time only. Step 300 V to 340 V at the bank.
    tc=(2000*258000/260000)*242e-12
    long=[r for r in gates if r['request_us']>=50]
    result=dict(transient_cases=len(inputs),edge_cases=len(gates),
        crossings={str(c):sum(r['crosses_trip'] for r in inputs if r['extra_pF']==c) for c in (0,220)},
        outside_rails_with_filter=sum(r['outside_rails'] for r in inputs if r['extra_pF']==220),
        filter_time_constant_us=tc*1e6,ideal_trip_delay_300_to_340_us=tc*math.log(40/15)*1e6,
        shortest_edge_us=min(r['short_us'] for r in long),longest_edge_us=max(r['long_us'] for r in long))
    print(result)
    (OUT/'sense.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
