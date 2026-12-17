"""R4P injection, margin and delay cross-check. No claim of hardware timing."""
import json
from damped_study import verify
from protect_board import OUT
from damped_spice import Monitor,Engine
from sense_study import simulate,TESTS,ALTERNATE,tolerance
from parts import require,save,rows


def trial(out,work):
    m=Monitor(Engine())
    summary=[]
    data=[]
    for name,opts in [
        ('R4D',dict(cf=1000,feed=.2)),('R4P',dict(feed=.2)),('no direct',dict(feed=0)),
        ('low rail',dict(cf=1425,rail=4.75,rs=2161.5,rp=152625,raw_pf=20.9,model=ALTERNATE,feed=.2)),
        ('high rail',dict(cf=1575,rail=5.25,rs=2238.5,rp=147375,raw_pf=23.1,model=ALTERNATE,feed=.2)),
        ('0.25 pF',dict(feed=.25)),('0.30 pF',dict(feed=.3)),('0.50 pF',dict(feed=.5)),
        ('open filter',dict(cf=2,feed=.2)),('bias open',dict(rp=1e12,feed=.2)),
        ('series short',dict(rs=1,feed=.2)),('alternate',dict(model=ALTERNATE,feed=.2)),
        ('reduced R',dict(rs=820,rp=100000,feed=.2))]:
        values={'cf':1500,**opts}
        block=[simulate(m,name,x,v,k,**values) for x,v,k in TESTS if not opts['feed'] or x in (.1,.5,1)]
        data+=block
        summary.append(dict(case=name,rows=len(block),
            rail_violations=sum(r['rail_violation'] for r in block),
            threshold_crossings=sum(r['threshold_crossing'] for r in block),
            below_310V_crossings=sum(r['threshold_crossing'] for r in block if r['bank_V']<310),
            min_V=min(r['minimum_V'] for r in block),max_V=max(r['maximum_V'] for r in block),
            peak_clamp_mA=max(r['peak_clamp_mA'] for r in block),peak_series_mA=max(r['peak_series_mA'] for r in block)))
    require([x['rail_violations'] for x in summary[:2]]==[2,0],'Baseline or filter changed')
    save(out/'injection.csv',data)
    save(out/'injection-summary.csv',summary)
    mesh=[]
    for r in data:
        if r['scenario']!='R4P':
            continue
        fine=simulate(m,'R4P',r['raw_coupling_pF'],r['bank_V'],r['polarity'],cf=1500,feed=.2,step=.5)
        require(not fine['rail_violation'],'Finer mesh regression')
        mesh.append(dict(**fine,delta_min_mV=round((fine['minimum_V']-r['minimum_V'])*1000,4),
                         delta_max_mV=round((fine['maximum_V']-r['maximum_V'])*1000,4)))
    save(out/'injection-fine.csv',mesh)
    timing=tolerance(out,1500,'R4P')['R4P']
    old=[r for r in rows(OUT.parents[1]/'R4S/review/thresholds.csv') if r['model']=='R4S']
    new=[r for r in rows(out/'thresholds.csv') if r['model']=='R4P']
    require(len(old)==len(new)==512 and all(a['trip_V']==b['trip_V'] and a['corner']==b['corner']
            for a,b in zip(old,new)),'DC corner change')
    timing.update(old_slow_us=max(float(i['delay_slow_us']) for i in old),
                  above_4us=sum(float(i['delay_slow_us'])>4 for i in new),
                  step='300 to 340 V, input network only',status='HOLD')
    (out/'sense-delay.json').write_text(json.dumps(timing,indent=2)+'\n')
    print(summary[:2],timing)


if __name__=='__main__':
    verify(trial,OUT)
