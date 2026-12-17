"""Reconcile the five-board R4 budget and keep both README cost sections in sync."""
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from collections import Counter
import argparse, csv, json

R4 = Path(__file__).resolve().parents[1]
BOM = R4/'BOM'
R2 = R4.parent/'PlasmaBridge-R2/review'
history = 'https://github.com/jonahsaunders/planar-studio/blob/061f9702609be0f560750dc9caf98eb1c8011e76/examples/'

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def usd(number):
    return format(D(number).quantize(D('.01'),rounding=ROUND_HALF_UP),',.2f')

def total(lines):
    return sum(D(r['Lot_USD']) for r in lines)

def table(header,align,rows):
    return '\n'.join('| '+' | '.join(map(str,row))+' |' for row in [header,align,*rows])

def details(title,body):
    return '<details>\n<summary>'+title+'</summary>\n\n'+body+'\n\n</details>'

ledger=read(BOM/'priced-Renco-HOLD.csv')
prices={r['refs']:r for r in read(R4.parent/'plasmabridge-study/parts.csv') if r['process'] in ['SMT','THT']}
population={r['Reference']:r for r in read(BOM/'Renco-population.csv')}
summary=json.loads((BOM/'cost-summary.json').read_text())
def group(name):
    return [r for r in ledger if r['Category']==name]

smt,tht=group('SMT'),group('THT')
regular=smt+tht
assert len(ledger)==106 and len(smt)==83 and len(tht)==9 and len(prices)==92
assert Counter(r['Process'] for r in population.values())==Counter({'SMT':290,'THT':21,'Finished choke':1,'Magnetic subassembly':5,'DNP':7,'Tooling / chassis / test':29,'Interface land':28})
refs=[k for a in regular for k in a['Refs'].split()]
assert len(refs)==len(set(refs))==311
for a in regular:
    old=prices[a['Refs']]
    need=int(a['Need_five'])
    unit=D(a['Unit_USD'])
    assert need==5*len(a['Refs'].split())==int(old['qty_five'])==5*int(a['Qty_per_board'])
    assert unit==D(old['unit_usd']) and a['MPN_or_ID']==old['mpn']
    for k in a['Refs'].split():
        p=population[k]
        assert p['MPN']==a['MPN_or_ID'] and p['Candidate code']==a['Candidate_code'] and p['Process']==a['Category']
    if old['source']=='S4 proxy':
        expected=need*(unit*D('1.03')+D('.12'))
        assert not a['Budget_buy']
    else:
        m=int(old['minimum'])
        buy=(need+m-1)//m*m if old['source']=='distributor' else max(need,m)
        assert int(a['Budget_buy'])==buy
        expected=max(buy,D('1.03')*need)*unit
    assert expected==D(a['Lot_USD'])==D(old['five_usd']),a['Refs']
    assert D(a['Extra_reserve_USD'])==D(old['reserve_usd'])

magnetic=group('Finished inductor')+group('Core halves')
assert [a['MPN_or_ID'] for a in magnetic]==['RL-1256-6-2200','B66297G0000X187','B66291G0000X187']
for a in magnetic:
    assert int(a['Budget_buy'])==int(a['Need_five'])==5*int(a['Qty_per_board'])
    assert D(a['Unit_USD'])*int(a['Budget_buy'])==D(a['Lot_USD'])
    assert all(population[k]['MPN']==a['MPN_or_ID'] for k in a['Refs'].split())
