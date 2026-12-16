"""Static DCM screens for the three actual S4 turn ratios. No hardware I/O.
TI UCC28704 SLUSCA8A, sections 6-7. Inputs are assumptions, not a vendor model.
Each row pairs a resistor error direction with the opposite error in Rbottom.
"""
from pathlib import Path
import json,itertools,csv,math
out=Path(__file__).resolve().parent
coil=json.loads((out.parent/'magnetics/planars.json').read_text())
with (out.parent/'review/population.csv').open(encoding='utf-8-sig') as f:
    bom={q['Reference']:q['Value'] for q in csv.DictReader(f)}
cases=[];summary={}
for k,net,target in [(321,'VHOT',5.1),(341,'BIAS',15),(361,'P_12V',12)]:
    name='T'+str(k);w=coil[name]
    np,ns,na=[abs(w[role]['signed_turns']) for role in 'PSA']
    lower=float(bom['R'+str(k+6)].replace('k','.'))
    assert bom['R'+str(k+5)]=='68k' and bom['R'+str(k+3)]=='0R43 1W'
    def sample(vin,L,cs,vs,vf,f,err):
        rs=.43*(1+err);rhi=68*(1+err);rlo=lower*(1-err)
        ip=cs/rs
        va=vs*(1+rhi/rlo)
        vo=va*ns/na-vf
        vref=va*np/na
        ton=L*ip/vin;tdemag=L*ip/vref
        freq=min(f,1000/(ton+tdemag+1))
        p=.5*L*ip*ip*.8*freq/1000
        istart=(vin*na/np-.325)/rhi*1000
        iprms=ip*math.sqrt(ton*freq/3000)
        isrms=ip*np/ns*math.sqrt(tdemag*freq/3000)
        copper=iprms**2*w['P']['copper_20C_ohm']+isrms**2*w['S']['copper_20C_ohm']
        return dict(ref=name,rail=net,Vin=vin,primary_uH=L,CS_V=cs,VS_V=vs,Vf_V=vf,limit_kHz=f,error=err,
                    cv_screen_V=vo,start_VS_uA=istart,peak_A=ip,active_us=ton+tdemag,power_proxy_W=p,
                    flux_swing_T=L*ip/(np*217),rectifier_peak_A=ip*np/ns,allocation_A=20/target,
                    drain_ideal_V=vin+vref,diode_reverse_ideal_V=vo+vin*ns/np,pri_RMS_A=iprms,
                    sec_RMS_A=isrms,DC_copper_floor_W=copper,Rsense_W=rs*iprms**2)
    grid=[sample(*x) for x in itertools.product((115,125),(270,330),(.720,.784),(4.02,4.10),(.35,.85),(78,94),(-.01,.01))]
    cases.extend(grid)
    nominal=sample(120,300,.750,4.06,.5,85,0)
    summary[name]={'nominal_V':round(nominal['cv_screen_V'],4),'rail':net,'cases':len(grid),
        'under_20W_proxy':sum(x['power_proxy_W']<20 for x in grid),
        'below_run_threshold':sum(x['start_VS_uA']<265 for x in grid),
        'range':{q:[round(fun(r[q] for r in grid),5) for fun in (min,max)] for q in list(nominal)[9:]}}
assert len(cases)==384
with (out/'aux-corners.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=cases[0],lineterminator='\n');writer.writeheader()
    for r in cases:writer.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in r.items()})
(out/'aux-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for k,v in summary.items():
    print(k,v['nominal_V'],v['under_20W_proxy'],v['range'])
