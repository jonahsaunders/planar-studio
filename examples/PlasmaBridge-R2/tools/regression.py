"""Check the R2 pin and population invariants using deliberate in-memory negative tests."""
from pathlib import Path
import csv,hashlib,json
BASE=Path(__file__).resolve().parents[1]
R=BASE/'review'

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
need(negative==15,'undetected fault')
(R/'regression.json').write_text(json.dumps(dict(injected=15,rejected=negative),indent=2)+'\n')
print(negative,'faults detected')
