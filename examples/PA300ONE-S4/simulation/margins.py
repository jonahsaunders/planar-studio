"""Performance and margin screens. Inputs are study allocations. No hardware control interfaces."""
import math,itertools,csv,json
from pathlib import Path
from sweep import save,OUT
def main():
    # Fractional tolerances are deliberately independent. 85 kHz is a frequency ceiling.
    aux=[]
    for chan,rail,V,n,rbot in [(1,'VHOT',5.1,4,21.5),(2,'BIAS',15,11,21.5),(3,'P_12V',12,9,21.9)]:
        for vin,lp,cs,vs,vf,f,err in itertools.product((115,125),(270,330),(.720,.784),(4.02,4.10),(.35,.85),(78,94),(-.01,.01)):
            rcs=.43*(1+err);ip=cs/rcs
            va=vs*(1+68*(1+err)/(rbot*(1-err)))
            out=va*n/12-vf
            active=lp*ip*(1/vin+1/(va*5))
            eff_khz=min(f,1000/(active+1))
            power=.5*lp*ip**2*eff_khz/1000*.8
            aux.append(dict(rail=rail,Vin=vin,primary_uH=lp,CS_V=cs,VS_V=vs,Vf_V=vf,fs_limit_kHz=f,resistor_error=err,
                cv_illustrative_V=round(out,4),startup_VS_uA=round((vin/5-.325)/(68*(1+err))*1000,3),
                peak_A=round(ip,4),demag_plus_on_us=round(active,4),power_bound_W=round(power,4),
                ideal_T_if_Ae40=round(lp*ip/(60*40),4),below_20W=int(power<20),
                ideal_peak_rectifier_A=round(ip*60/n,4),allocation_A=round(20/V,4)))
    save('aux-corners.csv',aux)
    def limits(items,n):
        vals=[r[n] for r in items]
        return [min(vals),max(vals)]
    screen={}
    for n in ('VHOT','BIAS','P_12V'):
        rows=[r for r in aux if r['rail']==n]
        screen[n]=dict(rows=len(rows),power_bound_W=limits(rows,'power_bound_W'),CV_screen_V=limits(rows,'cv_illustrative_V'),
              shortfall_count=sum(r['below_20W'] for r in rows),peak_A=limits(rows,'peak_A'),ideal_T_if_Ae40=limits(rows,'ideal_T_if_Ae40'),
              rectifier_A=limits(rows,'ideal_peak_rectifier_A'),VS_start_uA=limits(rows,'startup_VS_uA'))
    (OUT/'aux-summary.json').write_text(json.dumps(screen,indent=2)+'\n')
    # Reference point: at a measured 300 W useful output. Losses are inverse budgets.
    cases=[]
    for eta,ambient,rth,tau,auxw in itertools.product([.6,.8,.91],[25,50],[.8,2,4],[8,30],[0,15,75]):
        heat=300*(1/eta-1)
        item=dict(assumed_main_efficiency=eta,ambient_C=ambient,lumped_K_W=rth,time_constant_s=tau,
                  aux_input_W=auxw,main_loss_budget_W=round(heat,3),net_card_eff_if_300W=round(300/(300/eta+auxw),4),
                  source_A_at_115V=round((300/eta+auxw)/115,3))
        for t in (10,30,60,600):
            item[f'main_C_at_{t}s']=round(ambient+rth*heat*(1-math.exp(-t/tau)),2)
        cases.append(item)
    save('thermal.csv',cases)
    vi=[]
    for i,v in itertools.product([.5,.75,1,math.sqrt(300/270),1.5,2,2.5,3], [50,75,100,120,150,200,230,270,math.sqrt(300*270),300,320,325,340]):
        vi.append(dict(V=round(v,4),A=round(i,5),W=round(v*i,4),ohm=round(v/i,3),static_screen='inside' if v<325 and i*v<=300+1e-9 else 'outside',boundary='no release'))
    save('vi-map.csv',vi)
    print(screen)
if __name__=='__main__':main()
