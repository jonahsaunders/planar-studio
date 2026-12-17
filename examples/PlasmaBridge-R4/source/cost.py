"""Price a five-unit lot using the finished Renco L1. No purchase or supplier communication."""
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
import csv, json, shutil
base=Path(__file__).resolve().parent.parent
bom=base/'BOM'
r3=base.parent/'PlasmaBridge-R3/BOM'
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(p,items):
    with (bom/p).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n')
        w.writeheader();w.writerows(items)
def usd(d):return str(D(d).quantize(D('.01'),rounding=ROUND_HALF_UP))
def total(lines):return sum(D(r['Lot_USD']) for r in lines if r['Lot_USD'])
for name in ['SMT-BOM-HOLD.csv','SMT-CPL-HOLD.csv','do-not-fit.csv','quotes-SMT.csv']:shutil.copyfile(r3/name,bom/name)
sch={a['Reference']:a for a in read(base/'review/schematic.csv')}
assert sch['L1']['MPN']=='RL-1256-6-2200' and sch['L1']['Value']=='2.2mH' and not sch['L1']['Core qty']
old=read(r3/'priced-BOM-HOLD.csv')
cores=read(r3/'core-prices.csv')
save('transformer-core-prices.csv',[a for a in cores if a['References']!='L1'])
shared=[dict(a) for a in old if a['Refs']!='L1']
for a in shared:
    if a['Refs']=='R3':
        a['Refs']='R4'
        if a['MPN_or_ID']=='PB3':
            a['MPN_or_ID']='PB4'
            a['Price_basis']='R2 panel allowance. Same profile and stack, revised local routing and drills. Requote required.'
    if a['MPN_or_ID']=='MOUNT':a['Part_or_service']='Retention, insulating hardware and fitting per assembly. L1 includes a support or insulated fastener as applicable.'
    if a['Category']=='RFQ':a['Source']='../README.md'
assert len([a for a in shared if a['Category'] in ['SMT','THT']])==92
def item(cat,name,pn,n,qty,buy,price,src,desc):
    return dict(Category=cat,Refs='L1',Part_or_service=name,MPN_or_ID=pn,Candidate_code='',Qty_per_board=n,Need_five=qty,Budget_buy=buy,Unit_USD=price,Lot_USD=usd(D(price)*buy) if price else '',Extra_reserve_USD='',Price_basis=desc,Source=src,Release='HOLD')
buy=[item('Finished inductor','Renco 2.2 mH 7.2 A nominal 35.56 mm pitch','RL-1256-6-2200',1,5,5,'25.25','https://www.digikey.com/en/products/detail/renco-electronics-inc/RL-1256-6-2200/22599392','DigiKey 5594-RL-1256-6-2200-ND, 55 listed at review, US single price 2026-12-17')]
assert total(old)==total(shared)+D('191.08') and total(buy)==D('126.25')
rows=buy+shared
assert sum(a['Refs']=='L1' for a in rows)==1 and buy[0]['MPN_or_ID']==sch['L1']['MPN']
assert all((r['Category']=='RFQ')==(r['Lot_USD']=='') for r in rows)
save('priced-Renco-HOLD.csv',rows)
rfq=[a for a in rows if a['Category']=='RFQ']
save('unquoted-HOLD.csv',rfq)
for filename in ['population.csv','secondary-assembly-HOLD.csv']:
    records=read(r3/filename)
    for a in records:
        if a['Reference']=='L1':
            a.update(Process='Finished choke',Value='2.2mH',MPN=sch['L1']['MPN'],Core_halves='',Assembly=sch['L1']['Magnetic assembly'])
    assert sum(a['Reference']=='L1' for a in records)==1
    save('Renco-'+filename,records)
pop={a['Reference']:a for a in read(bom/'Renco-population.csv')}
smt={k for k,a in pop.items() if a['Process']=='SMT'}
smtpos=[a['Designator'] for a in read(bom/'SMT-CPL-HOLD.csv')]
smtbom=[x.strip() for a in read(bom/'SMT-BOM-HOLD.csv') for x in a['Designator'].split(',')]
assert smt==set(smtpos)==set(smtbom) and len(smt)==len(smtpos)==len(smtbom)==290
assert {k for k,a in pop.items() if a['Process']=='DNP'}==set(json.loads((base/'review/checks.json').read_text())['DNP'])=={r['Reference'] for r in read(bom/'do-not-fit.csv')}
unknown=[a for a in pop.values() if a['Process'] in ['SMT','THT'] and not a['Candidate code']]
assert sum(a['Process']=='SMT' for a in unknown)==19 and sum(a['Process']=='THT' for a in unknown)==2
save('supplier-review.csv',unknown)
assert len(rfq)==6 and usd(total(rows))=='2317.71'
summary=dict(currency='USD',date='2026-12-17',quantity=5,status='HOLD. Previous panels and placement pricing carried over. Excludes open RFQs, external hardware, tests beyond allowances, shipping and tax.',
    MPN=sch['L1']['MPN'],L1_USD_five=usd(total(buy)),L1_USD_each=usd(total(buy)/5),subtotal_USD_five=usd(total(rows)),subtotal_USD_each=usd(total(rows)/5),open_lines=[a['MPN_or_ID'] for a in rfq],conventional_positions_without_code=len(unknown))
(bom/'cost-summary.json').write_bytes((json.dumps(summary,indent=2)+'\n').encode())
print(summary)
