"""Offline R3 five-board expenditure check. No purchasing or stock reservation."""
from pathlib import Path
from decimal import Decimal as D,ROUND_HALF_UP
import csv,collections,shutil,json
P=Path(__file__).resolve().parent
root=P.parent if P.name=='source' else P.parent/'PlasmaBridge-R3'
prior=root.parent/'PlasmaBridge-R2'
study=root.parent/'plasmabridge-study'
out=root/'review'
bom=root/'BOM'
bom.mkdir(exist_ok=True)
def rd(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(p,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
def money(d):return str(D(d).quantize(D('.01'),rounding=ROUND_HALF_UP))
S='https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/'
MO='https://www.mouser.com/en/c/passive-components/ferrites/ferrite-cores-accessories/?'
FR='https://www.tdk-electronics.tdk.com/inf/80/db/fer/'
# Part, full core set type, USD for one half at the indicated tier, quantity break, displayed stock, catalog, data sheet.
cores=[
 ('B66297G0000X187','EELP 102 N87, ungapped E halves','11.47',10,86,MO+'accessory+type=EILP+102+Core+Set',FR+'elp_102_20_38.pdf'),
 ('B66291G0000X187','EELP 43 N87, ungapped E halves','2.99',25,1710,'https://www.mouser.com/en/c/passive-components/emi-filters-emi-suppression/ferrites/ferrite-cores-accessories/?series=ELP43%2F10%2F28',FR+'elp_43_10_28.pdf'),
 ('B66335Q0250K187','E55/28/21DG N87, factory distributed gap','4.89',10,137,MO+'series=E55%2F28%2F21',FR+'e_55_28_21_dg.pdf')]
sch={r['Reference']:r for r in rd(out/'schematic.csv') if r['Core qty']}
assert set(sch)=={'T1','T2','T321','T341','T361','L1'}
specs=[]
for pn,part,unit,tier,stock,site,ds in cores:
    refs=[ref for ref,r in sch.items() if r['MPN']==pn]
    n=sum(int(sch[k]['Core qty']) for k in refs)
    assert n==2*len(refs) and tier<=n*5<=stock
    specs.append(dict(References=' '.join(refs),Maker='TDK',MPN=pn,Description=part,Halves_per_board=n,Buy_for_five=n*5,
        Tier=tier,USD_per_half=unit,USD_for_five=money(n*5*D(unit)),Stock_snapshot=stock,Price_date='2026-12-17',Distributor='Mouser US',Listing=site,Datasheet=ds,Status='HOLD - core halves only'))
assert [r['Buy_for_five'] for r in specs]==[20,30,10]
save(bom/'core-prices.csv',specs)
# Keep the conventional assembly lot intact. Magnetic slots represent subassemblies, not SMT placements.
for file in ['SMT-BOM-HOLD.csv','SMT-CPL-HOLD.csv','do-not-fit.csv','quotes-SMT.csv']:
    shutil.copyfile(prior/'review/assembly'/file,bom/file)
for filename in ['population.csv','assembly/secondary-assembly-HOLD.csv']:
    raw=rd(prior/'review'/filename)
    for row in raw:
        ref=row['Reference']
        row.update(Core_halves='',Assembly='')
        if ref in sch:
            p=sch[ref]
            row.update(Process='Magnetic subassembly',Value=p['Value'],MPN=p['MPN'],Core_halves='2',Assembly=p['Magnetic assembly'])
    save(bom/Path(filename).name,raw)
rows=[]
def line(group,refs,part,ident,each,need,buy,unit,lot,status,origin,code='',reserve=''):
    rows.append(dict(Category=group,Refs=refs,Part_or_service=part,MPN_or_ID=ident,Candidate_code=code,
                     Qty_per_board=each,Need_five=need,Budget_buy=buy,Unit_USD=unit,Lot_USD=lot,
                     Extra_reserve_USD=reserve,Price_basis=status,Source=origin,Release='HOLD'))
for r in specs:line('Core halves',r['References'],r['Description'],r['MPN'],r['Halves_per_board'],r['Buy_for_five'],r['Buy_for_five'],r['USD_per_half'],r['USD_for_five'],'Mouser US 2026-12-17, per piece',r['Listing'])
qurl='https://cart.jlcpcb.com/quote'
line('PCB','L1','36.6 x 50 mm spiral, 2 layers, 1 mm, 4.5 oz, ENIG','PB3_L1',24,120,125,'','142.18','JLCPCB dimensional calculator, includes 5 extra',qurl)
unpriced=[
 ('T321 T341','S100','0.100 mm pre-cut nonmagnetic separator, 27.9 x 43.2 mm',2),
 ('T361','S130','0.130 mm pre-cut nonmagnetic separator, 27.9 x 43.2 mm',1),
 ('T2','S175','1.75 mm nonmagnetic separator, 37.5 x 102 mm',1),
 ('T2','T2-SEC','External secondary, insulation, termination, winding and test, excluding ferrite',1),
 ('L1','IL150','0.15 mm slotted dielectric interleaf, open contact edge',23),
 ('L1','JOIN','Series face joints, material and assembly',23),
 ('L1','TAB','Formed and insulated lead, including termination',2),
 ('L1','STACK','Alignment tooling, lamination, inspection and support, per stack',1),
 ('L1 T1 T2 T321 T341 T361','MOUNT','Restraint, insulation, mounting and labor, per assembly',6),
 ('L1 T1 T2 T321 T341 T361','TEST','Magnetic acceptance and HV insulation qualification, per lot','')]
for refs,key,title,each in unpriced:line('RFQ',refs,title,key,each,each*5 if each else 1,'','','','Supplier quote required, blank cost is unknown','../magnetics/README.md')
regular=[r for r in rd(study/'parts.csv') if r['process'] in ('SMT','THT')]
allrefs=[]
pop={r['Reference']:r for r in rd(bom/'population.csv')}
for z in sorted(regular,key=lambda r:-D(r['five_usd'])):
    refs=z['refs'].split();allrefs+=refs
    for ref in refs:assert (pop[ref]['MPN'],pop[ref]['Candidate code'])==(z['mpn'],z['code'])
    n=int(z['qty_five']);m=int(z['minimum'] or 0)
    buy=(n+m-1)//m*m if z['source']=='distributor' else max(n,m) if m else ''
    line(z['process'],z['refs'],pop[refs[0]]['Value'],z['mpn'],len(refs),n,buy,z['unit_usd'],z['five_usd'],z['source']+' / '+z['status']+' / 2026-12-16',S+'plasmabridge-study/parts.csv',z['code'],z['reserve_usd'])
assert len(regular)==92 and len(set(allrefs))==len(allrefs)==311
line('PCB','R3','Main board, panels with rails, 2 oz all layers','PB3',1,5,5,'','502.27','R2 panel web estimate, unchanged copper and profile',S+'PlasmaBridge-R2/review/jlcpcb-quote.csv')
for name,quantity,price,src in [('Top-side processing',1,'250.46','PlasmaBridge-R2/review/assembly-estimate.json'),('Hand soldering setup',1,'3.58','plasmabridge-study/model.py'),('Through-hole joint',260,'0.0164','plasmabridge-study/model.py'),('General QA and auxiliary test',5,'24','plasmabridge-study/model.py')]:
    line('Service','R3',name,'','',quantity,quantity,price,str(quantity*D(price)),'R2 service model, unchanged conventional placement',S+src)
def total(groups):return sum(D(r['Lot_USD']) for r in rows if r['Category'] in groups)
known=total(['Core halves','PCB','SMT','THT','Service'])
reserve=sum(D(z['reserve_usd']) for z in regular)
assert money(total(['Core halves']))=='368.00'
assert money(known)=='2382.54'
assert all(x['Lot_USD']=='' for x in rows if x['Category']=='RFQ')
save(bom/'priced-BOM-HOLD.csv',rows)
save(bom/'unquoted-HOLD.csv',[r for r in rows if r['Category']=='RFQ'])
cost={'currency':'USD','qty':5,'date':'2026-12-17','status':'Incomplete subtotal. Add all RFQ items, freight, duties, tax and other changes.',
'ordinary_materials':money(total(['SMT','THT'])),'panels_with_rails':'502.27','conventional_work_and_QA':money(total(['Service'])),
'cores_only':money(total(['Core halves'])),'winding_PCB_order':'142.18','subtotal_before_RFQ':money(known),'per_board_before_RFQ':money(known/5),
'optional_conventional_stock_reserve':money(reserve),'subtotal_with_stock_reserve_before_RFQ':money(known+reserve),'open_lines':len(unpriced),
'R2_original_unrounded_base_USD':'3163.380545','R3_RFQ_break_even_vs_R2_low':money(D('3163.380545')-known),
'L1_break_even_vs_prior_fitted_allowance':money(D('261.95')-D('48.90')-D('142.18'))}
(bom/'cost-summary.json').write_bytes((json.dumps(cost,indent=2)+'\n').encode())
quote=[('Engineering',8),('Via covering',0),('ENIG',21.90),('Film',.50),('4.5 oz copper',90.80),('Base PCBs',17.10),('Conductive adhesive via process',3.88)]
assert sum(D(str(v)) for _,v in quote)==D('142.18')
save(bom/'winding-fab.csv',[dict(Item=n,USD=money(str(v)),Date='2026-12-17',Qty=125,Dimensions_mm='36.6 x 50',Thickness_mm='1.0',Layers=2,Copper_oz=4.5,Source=qurl) for n,v in quote])
print(cost)
