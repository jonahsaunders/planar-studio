"""Check the S6 release boundary, including negative controls, after running the CAD and simulation tools."""
from pathlib import Path
import csv,hashlib,json
BASE=Path(__file__).resolve().parents[1]
R=BASE/'review'
S=BASE.parent/'PA300ONE-S4'/'simulation'
def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as f0:return list(csv.DictReader(f0))
def read(f):return json.loads(f.read_text())
def need(x,s):
    if not x:raise ValueError(s)
pins={q['Pin']:q['Net'] for q in rows(R/'pins.csv')}
pop={q['Reference']:q for q in rows(R/'population.csv')}
places={q['Designator'] for q in rows(R/'CPL-HOLD.csv')}
bom={i for q in rows(R/'BOM-HOLD.csv') for i in q['Designator'].split(',')}
def electrical(n,p):
    # Independent checks for representative faults which schematic parity alone could miss.
    for net,group in {'PRI_GND':'Q201.3 T2.1 D201.1 U205.4 D202.2','P_CAP':'Q201.2 R202.2 D202.1 C201.1',
                      'KICK':'D201.2 C201.2 T2.2','SHOT_REQ':'U4.27 U201.3','P_REQ':'U201.14 R206.1',
                      'EXT_EN':'U203.1 J108.1','SOURCE_OK':'U203.2 J110.1','EDGE_OK':'U202.4 U204.1',
                      'HW_OK':'U203.4 U204.2','S_5V':'D204.2 D205.2','SENSE_A':'D204.3 U101.4',
                      'SENSE_B':'D205.3 U102.4','SEC_GND':'D204.1 D205.1 J6.1'}.items():
        need(all(n[x]==net for x in group.split()),net)
    for key,v in {'C201':'3u3 400V','C210':'10n 630V','Q201':'IPW65R019C7','R201':'10k 1W DNP',
                  'R202':'10k 1W','C211':'220p','C212':'220p','R212':'2R2 HP','C204':'1n',
                  'R203':'330k','R204':'330k','C35':'2u2 630V','C36':'2u2 630V'}.items():
        need(p[key]['Value']==v,key)
    need({k for k,r in p.items() if r['Process']=='DNP'}==set('J7 R31 R32 R33 R34 R201 R211'.split()),'inhibits')
electrical(pins,pop)
negative=0
for a,b in [('T2.1','T2.2'),('C201.1','C201.2'),('D201.1','D201.2'),('U201.3','U201.14'),('U203.2','U204.1'),
            ('Q201.2','Q201.3'),('D204.1','D204.2'),('D204.3','D205.3'),('U205.3','U205.4')]:
    try:electrical({**pins,a:pins[b],b:pins[a]},pop)
    except ValueError:negative+=1
    else:raise ValueError('missed pin swap '+a+'/'+b)
for r in ('R201','R211','R31','R32','R33','R34'):
    try:electrical(pins,{**pop,r:{**pop[r],'Process':'SMT'}})
    except ValueError:negative+=1
    else:raise ValueError('missed population fault '+r)
need(bom==places and len(places)==311,'placements')
need(len(pins)==1004 and len(pop)==381,'record counts')
need(read(BASE/'cam.json')['.']==dict(profile_loops=16,paste_flashes=837,PTH=854,NPTH=2),'CAM')
need(read(BASE/'magnetics/screen.json')['printed_turns']==4,'winding')
need(read(BASE/'control/controller.json')['fault_cases']==108,'supervisor')
need(read(R/'checks.json')['geometry']['fence_vias']==182,'fences')
data=read(S/'selected.json')
need(len(rows(S/'lowbank-corners.csv'))==data['open_cases']==972,'sweep')
need(len(rows(S/'threshold-loads.csv'))==225,'gap fixtures')
need(len(rows(S/'options.csv'))==40 and len(rows(S/'sensitivity.csv'))==400,'design search')
need(len(rows(S/'interrupt.csv'))==240 and len(rows(S/'clamp.csv'))==18,'cutoff')
need(len(rows(S/'sense.csv'))==84 and len(rows(S/'edge.csv'))==72,'sense')
need(read(S/'pulse.json')['errors']==[],'simulator errors')
need(len(rows(S/'transfer-low.csv'))==len(rows(S/'transfer.csv'))==324,'transfer')
need(float(next(r for r in rows(S/'cases.csv') if r['name']=='as_drawn')['peak_V'])<1,'inhibited negative control')
report={'decision':'HOLD','injected_faults_rejected':negative,'catalog_gaps':sorted(places-set(r for r,x in pop.items() if x['Candidate code'])),
    'residuals':{'pulse_below_6kV':data['below_6kV'],'missed_thresholds':data['threshold_cases']-data['threshold_crossings'],
    'sense_rail_excursions':read(S/'sense.json')['outside_rails_with_filter'],'wide_sweep_below_6kV':read(S/'stress.json')['below_6kV'],
    'high_bank_cases_over_300W':read(S/'transfer.json')['periods_over_300W']},
    'sha256':{path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in
    [BASE/'PA300ONE_S6.kicad_pcb',BASE/'PA300ONE_S6.kicad_sch',R/'CAM-HOLD.zip',R/'BOM-HOLD.csv',R/'CPL-HOLD.csv',S/'selected.cir']}}
for i,rail in enumerate(['VHOT','BIAS','P_12V'],1):
    stem=str(301+i*20)
    need([pins['T'+stem+'.'+str(j)] for j in range(1,7)]==[f'AUX{i}',f'FX{i}_DRAIN','AUX_RET',f'FX{i}_REF','PRI_GND',f'ISO{i}_AC'],'flyback polarity')
    need(pins['D'+str(int(stem)+3)+'.1']==rail and pins['U'+stem+'.5']=='AUX_RET','rail mapping')
    need(pins['J'+str(i+8)+'.1']=='AUX'+str(i),'independent feed')
need(all('WIRH' not in x['Value'] and 'TRACO' not in x['Footprint'] for x in pop.values()),'modules')
need(negative==15,'fault suite')
need(all(read(BASE/'simulation/request.json')[rev]['cases']==48 for rev in ('S5','S6')),'request')
report['routing']=read(R/'routing.json')
report['coverage_target_met']=report['routing']['objective_met']
need(not read(R/'planecheck.json')['S6']['intersecting_segments'],'copper through zone')
need(read(R/'planecheck.json')['S6']['sha256']==report['sha256']['PA300ONE_S6.kicad_pcb'],'board changed after plane audit')
for r,w in read(BASE/'magnetics/planars.json').items():
    need(min(w['nominal_clearance_mm'][n] for n in ('barrier','other_copper','other_pours'))>=8,r)
need(len(rows(BASE/'simulation/aux-corners.csv'))==384,'aux grid')
need(report['coverage_target_met'],'reference coverage')
need(all(pop[r]['Process']=='SMT' for r in read(R/'changes.json')),'conversion')
need(sum(p['Process']=='SMT' for p in pop.values())==286,'SMT count')
print(report['decision'],report['residuals'])
(R/'regression.json').write_text(json.dumps(report,indent=2)+'\n')