assert group('RFQ')==read(BOM/'unquoted-HOLD.csv') and len(group('RFQ'))==6
assert all((a['Category']=='RFQ')==(a['Lot_USD']=='') for a in ledger)
assert len(read(BOM/'supplier-review.csv'))==21
fees={list(r.values())[0]:D(r['R2']) for r in read(R2/'jlcpcb-fees.csv')}
bare=fees.pop('Total')
panel=total(group('PCB'))
quotes=read(R2/'jlcpcb-quote.csv')
assert sum(fees.values())==bare==D(quotes[1]['Web USD'])
assert panel==D(quotes[4]['Web USD'])
service={r['Part_or_service']:D(r['Lot_USD']) for r in group('Service')}
rates=json.loads((R2/'assembly-estimate.json').read_text())['usd']
rates={k:D(v) for k,v in rates.items() if k!='rail_panel'}
top=service['Top-side processing']
assert top==sum(rates.values())==D('250.46')
labor=service['Hand soldering setup']+service['Through-hole joint']
qa=service['General QA and auxiliary test']
assert labor==D('3.58')+260*D('0.0164') and qa==5*(18+6)
reserve=sum(D(a['Extra_reserve_USD']) for a in regular)
grand=total([a for a in ledger if a['Category']!='RFQ'])
assert usd(grand).replace(',','')==summary['subtotal_USD_five'] and usd(grand/5)==summary['subtotal_USD_each']

def basis(a):
    row=prices[a['Refs']]
    if row['source']=='S4 catalog':
        return row['status'].capitalize()
    if row['source']=='S4 proxy':
        return 'Older spec' if row['status'].startswith('changed') else 'Allowance'
    return 'DigiKey' if a['Refs'] in ['J122','C324 C325 C344 C345 C364 C365'] else 'LCSC'

def components(items):
    data=[]
    for a in items:
        name=a['MPN_or_ID'].replace('HOLD-spec','MPN pending')
        if a['Part_or_service']!=name:
            name+=' · '+a['Part_or_service']
        status=(basis(a)+' '+a['Candidate_code']).strip()
        data.append([a['Refs'],name,a['Qty_per_board'],a['Need_five'],a['Budget_buy'] or '—',a['Unit_USD'],usd(a['Lot_USD']),status])
    return table(['References','Part or specification','Per PCB','Need','Buy','Unit USD','Lot USD','Basis / code'],
                 ['---','---','---:','---:','---:','---:','---:','---'],data)

