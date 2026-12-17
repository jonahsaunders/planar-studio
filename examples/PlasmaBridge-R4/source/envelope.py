"""Vector replay of the inherited S4 averaged handoff. NumPy only. No hardware interface."""
import csv,json,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
root=P.parent if P.name=='source' else P.parent/'PlasmaBridge-R4'
basis=root.parent/'PA300ONE-S4/simulation'
data=[]
for n in ('transfer.csv','transfer-low.csv'):
    with (basis/n).open(encoding='utf-8-sig') as f:data+=list(csv.DictReader(f))
assert len(data)==648
def col(k):return np.array([float(r[k]) for r in data])
vin,R,initial,delay,series=[col(k) for k in ['vin','ohm','bank_initial_V','delay_cycles','Lseries_mH']]
res=json.loads((root/'review/checks.json').read_text())['magnetics']
def compare(tag,Lm,DCR,t2_scale):
    n=len(data)
    lf=Lm/1000;lh=series*t2_scale/1000;C=4.4e-6
    A=np.zeros((n,4,4))
    A[:,0]=[-DCR/lf,-1/lf,0,1/lf];A[:,1]=[1/C,-1/(495000*C),-1/C,0]
    A[:,2,1]=1/lh;A[:,2,2]=-(R+.8)/lh
    # Matrix exponential, 8 substeps per control cycle. Validate on stored benchmark.
    A/=130000*8
    I=np.broadcast_to(np.eye(4),(n,4,4));M=I
    for k in range(18,0,-1):M=I+(A@M)/k
    x=np.zeros((n,4));x[:,1]=initial
    power,imax,tail,loop,imax2=[np.zeros(n) for _ in range(5)]
    stopped=np.zeros(n,dtype=bool)
    target=np.minimum(3,np.sqrt(230/R))
    for j in range(520):
        i,b,u,d=x.T
        stopped |= (b>325)|(i>4)|(u>3.2)|(u*u*R>300)|(b<0)
        active=(j>=delay)&~stopped
        error=target*(R+.8)-b
        loop=np.where(active,np.clip(loop+.00005*error,-.5,.5),loop)
        ref=np.clip(target+.025*error+loop,0,3)
        # Controller feed-forward remains the original 0.4 ohm term for all scenarios.
        x[:,3]=np.where(active,np.clip(b+.4*i+85*(ref-i),0,vin*3.5*.87),0)
        cycle=0
        for _ in range(8):
            x=np.einsum('nij,nj->ni',M,x)
            x[:,0]=np.maximum(0,x[:,0])
            cycle+=x[:,2]**2*R/8
            imax=np.maximum(imax,x[:,0])
            imax2+=x[:,0]**2/(520*8)
        power=np.maximum(cycle,power)
        if j>=455:tail+=cycle/65
    if tag=='R2 replay':
        assert (stopped==np.array([r['trip']!='none' for r in data])).all()
        for a,k in [(imax,'peak_filter_A'),(power,'peak_period_W'),(tail,'final_mean_W')]:
            assert max(abs(a-col(k)))<=.000501,k
    for group,s in [('high',slice(0,324)),('low',slice(324,648))]:
        yield dict(scenario=tag,bank=group,cases=324,L1_mH=Lm,L1_ohms=round(DCR,6),T2_scale=round(t2_scale,6),
                   trips=int(stopped[s].sum()),cycles_over_300W_cases=int(sum(power[s]>300)),
                   max_cycle_W=round(float(power[s].max()),2),max_filter_A=round(float(imax[s].max()),4),
                   peak_case_mean_filter_copper_W=round(float(imax2[s].max()*DCR),3),
                   settled_5pct_no_trip=int(sum((abs(tail[s]-230)<11.5)&~stopped[s])))
v=res['L1'];p=res['T2'];l=v['L_mH'];r=v['Rdc_20_ohm'];t=p['primary_estimate_uH']/3.2
rows=[]
for case in [('R2 replay',2.2,.4,1),('R3 planar',2.304,.489137,t),('R4 hand',l,r,t),('R4 Renco',2.2,.27,t),('R4 hand low L',.90*l,r,t),('R4 Renco low L',.90*2.2,.27,t),('R4 hand hot',l,r*(1+.00393*80),t),('R4 Renco hot',2.2,.27*(1+.00393*80),t)]:
    rows+=list(compare(*case))
with (root/'review/transfer-screen.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
for v in rows:print(v['scenario'],v['bank'],v['trips'],v['cycles_over_300W_cases'],v['max_cycle_W'],v['settled_5pct_no_trip'])
