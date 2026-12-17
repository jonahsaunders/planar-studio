"""Open-branch discharge and bank component stress. No assumed safe time or duty."""
from itertools import product
from math import exp
import numpy as np
from damped_study import OUT,verify
from parts import require,rows,save


def isolated(a,b,n,scale,seconds):
    """Credit only the remaining resistor paths. Start with both capacitors at 325 V."""
    caps=np.array([.22e-6,1e-6])*scale
    direct,remote=[1/990000 if v else 0. for v in (a,b)]
    g=n/220
    conductance=np.array([[direct+g,-g],[-g,remote+g]])
    poles,vectors=np.linalg.eigh(-conductance/np.sqrt(np.outer(caps,caps)))
    x=np.sqrt(caps)*325.
    v=(vectors@(np.exp(np.minimum(0,poles)*seconds)*(vectors.T@x)))/np.sqrt(caps)
    require(min(v)>-1e-6 and max(v)<325.000001,'Passive voltage')
    return float(v[0]),float(v[1]),float((caps*v*v).sum()*500)


def review(out,work):
    records=[]
    for a,b,n,scale in product((1,0),(1,0),(3,2,1,0),(1,1.05)):
        v,u,mj=isolated(a,b,n,scale,1.)
        trapped=(not a and not b) or (n==0 and (not a or not b))
        records.append(dict(R41_chain=a,R44_chain=b,resistors_intact=n,cap_scale=scale,
                OUT_P_1s_V=round(v,6),BANK_D_1s_V=round(u,6),remaining_at_1s_mJ=round(mj,6),
                floating_in_model=int(trapped),status='HOLD'))
    save(out/'bleeder-faults.csv',records)
    # Failure at *one* of the six bleed resistors or one of three return resistors.
    singles=[r for r in records if (r['R41_chain']+r['R44_chain']+r['resistors_intact'])==4]
    require(all(not r['floating_in_model'] for r in singles),'Single-open discharge path')
    require(abs(isolated(1,1,0,1,1)[1]-325*exp(-1/.99))<1e-7,'Blocked branch time constant')
    cases=rows(OUT/'transfer-summary.csv')
    stress=[]
    for r in cases:
        name=r['scenario']
        if name not in ('R4D','off','one R open','two R open','L1 preloaded off',
                        'both preloaded off','four cycles after detection','D206 open'):
            continue
        n={'one R open':2,'two R open':1}.get(name,3)
        heat=float(r['damping_mJ'])/n
        stress.append(dict(scenario=name,sharing=n,peak_each_W=round(float(r['resistor_peak_W'])/n,5),
                     integrated_each_mJ=round(heat,6),mean_over_4ms_each_W=round(heat/4,5),
                     peak_each_V=r['resistor_peak_V'],average_step_D206_A=r['D206_A'],average_step_D8_A=r['D8_A'],
                     C35_slew_V_us=r['C35_A'],C36_slew_V_us=round(float(r['C36_A'])/.22,4),
                     result='Unqualified pulse and temperature'))
    save(out/'part-stress.csv',stress)
    # A waveform for the actual highest resistor energy case, rather than the
    # case giving the highest load power. Compare it to the end-of-run integrals.
    from damped_study import Solver,DESIGN,INPUT,TRACE
    driver=Solver(work)
    from dataclasses import replace
    from damped_study import compact
    errors=[]
    for direct,damped,title in [(.22,1.,'as specified'),(1.,.22,'transposed'),(1.,1.,'both 1 uF'),(.22,.22,'both 220 nF')]:
        bank=replace(DESIGN,name=title,direct=direct,damped=damped)
        errors.append(compact(bank,driver.run(bank,48),48))
    save(out/'misloads.csv',errors)
    ix=int(next(r for r in rows(OUT/'transfer-extremes.csv') if
              r['scenario']=='R4D' and r['metric']=='damping_mJ')['case'])
    trace=np.zeros((520,len(TRACE)))
    driver.run(DESIGN,128,INPUT[ix-1:ix],trace)
    joules=trace[:,TRACE.index('damping_mJ')]/3.
    require(abs(joules[-1]-stress[0]['integrated_each_mJ'])<1e-5,'Heat trace mismatch')
    save(out/'damping-trace.csv',[dict(case=ix,cycle=j+1,time_us=round(t,6),
         energy_each_mJ=round(e,8),cycle_mean_each_W=round(130*(e-prev),6))
         for j,(t,e,prev) in enumerate(zip(trace[:,1],joules,np.r_[0,joules[:-1]]))])
    print(len(records),'discharge scenarios and',len(stress),'pulse cases. HOLD.')


if __name__=='__main__':
    verify(review)
