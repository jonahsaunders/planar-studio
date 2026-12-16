"""Off-nominal pulse sweeps. Deliberately retain stress points outside target."""
from sweep import *
def main():
    e=Engine()
    rows=[]
    for delay in np.arange(.1,8.1,.1):
        for c in (30,100,300):
            r,_=run(e,step=3,v=125,ton=round(delay,4),c=c)
            rows.append(dict(ton_us=round(delay,3),c_pF=c,**r))
    save('interrupt.csv',rows)
    rng=np.random.default_rng(14624)
    p=[]
    for j in range(400):
        # Deliberate robustness probes. Uniform independent draws are not manufacturing distributions.
        qs=['v','lp','k','c','cap','rd','bus','leak','inter','rs','ton']
        lower=[115,2.4,.80,15,3.135,.16,100,25,3,.35,5]
        upper=[125,4.0,.98,500,3.465,.5,310,180,50,3,15]
        cfg=dict(zip(qs,rng.uniform(lower,upper).round(5)))
        r,_=run(e,step=4,**cfg)
        p.append(dict(**cfg,**r))
    save('sensitivity.csv',p)
    worst=max(rows,key=lambda x:x['vds_V'])
    fine=[]
    for step in [3,1,.5,.25]:
        r,_=run(e,step=step,v=125,c=worst['c_pF'],ton=worst['ton_us'])
        fine.append(r['vds_V'])
    comparison=[]
    for enabled in [False,True]:
        for pkg in [2,5,10]:
            for ls in [5,12,25]:
                r,_=run(e,v=125,c=300,ton=.70,step=.5,pkg=pkg,snL=ls,snub=enabled)
                comparison.append(dict(snubber=enabled,package_nH=pkg,snubber_nH=ls,**r))
    save('clamp.csv',comparison)
    result=dict(cutoff_cases=len(rows),over_650V=sum(a['vds_V']>650 for a in rows),
                over_520V=sum(a['vds_V']>520 for a in rows),worst=worst,worst_vds_3_1_half_quarter_ns=fine,
                robustness_cases=len(p),below_6kV=sum(a['peak_V']<6000 for a in p),above_10kV=sum(a['peak_V']>10000 for a in p),
                minimum_V=min(a['peak_V'] for a in p),maximum_V=max(a['peak_V'] for a in p),max_switch_A=max(a['switch_A'] for a in p))
    (OUT/'stress.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':main()
