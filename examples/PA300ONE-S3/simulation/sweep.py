"""Electrical screening. Treat a failed target as evidence, never as a reason to delete a corner."""
from shot import *
def save(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def main():
    e=Engine()
    rows=[]; faults=[]; failures=[]
    for v,lp,k,c,cap in itertools.product((115,120,125),(2.56,3.2,3.84),(.86,.94,.98),(30,60,100,150,200,300),(3.3*.95,3.3*1.05)):
        cfg=dict(v=v,lp=lp,k=k,c=c,cap=cap)
        try:r,w=run(e,step=4,**cfg)
        except Exception as err:
            failures.append([cfg,str(err)]);continue
        rows.append(dict(**cfg,**r,inside_6_10kV=int(6000<=r['peak_V']<=10000)))
    save('open-corners.csv',rows)
    for name,cfg in [('as_drawn',dict(charging=False,on=False,bus=0)),('inhibit_only',dict(on=False)),('empty_bank',dict(bus=0)),('nominal',{}),('double_resolution',dict(step=1)),('quad_resolution',dict(step=.5)),('stuck_request',dict(ton=18)),('early_cutoff',dict(ton=.45)),('reset_diode_open',dict(fly=False)),('harness_500p',dict(c=500)),('low_parasitics',dict(c=12,inter=3,leak=20,rd=.15)),('long_loop',dict(leak=400,inter=40)),('bank_high',dict(bus=320)),('near_short',dict(bl=500,arc=.01))]+[(f'gap_{bl}_{r}',dict(bl=bl,arc=r)) for bl,r in itertools.product((3500,5000,6500,8000,10000),(34,100,270))]:
        try:r,w=run(e,**cfg)
        except Exception as err:
            failures.append([name,str(err)]);continue
        faults.append(dict(name=name,inputs=json.dumps(cfg,sort_keys=True),**r))
        if name in ('nominal','gap_5000_100','as_drawn','early_cutoff'):
            (OUT/(name+'.cir')).write_text(net(**cfg),encoding='ascii')
            np.savetxt(OUT/(name+'.csv'),np.asarray(w).T[::10],delimiter=',',fmt='%.8g',header='time_s,head_V,bank_V,die_drain_V,package_A,primary_A,secondary_A,source_V,gate_cmd_V',comments='')
    save('cases.csv',faults)
    data={a['name']:a for a in faults}
    assert data['as_drawn']['peak_V']<1 and data['inhibit_only']['peak_V']<231
    assert abs(data['nominal']['peak_V']/data['quad_resolution']['peak_V']-1)<.01
    assert data['gap_5000_100']['peak_V']<5100<data['gap_10000_100']['peak_V']
    ksum={'engine':e.version,'corners':len(rows),'diagnostic_cases':len(faults),'errors':failures,
          'min_peak_V':min(r['peak_V'] for r in rows),'max_peak_V':max(r['peak_V'] for r in rows),
          'below_6kV':sum(r['peak_V']<6000 for r in rows),'above_10kV':sum(r['peak_V']>10000 for r in rows),
          'inside_6_10kV':sum(r['inside_6_10kV'] for r in rows),'max_switch_A':max(r['switch_A'] for r in rows),
          'max_reverse_V':min(r['low_V'] for r in rows),'max_flux_excursion_T':max(r['swing_T'] for r in rows),
          'nominal_peak_V':data['nominal']['peak_V'],'nominal_6kV_us':data['nominal']['hot_us_above_6k'],
          'fine_peak_V':data['quad_resolution']['peak_V']}
    print(json.dumps(ksum,indent=2)[:1100])
    (OUT/'pulse.json').write_text(json.dumps(ksum,indent=2)+'\n')
    assert len(rows)==324 and len(faults)==29 and not failures
if __name__=='__main__':main()