def render(prefix):
    dollar = "$"
    a,b,c=magnetic
    entries=[
        ('PCB fabrication',panel,'[JLCPCB R2 panel estimate]('+history+'PlasmaBridge-R2/review/jlcpcb-quote.csv) with two handling rails per board'),
        ('Surface-mount parts',total(smt),'290 placements per board in 83 groups'),
        ('Through-hole parts',total(tht),'21 placements per board in 9 groups'),
        ('Top-side processing',top,'[Standard service estimate]('+history+'PlasmaBridge-R2/review/assembly-estimate.json) including setup, feeders and X-ray'),
        ('Through-hole labor',labor,'One $3.58 setup plus 260 joints at $0.0164'),
        ('L1 finished choke',D(a['Lot_USD']),'5 × $25.25 from [DigiKey]('+a['Source']+')'),
        ('T1 and T2 ferrite',D(b['Lot_USD']),'20 halves × $11.47 from [Mouser]('+b['Source']+')'),
        ('T321, T341 and T361 ferrite',D(c['Lot_USD']),'30 halves × $2.99 from [Mouser]('+c['Source']+')'),
        ('QA and auxiliary test',qa,'[Project allowance]('+history+'PA300ONE-S4/tools/cost_breakdown.py) of $18 + $6 per board')]
    assert sum(v for _,v,_ in entries)==grand
    out=[f"**{dollar}{usd(grand)} for five boards · {dollar}{usd(grand/5)} per board before open quotes.** The December 16–17, 2026 estimate combines the earlier JLCPCB panel price with separate parts, labor and test estimates. Six costs remain open, so the turnkey price is still unknown.",
         f"[Priced BOM]({prefix}BOM/priced-Renco-HOLD.csv) · [Open quotes]({prefix}BOM/unquoted-HOLD.csv) · [Sourcing gaps]({prefix}BOM/supplier-review.csv) · [Calculation]({prefix}source/budget.py) · [Manufacturing tracker](https://github.com/jonahsaunders/planar-studio/issues/44)",
         table(['Cost','Five boards (USD)','Per board (USD)','Basis'],['---','---:','---:','---'],
         [[name,usd(v),usd(v/5),how] for name,v,how in entries]+[['**Priced subtotal**','**'+usd(grand)+'**','**'+usd(grand/5)+'**','**Excludes open quotes**']]),
         "**Largest costs.** Five sets of 311 components cost $991.78. D3–D7 and D201 account for $204.27, and Q201 adds $143.93. Panels and top-side processing together cost $752.73. Those amounts are already in the table. Totals use unrounded values, so displayed rows can differ by a cent.",
         "**Still to quote.** Five boards need 10 S100, 5 S130 and 5 S175 spacers, 5 insulated T2 secondary assemblies, retention and fitting for 30 magnetic assemblies, and one lot of magnetic and high-voltage qualification. Shipping, tax, duties, enclosure, protection equipment, instrumentation and the reactor are also outside this subtotal."]
    board_table=table(['Fabrication charge','Five boards (USD)'],['---','---:'],
        [[k,usd(v)] for k,v in fees.items()]+[['Bare boards',usd(bare)],['Difference with rails',usd(panel-bare)],['**Panels with rails**','**'+usd(panel)+'**']])
    rate_basis=[
        ('setup','Setup','Once'),('stencil','Stencil','Once'),('two_fixtures','Fixtures','2 × $8.21'),
        ('size','Large panel fee','Once for the lot'),('feeders','Feeder loads','83 × $1.53'),
        ('joints_proxy','Estimated joints','862 × 5 × $0.0016'),('Xray_U4_only','U4 X-ray','5 × $1.64'),
        ('pack_estimate','Packing','USD 0.50 + 7,410 cm² × 0.00003')]
    service_table=table(['Top-side processing','Calculation','Lot USD'],['---','---','---:'],
        [[name,formula,usd(rates[k])] for k,name,formula in rate_basis]+[['**Top-side total**','Excludes components and hand soldering','**'+usd(top)+'**']])
    out.append(details('PCB fabrication, assembly and testing fees',f"""The [R2 fee record]({history}PlasmaBridge-R2/review/jlcpcb-fees.csv) covers green, unplated 390 × 370 mm boards, 2.0 mm FR-4, four 2 oz copper layers, ENIG and filled and capped vias. Two 5 mm rails increase each panel to 390 × 380 mm. The rail difference comes from the two calculator totals. R4 needs a new quote for its changed drills and selective via treatment.

{board_table}

{service_table}

The [assembly model]({history}PlasmaBridge-R2/tools/quote_check.py) uses [JLCPCB service rates](https://jlcpcb.com/help/article/pcb-assembly-price). The large-panel charge would add $229.84 if billed per panel instead of once. The 52 through-hole joints per board exclude special lead forming and magnetic installation. The $120 QA allowance covers general and auxiliary checks only."""))
    mags=table(['References','Manufacturer part','Per PCB','Buy for five','Unit USD','Lot USD'],['---','---','---:','---:','---:','---:'],
        [[r['Refs'],'['+maker+' '+r['MPN_or_ID']+']('+r['Source']+')',r['Qty_per_board'],r['Budget_buy'],r['Unit_USD'],usd(r['Lot_USD'])] for r,maker in zip(magnetic,['Renco','TDK','TDK'])]+
        [['**Priced magnetic parts**','','','','','**'+usd(total(magnetic))+'**']])
    out.append(details('L1 and all five transformers by manufacturer part number',mags+f"""

L1 is a complete DigiKey 5594-RL-1256-6-2200-ND choke. Each transformer uses two E halves. The [Mouser snapshot]({prefix}BOM/transformer-core-prices.csv) uses the 10-piece and 25-piece price tiers. PCB fabrication includes the printed windings. The [transformer study]({prefix}magnetics/README.md) describes the spacers and external T2 winding still required."""))
    by_source=[]
    for label,tags in [('Catalog, listed',['Listed']),('Catalog, short',['Short']),('Catalog, preorder',['Preorder']),
                       ('Distributor tiers',['DigiKey','LCSC']),('Earlier allowances',['Allowance','Older spec'])]:
        subset=[x for x in regular if basis(x) in tags]
        by_source.append([label,len(subset),sum(int(x['Qty_per_board']) for x in subset),usd(total(subset))])
    assert sum(r[1] for r in by_source)==92 and sum(r[2] for r in by_source)==311
    source_table=table(['Price source','Groups','Parts per board','Lot USD'],['---','---:','---:','---:'],by_source)
    out.append(details('Price sources, minimum orders and the 3% allowance',f"""The [historical price ledger]({history}plasmabridge-study/parts.csv) and [cost model]({history}plasmabridge-study/model.py) provide the unit prices, minimums and order multiples. The table below groups the same $991.78 of components by pricing method.

{source_table}

- **Need** is the installed quantity for five boards. **Buy** applies the saved order minimum or pack multiple. Listed, short and preorder refer to the [S4 catalog snapshot]({history}PA300ONE-S4/tools/jlcpcb_cost.py). Catalog and distributor costs use the greater of Buy and 103% of Need, multiplied by the unit price. Actual checkout rounding may differ.
- **Distributor prices** use [four saved connector tiers]({history}PlasmaBridge-R2/tools/prices.csv), [J120 from LCSC](https://www.lcsc.com/product-detail/C160354.html) and [Panasonic capacitors from DigiKey](https://www.digikey.com/en/products/detail/panasonic-industry/EEH-ZU1E471P/14114075).
- **Allowance** or **older spec** means a [previous estimate]({history}PA300ONE-S4/review/cost-ledger.csv) was used. The formula is Need × (unit price × 1.03 + $0.12). A dash in Buy indicates no confirmed purchasing quantity. R367 lacks a final part number.
- **Example.** Thirty C6D10170H diodes at $6.6108 each cost 30 × 1.03 × $6.6108 = $204.27. The earlier allowance for C35 and C36 gives 10 × ($5.60 × 1.03 + $0.12) = $58.88.

An optional sourcing reserve of USD {usd(reserve)} brings the subtotal to **USD {usd(grand+reserve)}** before open quotes. It covers positive differences against earlier allowances for short or preorder lines. The [21 placements without assembly codes]({prefix}BOM/supplier-review.csv) already have estimated prices. Seven do-not-fit positions and 57 interface, test and mechanical features carry no separate component price."""))
    for name,items in [('Through-hole parts',tht),('Surface-mount parts',smt)]:
        out.append(details(f"{name} · {len(items)} groups · USD {usd(total(items))} for five",components(items)))
    return '\n\n'.join(out)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='Update the two marked sections')
    parser.add_argument('--root-readme',type=Path,default=R4.parents[1]/'README.md')
    args=parser.parse_args()
    start,end='<!-- R4-BUDGET:START -->','<!-- R4-BUDGET:END -->'
    for path,prefix in [(R4/'README.md',''),(args.root_readme,'examples/PlasmaBridge-R4/')]:
        original=path.read_text(encoding='utf-8')
        assert original.count(start)==original.count(end)==1 and original.index(start)<original.index(end),path
        result=original.split(start)[0]+start+'\n\n'+render(prefix)+'\n\n'+end+original.split(end)[1]
        if args.write:
            path.write_bytes(result.encode('utf-8'))
        elif result!=original:
            raise SystemExit('Stale price section in '+str(path))
    print(f"Verified {len(refs)} placements, {len(regular)} ordinary part groups, 6 RFQs and USD {grand} before rounding.")
