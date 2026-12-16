"""Verify T2 on the saved board rather than trusting the value string assigned to its symbol."""
import math,json,collections,csv
from pathlib import Path
import pcbnew as pcb
OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
b=pcb.LoadBoard(str(ROOT/'PA300ONE_S6.kicad_pcb'))
f=b.FindFootprintByReference('T2')
def point(v):return tuple(round(x,6) for x in pcb.ToMM(v))
origin=point(f.GetPosition())
graph=collections.defaultdict(list)
edges=[]
for i in f.GraphicalItems():
    if i.GetLayer()!=pcb.F_Cu:continue
    a,bp=point(i.GetStart()),point(i.GetEnd())
    assert pcb.ToMM(i.GetWidth())==2.7
    edges.append((a,bp))
    graph[a].append(bp);graph[bp].append(a)
a,stop=[point(f.FindPadByNumber(str(i)).GetPosition()) for i in (1,2)]
assert not any(n.GetNetname() in ('/HV_OUT','/SPARK') for n in f.Pads())
assert all(len(v)==(1 if k in (a,stop) else 2) for k,v in graph.items())
path=[a]
while path[-1]!=stop:
    nextpoint,=[p for p in graph[path[-1]] if p not in path]
    path.append(nextpoint)
assert len(path)==len(edges)+1
def angle(q):return math.atan2(q[1]-origin[1],q[0]-origin[0])
turn=sum(math.remainder(angle(v)-angle(u),math.tau) for u,v in zip(path,path[1:]))/math.tau
assert math.isclose(abs(turn),4)
length=sum(math.dist(*pair) for pair in edges)
with (OUT/'primary.csv').open('w',newline='') as g:
    w=csv.writer(g,lineterminator='\n');w.writerow(['Order','X mm','Y mm'])
    for i,(x,y) in enumerate(path):w.writerow([i,x,round(370-y,5)])
area=538e-6
np=4
ns=196
lp=3.2e-6
nom=json.loads((ROOT.parent/'PA300ONE-S4'/'simulation/pulse.json').read_text())
dc=lp*ns/np*3/(np*area)
# Conservative same-polarity superposition, outside model assumptions for the idle shot.
summary=dict(printed_turns=round(abs(turn)),primary_centerline_mm=round(length,2),
    estimated_20C_DC_milliohm=round(1.724e-8*length/(2.7e-3*70e-6),2),
    T1_ideal_bipolar_peak_T=round(125/(4*130000*4*area),5),
    T2_assumed_secondary_turns=ns,required_AL_nH=round(lp*1e9/np**2,2),
    T2_assumed_secondary_mH=round(lp*(ns/np)**2*1000,5),
    T2_DC_bias_T_at_3A=round(dc,4),worst_unbiased_open_pulse_T=nom['max_flux_excursion_T'],
    additive_bias_screen_T=round(dc+nom['max_flux_excursion_T'],4),
    required_secondary_window_mm2_at_3A_4A_per_mm2_35pct_fill=round(ns*3/4/.35,2),
    status='HOLD. AL, winding fit, leakage, insulation and DC bias require magnetic design and measurement.')
print(summary)
(OUT/'screen.json').write_text(json.dumps(summary,indent=2)+'\n')
