"""S6 vs R2, changed costs only. USD catalog examples, not an order or quote.
Run python cost.py --harness 0.50 --old-labor 0.75 to test harness premium and off-line labor per board.
"""
from pathlib import Path
import argparse,math,csv
from collections import Counter
P=Path(__file__).resolve().parent;R=P.parent/'review'
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(p,h,rows):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(h.split('|'));w.writerows(rows)
def partkey(v):return v['Candidate code'] or (v['MPN'],v['Value'])
def counts(folder,types):
    return Counter(partkey(v) for v in read(folder/'population.csv') if v['Process'] in types)
def item(c,q):
    if not q:return (0,0,0)
    m,t=price[c];ordered=math.ceil(q/m)*m
    unit=max((int(x),float(y)) for x,y in t if int(x)<=ordered)[1]
    return ordered,unit,round(ordered*unit,6)
price={r['ID']:(int(r['Multiple']),[t.split('=') for t in r['Qty=USD'].split('|')]) for r in read(P/'prices.csv')}
both=['SMT','THT'];dirs=[P.parent/'baseline',R]
old,new=[counts(d,both) for d in dirs]
ids={c for c in old.keys()|new.keys() if old[c]!=new[c]}
# New codes for previously unknown S6 items are not savings. Only include
# purchases affected by a selected part change, including counts already used.
check=set()
for v in read(R/'assembly/selection-changes.csv'):
    if v['Old LCSC'] and v['New LCSC']!=v['Old LCSC']:check.update([v['Old LCSC'],v['New LCSC']])
assert check==price.keys() and check<=ids
feeder_delta=[len(counts(d,['SMT'])) for d in dirs]
fees=feeder_delta[0]-feeder_delta[1]
assert fees==1
parser=argparse.ArgumentParser()
parser.add_argument('--harness',type=float,default=0,help='additional cable cost per board')
parser.add_argument('--old-labor',type=float,default=20*.0164,help='total cost of old header soldering per board')
parser.add_argument('--feeder',type=float,default=1.53)
parser.add_argument('--smt-joint',type=float,default=.0016)
args=parser.parse_args()
detail=[];summary=[]
headers=set('C144394 C144397 C160316 C157972 C160353 C471518 C5140515 C495642'.split())
for n in (5,10,25,50,100):
    subtotal=Counter()
    for c in sorted(price):
        a=item(c,old[c]*n);b=item(c,new[c]*n)
        tag='Headers' if c in headers else 'Passives'
        subtotal[tag]+=a[-1]-b[-1]
        detail.append([n,tag,c,old[c]*n,*a,new[c]*n,*b,round(a[-1]-b[-1],5)])
    saving=subtotal.total()+fees*args.feeder+n*(args.old_labor-28*args.smt_joint-args.harness)
    summary.append([n,*map(lambda x:round(x,6),[subtotal['Passives'],subtotal['Headers'],fees*args.feeder,n*(args.old_labor-28*args.smt_joint),-n*args.harness,saving,saving/n,saving+4*args.feeder,saving-n*args.old_labor])])
table(R/'cost-detail.csv','Boards|Type|ID|S6 used|S6 buy|S6 unit|S6 total|R2 used|R2 buy|R2 unit|R2 total|Saving USD',detail)
table(R/'cost-scenarios.csv','Boards|Passives saving|Header parts saving|Feeder saving|Joint saving|Harness saving|Lot saving USD|Per board saving|Lot if four old header fees also removed|Lot if old solder labor free',summary)
for row in summary:print(row)
