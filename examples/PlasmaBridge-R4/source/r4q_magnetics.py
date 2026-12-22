"""Check auxiliary tolerance feasibility against the R4Q BOM. No sample qualification."""
import json
import math
from itertools import product
from damped_study import verify
from parts import rows,require,save,ROOT
from r4q_board import OUT
from protect_magnetics import CORES


def gap(turns,al_nh,micron):
    air=micron*1e-6/(4e-7*math.pi)*(1/225e-6+1/217.62e-6)
    return 1e6*turns**2/(1e9/al_nh+air)


def thickness(turns,al_nh,uh):
    return (1e6*turns**2/uh-1e9/al_nh)*(4e-7*math.pi)*1e6/(1/225e-6+1/217.62e-6)


def trial(out,work):
    bom={ref:r['MPN'] for r in rows(OUT/'R4Q-partfinder-HOLD.csv') for ref in r['Reference'].split(',')}
    coils=json.loads((ROOT/'magnetics/planars.json').read_text())
    spacers={r['ID']:r for r in rows(ROOT/'magnetics/separators.csv')}
    require(bom['L1']=='RL-1256-6-2200' and bom['T1']==bom['T2']=='B66297G0000X187','Power components')
    data=[]
    summary=[]
    bounds=[]
    for ref,bottom,tol,target,top_part,low_part in [
        ('T321',14.7,.001,5.2,'RT0805BRD0768KL','RT0805BRD0714K7L'),
        ('T341',16.5,.01,15.,'0805W8F6802T5E','RC0805FR-0716K5L'),
        ('T361',22.,.001,12.,'RT0805BRD0768KL','RT0805BRD0722KL')]:
        n=int(ref[1:])
        require(bom[ref]=='B66291G0000X187' and bom['U'+str(n)]=='UCC28704DBVR-1' and
                bom['R'+str(n+5)]==top_part and bom['R'+str(n+6)]==low_part,'Rail changes')
        pri,sec,aux,lo,mid,hi,spacer=CORES[ref]
        require([abs(coils[ref][k]['signed_turns']) for k in 'PSA']==[pri,sec,aux],'Turns')
        nom=float(spacers[spacer]['Thickness_mm'])*1000
        almin,almax=7300*.75,7300*1.25
        require(abs(gap(pri,7300,nom)-mid)<.02,'Nominal L')
        # Invert both endpoints. Retain the old +/-10% sweep and explicitly
        # mark a smaller comparison as an unconfirmed mechanical requirement.
        lower=thickness(pri,almax,330)
        upper=thickness(pri,almin,270)
        for pct in (10,5,3):
            low=gap(pri,almin,nom*(1+pct/100))
            high=gap(pri,almax,nom*(1-pct/100))
            bounds.append(dict(ref=ref,separator=spacer,nominal_um=nom,spread_pct=pct,
                 min_uH=round(low,4),max_uH=round(high,4),outside=int(low<270 or high>330),
                 ideal_min_um=round(lower,4),ideal_max_um=round(upper,4),
                 admissible_symmetric_pct=round(100*min(upper/nom-1,1-lower/nom),4),
                 status='MODEL ONLY'))
        # Include both signs of the VS pin input current, independently of the
        # two resistor errors. Keep the rectifier uncertainty at 0.35 to 0.85 V.
        for vi,vs,vf,hi_sign,lo_sign,bias,cs,rs,ind,f in product(
             (115,125),(4.02,4.1),(.35,.85),(-1,1),(-1,1),(-.25,.25),
             (.72,.784),(.99,1.01),(lo,hi),(78,94)):
            rt=68*(1+hi_sign*tol)
            rb=bottom*(1+lo_sign*tol)
            reflected=vs*(1+rt/rb)+bias*rt*.001
            v=reflected*sec/aux-vf
            ip=cs/(.43*rs)
            freq=min(f,1000/(ind*ip/vi+ind*ip/(reflected*pri/aux)+1))
            data.append(dict(ref=ref,input_V=vi,reference_V=vs,rectifier_V=vf,top_k=round(rt,5),
                lower_k=round(rb,5),bias_uA=bias,current_sense_V=cs,shunt_scale=rs,
                L_uH=ind,frequency_limit_kHz=f,cv_V=round(v,6),outside=int(abs(v/target-1)>.05),
                cycle_energy_proxy_W=round(.5*ind*ip*ip*.8*freq/1000,5),
                ideal_drain_V=round(vi+reflected*pri/aux,6),rectifier_peak_A=round(ip*pri/sec,6)))
        cases=[r for r in data if r['ref']==ref]
        # A fixed divider ratio would need to satisfy both even for ideal resistors.
        minimum=(target*.95+.85)*aux/(4.02*sec)-1
        maximum=(target*1.05+.35)*aux/(4.10*sec)-1
        summary.append(dict(ref=ref,target_V=target,cases=len(cases),outside=sum(r['outside'] for r in cases),
            low_V=min(r['cv_V'] for r in cases),high_V=max(r['cv_V'] for r in cases),
            ideal_ratio_lower=round(minimum,6),ideal_ratio_upper=round(maximum,6),
            ratio_possible=int(minimum<=maximum),status='HOLD'))
    save(out/'aux-corners.csv',data)
    save(out/'aux-summary.csv',summary)
    save(out/'gap-bounds.csv',bounds)
    print(summary)


if __name__=='__main__':
    verify(trial,OUT)
