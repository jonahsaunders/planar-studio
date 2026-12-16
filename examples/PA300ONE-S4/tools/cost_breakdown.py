"""Audit the engineering ledger and run price sensitivities for a five-card lot.
Read-only. No network, purchasing or CAD operations. All amounts are USD.
"""
import argparse
import csv
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QTY = 5
COLUMNS = ('Part USD', 'Attrition and sourcing', 'Placement USD', 'Extended USD')
PARTS, SOURCING, ASSEMBLY, FITTED = COLUMNS
BARE = (D('644.09') + (D('682.48')-D('644.09'))*7800/11500)/QTY
SETUP = D('115.00')
QA = D('18.00')
TEST = D('6.00')
KITS = ('T321', 'T341', 'T361')
# Price checks for this quantity only. See COST.md for the sources and limitations.
RETAIL = {
    'C6D10170H': (('D3', 'D4', 'D5', 'D6', 'D7', 'D201'), D('13.48')),
    'IPW65R019C7': (('Q201',), D('24.86')),
    'IRFP4868PBFAKMA1 candidate': (('Q1', 'Q2', 'Q3', 'Q4'), D('6.68')),
    'Ungapped N87 halves only': (KITS, D('5.82') + D('4.09')),
}

def read(file, folder=ROOT):
    with (folder/'review'/file).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))

def money(value):
    rounded = value.quantize(D('.01'), rounding=ROUND_HALF_UP)
    return f'{rounded:,.2f}'

def check(ok, label):
    if not ok:
        raise ValueError(label)

def verify_inputs():
    rows = [r for r in read('cost-ledger.csv') if r['Board']=='S4']
    ledger = {r['Reference']: r for r in rows}
    pop = read('population.csv')
    check(len(ledger)==len(rows)==len(pop)==363, 'Population count')
    check({p['Reference'] for p in pop}==set(ledger), 'Population references')
    for p in pop:
        r=ledger[p['Reference']]
        check(all(r[f]==p[f] for f in ['Process','Value','MPN']) and r['Code']==p['Candidate code'],p['Reference'])
        for field in COLUMNS:
            r[field]=D(r[field])
        check(r[PARTS]+r[SOURCING]+r[ASSEMBLY]==r[FITTED],p['Reference'])
        if r[PARTS]:
            check(r[SOURCING]==r[PARTS]*D('.03')+(D('.12') if not r['Code'] else 0),p['Reference'])
    refs=[]
    for row in read('BOM-HOLD.csv'):
        names=row['Designator'].split(',')
        check(len(names)==int(row['Qty']),row['Designator'])
        for ref in names:
            check(all(ledger[ref][k]==row[k] for k in ('MPN','Process')),ref)
        refs.extend(names)
    magnets={k for k,r in ledger.items() if r['Process']=='Custom magnetic'}
    check(len(refs)==len(set(refs))==303 and len(magnets)==6, 'Assembly count')
    check(set(refs).isdisjoint(magnets) and set(refs)|magnets=={k for k,r in ledger.items() if r[PARTS]},'Assembly reconciliation')
    check({k for k,r in ledger.items() if r[PARTS] and not r['Code']}=={r['Reference'] for r in read('sourcing-gaps.csv')},'Catalog coverage')
    cost=sum(r[FITTED] for r in rows)+BARE+TEST+QA+SETUP/QTY
    base=next(r for r in read('cost-by-lot.csv') if r['Qty']=='5' and r['Revision']=='S4')
    check(abs(cost*QTY-D(base['Lot USD']))<=D('.0005'), 'S4 lot cost')
    return ledger

def number(s):
    x=D(s)
    if not x.is_finite() or x<0:
        raise ValueError('Use non-negative USD amounts.')
    return x

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spot',action='store_true',help='Use the four illustrative price changes in COST.md')
    parser.add_argument('--kit',type=number,help='Complete material cost of each of the three planar kits')
    parser.add_argument('--part',action='append',default=[],metavar='REF=USD',help='Override a unit material cost, including individual kits')
    parser.add_argument('--bare',type=number,default=BARE,help='PCB fabrication per card')
    parser.add_argument('--extra-lot',type=number,default=D(0),help='Additional board charges for the entire lot')
    parser.add_argument('--external',type=number,help='Additional system costs per card, kept outside the board budget')
    args=parser.parse_args()
    lines=verify_inputs()
    changes={}
    if args.spot:
        for label,(refs,price) in RETAIL.items():
            for ref in refs:
                if ref in KITS:
                    check(lines[ref]['Process']=='Custom magnetic',ref)
                else:
                    expected='IRFP4868PBF' if label.endswith(' candidate') else label
                    check(lines[ref]['MPN']==expected,'Review price against changed MPN '+ref)
            changes.update(dict.fromkeys(refs,price))
    if args.kit is not None:
        changes.update(dict.fromkeys(KITS,args.kit))
    for pair in args.part:
        ref,price=pair.split('=',1)
        check(ref in lines and lines[ref][PARTS]>0, 'Unknown or excluded reference '+ref)
        changes[ref]=number(price)
    for ref,price in changes.items():
        r=lines[ref]
        delta=price-r[PARTS]
        r[PARTS]=price
        r[SOURCING]+=delta*D('.03')
        r[FITTED]+=delta*D('1.03')
    def total(field, select=lambda r: True):
        return sum(r[field] for r in lines.values() if select(r))
    rows=[('Bare board',args.bare),('Materials',total(PARTS)),('Sourcing and attrition',total(SOURCING)),
          ('Assembly',total(ASSEMBLY)),('Auxiliary test',TEST),('Common QA',QA),('Setup',SETUP/QTY),
          ('Additional board charges',args.extra_lot/QTY)]
    card=sum(x for _,x in rows)
    def show(label,value):
        print(f'{label:<35}{money(value):>12}{money(value*QTY):>15}')
    print('USD  /  5 boards  /  HOLD                  Each            Lot')
    for label,value in rows:
        show(label,value)
    show('Board total',card)
    if args.external is not None:
        show('Board plus supplied external costs',card+args.external)
    print('\nIncluded above, except where noted')
    for ref in ('T1','T2','L1',*KITS):
        show(ref,lines[ref][FITTED])
    show('All six magnetics',total(FITTED,lambda r:r['Process']=='Custom magnetic'))
    show('Three auxiliary channels with test',total(FITTED,lambda r:r['Auxiliary']=='1')+TEST)
    show('Missing catalog code',total(FITTED,lambda r:not r['Code']))
    print('\nEngineering estimate. External costs are unknown unless supplied.')
if __name__=='__main__':
    main()
