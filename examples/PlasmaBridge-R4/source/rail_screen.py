"""Compare T361 divider options offline against the archived S4 design equations."""
from itertools import product
import json
from parts import ROOT, require, rows, save


def compare(out):
    coil=json.loads((ROOT/'magnetics/planars.json').read_text())['T361']
    primary,secondary,aux=[abs(coil[k]['signed_turns']) for k in 'PSA']
    require((primary,secondary,aux)==(18,3,4),'T361 turns changed')
    result=[]
    # The S4 study paired the two resistor errors in opposite directions, and
    # tied current-sense error to the upper resistor. Sweep each independently.
    for volt,induct,cs,vs,diode,limit,hi,lo,sense in product(
            (115,125),(270,330),(.720,.784),(4.02,4.10),(.35,.85),
            (78,94),(-1,1),(-1,1),(-1,1)):
        upper=68*(1+hi*.01)
        ip=cs/(.43*(1+sense*.01))
        row=dict(input_V=volt,L_uH=induct,CS_V=cs,VS_V=vs,diode_V=diode,limit_kHz=limit,
                 high_sign=hi,low_sign=lo,sense_sign=sense)
        for label,res,tol in (('default',21.9,.01),('quote',22,.001)):
            lower=res*(1+lo*tol)
            reflected=vs*(1+upper/lower)
            vo=reflected*secondary/aux-diode
            demag=induct*ip/(reflected*primary/aux)
            freq=min(limit,1000/(induct*ip/volt+demag+1))
            row[label+'_V']=round(vo,6)
            row[label+'_power_proxy_W']=round(.5*induct*ip**2*.8*freq/1000,6)
        row['start_uA']=round((volt*aux/primary-.325)/upper*1000,6)
        result.append(row)
    coupled=[r for r in result if r['high_sign']==r['sense_sign']==-r['low_sign']]
    require(len(coupled)==128 and len(result)==512, 'Corner matrix size')
    old=ROOT.parent/'PA300ONE-S4/simulation/aux-corners.csv'
    if old.exists():
        ref=[r for r in rows(old) if r['ref']=='T361']
        require(len(ref)==128 and all(abs(a[k]-float(b[col]))<=1e-6 for a,b in zip(coupled,ref)
                for k,col in [('default_V','cv_screen_V'),('default_power_proxy_W','power_proxy_W'),
                              ('start_uA','start_VS_uA')]),'S4 benchmark mismatch')
    def bounds(k):
        return [f(a[k] for a in result) for f in (min,max)]
    def nominal(res):
        return round(4.06*(1+68/res)*secondary/aux-.5,6)
    require([round(v,5) for v in bounds('default_V')]==[11.34126,12.46583],
            'Control range differs from S4')
    save(out/'R367-corners.csv',result)
    return dict(combinations=len(result),inherited_subset=len(coupled),default_V=bounds('default_V'),
                candidate_V=bounds('quote_V'),nominal_default_V=nominal(21.9),nominal_candidate_V=nominal(22),
                startup_proxy_uA=bounds('start_uA'),candidate_proxy_W=bounds('quote_power_proxy_W'),
                outside_old_voltage_range=sum(not min0<=r['quote_V']<=max0
                    for min0,max0 in [bounds('default_V')] for r in result))
