"""Replay each historical injection against the inherited R4M front end and a split RC option."""
from damped_spice import Monitor,Engine
from damped_study import verify
from parts import ROOT,require,save,rows
from sense_study import simulate,replay,ALTERNATE,tolerance
from r4m_energy import OUT


def trial(out,work):
    engine=Engine()
    replay(engine,work)
    old=[r for r in rows(work/'legacy-replay.csv') if int(r['extra_pF'])==220]
    require(len(old)==42 and sum(int(r['outside_rails']) for r in old)==12,'Legacy injection drift')
    monitor=Monitor(engine)
    data=[]
    totals=[]
    for tag,opts in [
        ('R4M matched',dict(cf=1500)),
        ('R4M direct',dict(cf=1500,feed=.3)),
        ('split RC',dict(cf=4400,feed=.3)),
        ('split RC one C open',dict(cf=2200,feed=.3)),
        ('split RC one R short',dict(cf=4400,rs=1100,feed=.3)),
        ('split RC high coupling',dict(cf=4400,feed=.5)),
        ('split RC low rail',dict(cf=4180,feed=.3,rs=2161.5,rp=152625,rail=4.75,model=ALTERNATE)),
        ('split RC high rail',dict(cf=4620,feed=.3,rs=2238.5,rp=147375,rail=5.25,model=ALTERNATE))]:
        group=[]
        for r in old:
            case=simulate(monitor,tag,float(r['pF']),int(r['bus_V']),int(r['polarity']),**opts)
            group.append(dict(legacy_rail=int(r['outside_rails']),**case))
        data.extend(group)
        totals.append(dict(case=tag,rows=len(group),rail=sum(x['rail_violation'] for x in group),
            legacy_12_still_outside=sum(x['legacy_rail']*x['rail_violation'] for x in group),
            below_310_crossings=sum(x['threshold_crossing'] for x in group if x['bank_V']<310),
            low_V=min(x['minimum_V'] for x in group),high_V=max(x['maximum_V'] for x in group),
            peak_clamp_mA=max(x['peak_clamp_mA'] for x in group),
            max_clamp_loss_nJ=max(x['clamp_loss_nJ'] for x in group),
            tail_deviation_mV=max(x['last_2us_max_deviation_mV'] for x in group)))
        print(totals[-1],flush=True)
    require(totals[0]['rail']==0 and totals[1]['rail']>0,'Missing rail control')
    save(out/'injection.csv',data)
    save(out/'injection-summary.csv',totals)
    delays=[]
    for name,cf in [('R4M',1500),('split RC',4400),('split RC one C open',2200)]:
        item=tolerance(work,cf,name)[name]
        group=[r for r in rows(work/'thresholds.csv') if r['model']==name]
        delays.append(dict(case=name,cap_pF=cf,rows=len(group),**item,
                      above_4us=sum(float(r['delay_slow_us'])>4 for r in group)))
    save(out/'input-delay.csv',delays)


if __name__=='__main__':
    verify(trial,OUT)
