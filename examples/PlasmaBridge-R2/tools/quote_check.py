"""Reconcile the saved JLCPCB web estimates. No network access or order placement."""
from pathlib import Path
import csv,json
from decimal import Decimal as D,ROUND_HALF_UP
out=Path(__file__).resolve().parents[1]/'review'
def read(name):
    with (out/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))[1:]
def usd(n):return str(D(n).quantize(D('.01'),rounding=ROUND_HALF_UP))
fees=read('jlcpcb-fees.csv')
prices=read('jlcpcb-quote.csv')
for col in range(1,4):
    assert sum(D(row[col]) for row in fees[:-1])==D(fees[-1][col])
assert all(D(a)-D(b)==D(delta) for _,a,b,delta in fees)
assert [p[4] for p in prices[:2]]==fees[-1][1:3]
for date,tag,option,qty,base,unit,delivery,total,notes in prices:
    assert usd(D(base)/int(qty))==unit
    if delivery:assert usd(D(base)+D(delivery))==total
pcba=prices[4]
bom=read('assembly/SMT-BOM-HOLD.csv')
groups={r[3] if r[3] else (r[4],r[0],r[2]) for r in bom}
assert len(groups)==83 and sum(int(r[5]) for r in bom)==290
# Pricing model only. Assume four paste windows correspond to one exposed pad.
assert json.loads((out/'summary.json').read_text())['F_paste_flashes']==865
cost={'rail_panel':D(pcba[4]),'setup':D('25.56'),'stencil':D('8.21'),'two_fixtures':D('16.42'),
      'size':D('57.46'),'feeders':len(groups)*D('1.53'),'joints_proxy':862*5*D('0.0016'),
      'Xray_U4_only':5*D('1.64'),'pack_estimate':D('0.50')+5*390*380*D('0.00003')/100}
result={'usd':{k:usd(v) for k,v in cost.items()},'five_board_subtotal':usd(sum(cost.values())),
        'excluded':'Components, wastage, through-hole labor, magnetics, cable changes, tax, shipping and any supplier adjustments.',
        'method':'Illustrative Standard top-side calculation using 83 feeders, two fixtures, five U4 checks and estimated joints. Not a supplier assembly quote.',
        'reference':'https://jlcpcb.com/help/article/pcb-assembly-price'}
(out/'assembly-estimate.json').write_text(json.dumps(result,indent=2)+'\n')
print('Quote arithmetic checked. Five-board subtotal excluding components and shipping',result['five_board_subtotal'])
