"""Probe the reduced bank window in the pulse model. No ionization assumed for open cases."""
from sweep import *
def main():
    e=Engine()
    rows=[];gaps=[]
    for v,lp,k,c,cap,bus in itertools.product((115,120,125),(2.56,3.2,3.84),(.86,.94,.98),(30,60,100,150,200,300),(3.135,3.465),(100,120,140)):
        cfg=dict(v=v,lp=lp,k=k,c=c,cap=cap,bus=bus)
        r,_=run(e,step=4,**cfg)
        rows.append(dict(**cfg,**r,inside_6_10kV=int(6000<=r['peak_V']<=10000)))
    save('lowbank-corners.csv',rows)
    nominal,x=run(e,bus=120,step=1)
    (OUT/'selected.cir').write_text(net(bus=120,step=1),encoding='ascii')
    np.savetxt(OUT/'selected.csv',np.asarray(x).T[::20],delimiter=',',fmt='%.8g',header='time_s,head_V,bank_V,die_drain_V,package_A,primary_A,secondary_A,source_V,gate_cmd_V',comments='')
    for bus,r,bl,c in itertools.product((100,120,140),(34,68,100,270,375),(3500,5000,6500,8000,10000),(30,100,300)):
        cfg=dict(bus=bus,arc=r,bl=bl,c=c)
        stats,w=run(e,step=3,**cfg)
        gaps.append(dict(**cfg,**stats,crossed=int(stats['peak_V']>bl*.995),end_current_A=round(float(-w[6][-1]),4),end_bank_V=round(float(w[2][-1]),3)))
    save('threshold-loads.csv',gaps)
    result=dict(nominal=nominal,open_cases=len(rows),below_6kV=sum(x['peak_V']<6000 for x in rows),
        above_10kV=sum(x['peak_V']>10000 for x in rows),min_peak_V=min(x['peak_V'] for x in rows),
        max_peak_V=max(x['peak_V'] for x in rows),threshold_cases=len(gaps),threshold_crossings=sum(x['crossed'] for x in gaps),
        worst_package_A=max(x['switch_A'] for x in gaps),worst_pulse_T=max(x['swing_T'] for x in rows))
    print(result)
    (OUT/'selected.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
