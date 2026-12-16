"""Paired cost screen in USD. Editable planning inputs, no supplier quote or order."""
from pathlib import Path
import csv,math,json
from aux import parts
root=Path(__file__).resolve().parents[1]
def emit(name,header,rows):
    with (root/'review'/name).open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split('|'));w.writerows(rows)
def load(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
aux={r:cost for _,r,_,_,_,_,_,cost,_ in parts}
fixed=dict(PS1=71.59,PS2=58.26,PS3=60.31,T1=60,L1=49,T2=105,D8=27,Q201=18,C201=8.9,C210=2.5,D202=1.30,U4=2.5,U6=.85,U107=8.25,U3=3.2,U201=3.2,U205=1.45,U1=2.4,U2=2.4)
fixed.update({q:9.25 for q in 'D3 D4 D5 D6 D7 D201'.split()})
fixed.update({q:6.1 for q in 'Q1 Q2 Q3 Q4'.split()})
fixed.update({q:5.6 for q in 'C35 C36'.split()})
fixed.update({q:2.3 for q in 'C4 C8'.split()})
def price(r,p):
    ref=r['Reference'];mpn=r['MPN']
    if p not in ['SMT','THT','Custom magnetic']:return 0
    if ref in aux:return aux[ref]
    if ref in fixed:return fixed[ref]
    if p=='THT' and ref.startswith('R'):return .42
    if '2512' in r['Footprint']:return .31
    if 'TLV3201' in mpn or 'REF3125' in mpn:return 1.65
    return dict(C=.09,R=.035,L=.55,D=.23,J=.94,Q=.18,S=.42,U=.64,Y=.59)[ref[0]]
# An interpolation of two single-card outlines in the handoff, not a panel quote.
lot5=644.09+(682.48-644.09)*(390*370-390*350)/(400*370-390*350)
def comparison():
    lines=[];flights={};costs={};gaps=[]
    for rev,folder in [('S2',root.parent/'PA300ONE-S2'),('S4',root)]:
        pop=load(folder/'review'/'population.csv')
        assert len(pop)==(309 if rev=='S2' else 363)
        common=branch=0
        for item in pop:
            p=item['Process'];r=item['Reference'];base=price(item,p)
            isaux=r in aux or r.startswith('PS')
            handling={'SMT':.055,'THT':.52,'Custom magnetic':1.8}.get(p,0)
            source='handoff snapshot' if r.startswith('PS') else 'planning allowance' if base else 'excluded'
            allowance=0 if source!='planning allowance' else (base*.03+(.12 if not item['Candidate code'] else 0))
            if isaux:branch+=base+allowance+handling
            else:common+=base+allowance+handling
            if rev=='S4' and base:
                key=(item['Value'],item['MPN'],item['Footprint'])
                flights.setdefault(key,[]).append(r)
                if not item['Candidate code']:gaps.append([r,*key,p,'Candidate part and process need written confirmation'])
            lines.append([rev,r,p,item['Value'],item['MPN'],item['Candidate code'],source,base,round(allowance,5),handling,round(base+allowance+handling,5),int(isaux)])
        costs[rev]=(common,branch)
    assert abs(costs['S2'][0]-costs['S4'][0])<.001
    emit('cost-ledger.csv','Board|Reference|Process|Value|MPN|Code|Source|Part USD|Attrition and sourcing|Placement USD|Extended USD|Auxiliary',lines)
    emit('sourcing-gaps.csv','Reference|Value|MPN|Pattern|Process|Open evidence',gaps)
    emit('equivalents.csv','Value|Candidate|Package|References|Radiation equivalent|Missing evidence',[[*k,','.join(v),'unverified','Functional cross, lot data, TID, SEE and applicable environment'] for k,v in flights.items()])
    cases=[]
    for count in [5,10,50]:
        for rev,bare in [('S2',856.46/5),('S4',lot5/5)]:
            shared,subtotal=costs[rev]
            test=6 if rev=='S4' else 2
            installed=subtotal+test
            # Common setup and QA apply once per lot and once per card respectively.
            total=shared+installed+bare+115/count+18
            cases.append([count,rev,*[round(v,3) for v in (bare,shared,subtotal,test,installed,115/count,18,total,total*count)],'UNQUOTED','HOLD'])
    emit('cost-by-lot.csv','Qty|Revision|Bare each|Shared population|Aux fitted|Aux test|Aux installed|Setup each|Common QA|Card USD|Lot USD|External equipment|Status',cases)
    s2,s4=cases[:2];delta=round(s2[9]-s4[9],3)
    s3_card=737.694
    risk=[]
    for extra_lot in (0,25,100):
        for kit in (3,4,5,6,6.68,7,8.5,12,20):
            part_delta=3*1.03*(kit-8.5)
            card=s4[9]+part_delta+extra_lot/5
            risk.append([kit,extra_lot,round(s4[6]+part_delta,3),round(card,3),round(s2[9]-card,3),round(s3_card-card,3)])
    emit('cost-risk.csv','Core kit each USD|Extra USD per five|Aux installed|Card USD|Saving vs S2|Saving vs S3',risk)
    report=dict(currency='USD',quote=False,aux_board_materials=round(sum(aux.values()),2),aux_installed=s4[6],
                assumed_core_kit=8.50,bare_interpolated=round(lot5/5,3),target=75,delta_each_S2=delta,
                delta_each_S3=round(s3_card-s4[9],3),break_even_nre_5_vs_S2=round(delta*5,2),
                max_kit_meet_75=round(8.5+(75-s4[6])/(3*1.03),4),
                max_kit_match_S3=round(8.5+(s3_card-s4[9])/(3*1.03),4),installed_system_total=None)
    (root/'review'/'cost.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
if __name__=='__main__':comparison()
