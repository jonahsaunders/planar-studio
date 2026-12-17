"""Magnetic and auxiliary circuit sensitivity. No measured waveform or insulation qualification."""
from itertools import product
import json
import math
import numpy as np
from parts import ROOT,require,rows,save
from protect_board import OUT
from damped_study import verify,INPUT,Solver,DESIGN,replace,compact
from guard_logic import rail

# Primary inductance comparison bounds from magnetics/README.md, not acceptance tolerances.
CORES={'T1':(4,14,0,98.40,131.2,164.,'none'),
       'T2':(4,None,0,2.876,3.18,3.543,'S175'),
       'T321':(16,1,4,262.85,298.95,338.18,'S100'),
       'T341':(16,3,4,262.85,298.95,338.18,'S100'),
       'T361':(18,3,4,267.48,302.2,340.61,'S130')}


def trial(out,work):
    plan=json.loads((ROOT/'magnetics/planars.json').read_text())
    parts=rows(OUT/'R4P-partfinder-HOLD.csv')
    mpn={ref:r['MPN'] for r in parts for ref in r['Reference'].split(',')}
    spacers={r['ID']:r for r in rows(ROOT/'magnetics/separators.csv')}
    require(mpn['L1']=='RL-1256-6-2200','Choke changed')
    evidence=[]
    for ref,(p,s,a,lo,nom,hi,id_) in CORES.items():
        block=plan.get(ref,{})
        if a:
            require([abs(block[t]['signed_turns']) for t in 'PSA']==[p,s,a],'Planar drift')
        if id_!='none':
            require(ref in spacers[id_]['Ref'].split(),'Spacer drift')
        evidence.append(dict(ref=ref,core=mpn[ref],halves=2,separator=id_,primary=p,
               secondary=s or 'external and unspecified',auxiliary=a or 'none',
               primary_min_uH=lo,primary_nom_uH=nom,primary_max_uH=hi,
               AL_nom_nH_turn2=round(nom*1000/p**2,3),ratio_s_p=round(s/p,6) if s else '',
               primary_R20_ohm=block.get('P',{}).get('copper_20C_ohm',''),
               CAD_barrier_mm=block.get('nominal_clearance_mm',{}).get('barrier',''),
               required='Signed insulation build, termination, polarity, impulse, leakage and partial discharge review'
               if ref=='T2' else 'Polarity, gap under load, leakage, interwinding C, core and winding losses, insulation',
               lot='',measured_L_uH='',measured_leakage_uH='',report='',reviewer='',status='HOLD'))
    save(out/'windings.csv',evidence)
    engine=Solver(work)
    # Conditional forward path at zero series drop. The open board cannot deliver these loads.
    records=[]
    for c in [DESIGN,replace(DESIGN,name='off',mode='off')]:
        result=engine.run(c,128,INPUT)
        record=compact(c,result,128)
        r=next(r for r in rows(ROOT/'R4D/review/transfer-summary.csv') if r['scenario']==c.name)
        require(all(abs(float(r[k])-v)<.00001 for k,v in record.items() if k!='scenario'),'Upstream replay')
        records.append(record)
    save(out/'closed-path-control.csv',records)
    stress=[]
    for row in rows(OUT/'redundancy.csv')+[records[0]]:
        i=float(row['L1_A'])
        stress.append(dict(scenario=row['scenario'],delay_us=row.get('break_us','closed'),
              peak_A=i,DC_5p7A_difference=round(5.7-i,5),DCR_peak_proxy_W=round(.27*i*i,5),
              max_L_energy_mJ=round(2.42*i*i/2,6),status='No AC or thermal credit'))
    save(out/'L1-stress.csv',stress)
    resonance=[]
    for l,harmonic in product([1.98,2.2,2.42],[1,2,3,5,7,9]):
        f=130000*harmonic
        resonance.append(dict(inductance_mH=l,harmonic=harmonic,frequency_Hz=f,
              resonant_parallel_pF=round(1e15/(l*(2*math.pi*f)**2),5),
              reactance_ohm=round(2*math.pi*f*l*.001,3),measured_impedance='',measured_phase='',
              measured_loss='',fixture_id='',calibration='',status='Unknown actual parasitics'))
    save(out/'L1-impedance.csv',resonance)
    rail(out)
    detailed=[]
    summary=[]
    networks={'T321':(68,14.7,.001,.001,5.2),'T341':(68,16.5,.01,.01,15),'T361':(68,22,.01,.001,12)}
    require(mpn['R326']==mpn['R366']=='RT0805BRD0768KL' and mpn['R367']=='RT0805BRD0722KL','Divider drift')
    for ref,(top,bot,up,low,target) in [*networks.items(),('T361',(68,22,.001,.001,12))]:
        rev='R4D' if ref=='T361' and up==.01 else 'R4P'
        pri,sec,aux,lmin,nom,lmax,_=CORES[ref]
        for vi,vs,vf,hi,lo,ip_sign,ind,f in product((115,125),(4.02,4.10),(.35,.85),
                  (-1,1),(-1,1),(-1,1),(lmin,lmax),(78,94)):
            rt=top*(1+hi*up)
            rb=bot*(1+lo*low)
            # Ideal discontinuous cycle energy at correlated low/high current endpoints.
            ip=(.72 if ip_sign<0 else .784)/(.43*(1-.01*ip_sign))
            vr=vs*(1+rt/rb)
            v=vr*sec/aux-vf
            freq=min(f,1000/(ind*ip/vi+ind*ip/(vr*pri/aux)+1))
            detailed.append(dict(revision=rev,ref=ref,vin=vi,vs=vs,vf=vf,top_k=rt,bottom_k=rb,peak_A=round(ip,6),
                inductance_uH=ind,limit_kHz=f,frequency_kHz=round(freq,5),proxy_V=round(v,6),
                power_proxy_W=round(.5*ind*ip*ip*.8*freq/1000,5),error_pct=round(100*(v/target-1),4)))
        group=[r for r in detailed if r['ref']==ref and r['revision']==rev]
        summary.append(dict(revision=rev,ref=ref,rows=len(group),target_V=target,low_V=min(r['proxy_V'] for r in group),
            high_V=max(r['proxy_V'] for r in group),min_power_proxy_W=min(r['power_proxy_W'] for r in group),
            outside_target_5pct=sum(abs(r['error_pct'])>5 for r in group),
            Lmin_outside_270_330=lmin<270,Lmax_outside_270_330=lmax>330,status='Sensitivity only'))
    save(out/'rails.csv',summary)
    save(out/'rails-corners.csv',detailed)
    print(summary)


if __name__=='__main__':
    verify(trial,OUT)
