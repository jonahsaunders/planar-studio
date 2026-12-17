"""Price two mutually exclusive L1 choices. No purchase or supplier communication."""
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
sch={a['Reference']:a for a in read(base/'review/schematic.csv') if a['Core qty']}
assert sch['L1']['MPN']=='B66335Q0250K187' and sch['L1']['Value']=='2m2_4A'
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
hand=[a for a in old if a['Refs']=='L1' and a['Category']=='Core halves']
hand+=[
    item('Bobbin','TDK E55/28/21 14-pin coil former, 1 section','B66252B0000M001',1,5,5,'4.34','https://www.digikey.com/en/products/detail/epcos-tdk-electronics/B66252B0000M001/3914575','DigiKey 495-5384-ND, US price 2026-12-17'),
    item('Wire','Remington 18 AWG MW 35-C heavy build, 199 ft spool','18H200P','10.922 m','54.61 m',1,'49.15','https://www.zoro.com/remington-industries-magnet-wire-mw-35-c-18-awg-natural-18h200p/i/G701907933/','Zoro G701907933 2026-12-17. Buy and price in spools, need in estimated finished metres'),
    item('RFQ','Hand winding time, sleeving, layer insulation and end terminations','HAND',1,5,'','','../L1/README.md','Unknown, including personal time if applicable')]
buy=[item('Finished inductor','Renco 2.2 mH 7.2 A nominal 35.56 mm pitch','RL-1256-6-2200',1,5,5,'25.25','https://www.digikey.com/en/products/detail/renco-electronics-inc/RL-1256-6-2200/22599392','DigiKey 5594-RL-1256-6-2200-ND, 55 listed at review, US single price 2026-12-17')]
assert total(old)==total(shared)+D('191.08')
assert total(hand)==D('119.75') and total(buy)==D('126.25')
save('L1-choices.csv',[dict(Option=tag,**line) for tag,rows in [('Hand',hand),('Renco',buy)] for line in rows])
save('unquoted-HOLD.csv',[dict(Applicability='Hand only' if a['MPN_or_ID']=='HAND' else 'Both options',**a) for a in shared+hand if a['Category']=='RFQ'])
summary={}
for label,items,pn,q,desc in [('hand',hand,sch['L1']['MPN'],'2','Outer 46 mm pair. 94T on B66252B0000M001. MPN is one core half.'),('Renco',buy,'RL-1256-6-2200','','Inner 35.56 mm pair. Finished component replaces all hand-winding lines.')]:
    rows=items+shared
    save('priced-'+label+'-HOLD.csv',rows)
    for filename in ['population.csv','secondary-assembly-HOLD.csv']:
        pop=read(r3/filename)
        for a in pop:
            if a['Reference']=='L1':
                a.update(Value='2m2_4A',MPN=pn,Core_halves=q,Assembly=desc)
        assert sum(a['Reference']=='L1' for a in pop)==1
        save(label+'-'+filename,pop)
    openlines=[a['MPN_or_ID'] for a in rows if a['Category']=='RFQ']
    assert all((r['Category']=='RFQ')==(r['Lot_USD']=='') for r in rows)
    summary[label]=dict(L1_USD_five=usd(total(items)),L1_USD_each=usd(total(items)/5),subtotal_USD_five=usd(total(rows)),subtotal_USD_each=usd(total(rows)/5),open_lines=openlines)
    print(label,summary[label])
(bom/'cost-summary.json').write_bytes((json.dumps(dict(currency='USD',date='2026-12-17',quantity=5,status='HOLD. Separate alternatives. Prices exclude open lines, tax, freight, tariffs and design changes.',R2_fitted_L1_allowance='261.95',R3_L1_partial='191.08',common_partial=usd(total(shared)),**summary),indent=2)+'\n').encode())
