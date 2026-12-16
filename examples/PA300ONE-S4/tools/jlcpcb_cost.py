"""S4 Standard PCBA desk estimate, USD, public listings viewed 2026-12-16.
Read-only by default. --report refreshes review/jlcpcb-parts.md only.
No uploads, purchasing, JLCPCB account operations or fabrication data edits.
"""
from collections import Counter, defaultdict
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from argparse import ArgumentParser
from cost_breakdown import verify_inputs, read, money, TEST, QA, FITTED, PARTS
import json

ROOT=Path(__file__).resolve().parents[1]
# Code, MPN, stock, minimum, break (zero means estimated preorder), USD at 5 boards.
# The last nine entries are review leads for previously uncoded MPNs. They do
# not change the approved vendor list or the assembly files.
CATALOG="""C20427275 C6D10170H 380 1 30 6.6108
C3709880 30KPA350A 0 2 0 4.8099
C415700 IRFP4868PBF 4000 1 10 1.9403
C537484 IPW65R019C7 4 1 1 27.9469
C2863858 ISO7840FDWWR 23 1 1 8.8329
C105188 TLV3201AIDBVR 36360 1 10 0.7478
C5216422 ISO6740FDWR 3441 1 10 2.0641
C473332 UCC27714DR 0 5 0 1.8848
C33297 REF3125AIDBZR 28001 1 10 0.8064
C7836 SN74LVC1G17DBVR 0 67 0 0.1301
C7666 SN74LVC1G08DBVR 214223 1 1 0.0486
C42411118 RP2350A 6269 1 1 1.3082
C3018562 C0805C104K5RACTU 662 129 0 0.0678
C202195 TPS3809I50DBVR 2 1 10 0.6435
C99395 UCC27517DBVR 43140 1 1 0.2974
C5504987 434133025816 1186 1 10 0.8732
C25489 25121WJ047JT4E 184686 1 1 0.0341
C5143397 USB4110-GF-A 14089 1 1 1.3815
C144394 B3B-XH-A(LF)(SN) 311881 1 1 0.0478
C144397 B6B-XH-A(LF)(SN) 29645 1 1 0.0913
C131334 B4B-PH-K-S(LF)(SN) 106376 1 1 0.0409
C160316 B3P-VH(LF)(SN) 37884 1 1 0.0880
C157972 B8B-XH-A(LF)(SN) 39410 1 1 0.1287
C71629 GRM155R71C104KA88D 1211407 1 1 0.0032
C82344 W25Q32JVSSIQ 772 1 1 1.5574
C84376 RC0805FR-0710KL 1884798 1 1 0.0035
C20917 AO3400A 1385629 1 1 0.0781
C51118 AP2112K-3.3TRG1 217 71 0 0.1236
C7661 SN74LVC125ADR 12615 1 1 0.3796
C75398 SN74HC21DR 932 1 1 0.5425
C7621 SN74AHC74DR 2198 1 1 0.4301
C25480 25121WJ022JT4E 23206 1 1 0.0496
C20625731 ABM8-272-T3 6946 1 1 0.3944
C42411119 AOTA-B201610S3R3-101-T 9 31 0 0.2841
C1848 CL31B105KBHNNNE 720742 1 1 0.0494
C77079 GRM21BR71C105KA01L 23072 1 1 0.0523
C77032 GRM1885C1H221JA01D 0 1254 0 0.0069
C19190519 ES2J 784 1 1 0.0219
C5357909 APT1608LSECK/J3-PRV 3182 1 1 0.3276
C17414 0805W8F1002T5E 37913827 1 1 0.0031
C1713483 TNPW120643K0BEEA 0 49 0 0.1777
C14860 CL31B106KAHNNNE 1085068 1 1 0.0639
C82453 GRM155R60J475ME47D 110010 1 1 0.0127
C309604 RC2512FK-0710KL 23475 1 1 0.0651
C1711 CL21B104KBCNNNC 2178896 1 1 0.0087
C22401914 C0805C220J5GACTU 8145 1 1 0.0292
C7519 USBLC6-2SC6 25116 1 1 0.1613
C511349 SS14-E3/5AT 3746 1 1 0.1434
C124205 BAT54WS-7-F 45685 1 1 0.1405
C76950 GRM1555C1H150JA01D 60529 1 1 0.0072
C77026 GRM1885C1H102JA01D 33856 1 1 0.0163
C17513 0805W8F1001T5E 33713885 1 1 0.0028
C99782 RC0603FR-074K7L 8888488 1 1 0.0031
C844681 TNPW08052K00BEEA 861 1 1 0.3339
C95781 RC0805FR-071KL 4284657 1 1 0.0028
C106235 RC0402FR-071KL 7038939 1 1 0.0011
C22548 RC0603FR-071KL 10608766 1 1 0.0036
C45000 GRM188R71C104KA01D 120431 1 1 0.0154
C2167084 C0805C102J5GACTU 626 1 1 0.0624
C138021 RC0402FR-0727RL 9103 2654 0 0.0032
C105580 RC0603FR-075K1L 4672350 1 1 0.0015
C14675 RC0603FR-07100KL 10808608 1 1 0.0018
C137513 RC0805FR-074R7L 163706 1 1 0.0096
C60490 RC0402FR-0710KL 15682718 1 1 0.0011
C138002 RC0402FR-0733RL 3593471 1 1 0.0025
C60485 RC0402JR-070RL 8326099 1 1 0.0024
C114944 RC1206FR-07330RL 186359 1 1 0.0074
C844813 CRCW0805100RFKEAHP 8746 1 1 0.0434
C114549 RC0805FR-07680RL 484864 1 1 0.0045
C114536 RC0805FR-07560RL 94305 1 1 0.0048
C105577 RC0805FR-07100RL 800644 1 1 0.0033
C389351 BAS70-04,215 15790 1 1 0.0659
C1364118 MRS25000C3303FCT00 8 1 1 0.0602
C4168885 CRCW25122R20FKEGHP 28 1 1 1.3440
C2864380 UCC28704DBVR-1 87 1 10 0.8325
C3802366 B32652A3105J000 0 25 0 0.3481
C3796857 B32654A4335J000 0 8 0 1.2210
C3862427 C4532C0G2J103K160KA 0 16 0 0.5462
C501046 STP6N60M2 0 6 0 1.6227
C17252083 VO617A-3X016 0 34 0 0.2563"""
# Engineering, filled vias, large size, ENIG, laminate, black mask, outer and
# inner copper, board, Kelvin, drill class, plated edges, horizontal process, confirmation.
WEB={
 5:"66 34.44 71.40 33.30 6.89 8 80.90 86.79 112.30 26.09 28.48 109.30 5.10 1.05",
 10:"66 52.35 90.40 50.00 10.47 8 128.60 140.49 224.60 35.64 40.41 168.97 6.89 1.05",
 50:"66 195.56 241.80 183.70 39.11 8 510.50 570.14 1123 112.02 135.89 646.35 21.21 1.05",
}
BARE={n:sum(map(D,line.split())) for n,line in WEB.items()}
assert BARE=={5:D('670.04'),10:D('1023.87'),50:D('3854.33')}
RAIL5=D('682.48')-BARE[5]  # 400 x 370, proxy for two 5 mm handling strips
AREA=D('1443')
PASTE=775  # flash count, used as joint proxy
PTH=116    # sum of pin counts for THT population only
CODED=71

def assembly(n,feeders):
    return {
        'Setup':D('25.56'), 'Stencil':D('8.21'),
        'Feeder loads':feeders*D('1.53'),
        'SMT joints':n*PASTE*D('.0016'),
        'THT labor proxy':D('3.58')+n*PTH*D('.0164'),
        'Large PCBA allowance':D('57.46'),
        'U4 X-ray':n*D('1.64' if n<=10 else '.82'),
        'Rigid fixtures':D('16.42' if n<30 else '24.63'),
        'Packing':n*(D('.50')+D('.00003')*AREA),
        'Placement confirmation':D('.45'),
    }

def audit():
    ledger=verify_inputs()
    groups=read('BOM-HOLD.csv')
    cpl=read('CPL-HOLD.csv')
    assert all(r['Layer']=='T' for r in cpl) and len(cpl)==303
    assert {r['Designator'] for r in cpl}=={r['Reference'] for r in ledger.values() if r['Process'] in ('SMT','THT')}
    pins=Counter(r['Pin'].split('.')[0] for r in read('pins.csv'))
    assert sum(pins[r] for r,x in ledger.items() if x['Process']=='THT')==PTH
    summary=json.loads((ROOT/'review'/'summary.json').read_text())
    assert summary['F_paste_flashes']==PASTE and summary['B_paste_flashes']==0
    fields=[s.split() for s in CATALOG.splitlines()]
    listed={x[0] for x in fields[:CODED]}
    assert listed=={r['Code'] for r in ledger.values() if r['Code']}
    new={x[1]:x[0] for x in fields[CODED:]}
    matched=defaultdict(list)
    unpriced=[]
    magnets=[]
    for ref,r in ledger.items():
        if r['Process']=='Custom magnetic':
            magnets.append(r)
        elif r['Process'] in ('SMT','THT'):
            code=r['Code'] or new.get(r['MPN'])
            if code:matched[code].append(r)
            else:unpriced.append(r)
    assert len(matched)==len(fields)==80
    assert len(unpriced)==51 and sum(map(len,matched.values()))==252
    for code,mpn,stock,minimum,tier,price in fields:
        assert all(r['MPN']==mpn for r in matched[code]),(code,mpn)
        assert int(tier)<=max(5*len(matched[code]),int(minimum))
    # A feeder per known SMT code. Reserve one for each unassigned SMT BOM group.
    feeders=len({r['LCSC Part #'] for r in groups if r['Process']=='SMT' and r['LCSC Part #']})
    feeders+=sum(r['Process']=='SMT' and not r['LCSC Part #'] for r in groups)
    assert feeders==80
    return fields,matched,unpriced,magnets,feeders

def run(n,report=False,kit=None,extra=D(0)):
    fields,matched,unpriced,magnets,feeders=audit()
    catalog=reserve=minimums=attrition=D(0)
    counts=Counter()
    lines=[]
    for code,mpn,stock,minimum,tier,price in fields:
        stock,minimum,tier,price=int(stock),int(minimum),int(tier),D(price)
        rows=matched[code]
        need=len(rows)*n
        buy=max(minimum,need)
        # Minimum purchases and the 3% project attrition allowance overlap.
        # Charge the larger, with no credit for residual inventory.
        base=need*price
        moq=(buy-need)*price
        waste=max(D(0),base*D('.03')-moq)
        cost=base+moq+waste
        catalog+=cost
        minimums+=moq
        attrition+=waste
        status='Preorder' if not tier else 'Short' if stock<need else 'Listed'
        counts[status]+=1
        counts['under demand']+=int(stock<need)
        counts['excess buy']+=int(buy>need)
        if status!='Listed':
            project=sum(r[PARTS] for r in rows)*n*D('1.03')
            reserve+=max(D(0),project-cost)
        ref=', '.join(r['Reference'] for r in rows)
        url='https://jlcpcb.com/parts/componentSearch?searchTxt='+code
        lines.append(f'| [{code}]({url}) | {mpn} | {ref} | {need} | {stock} | {minimum} | {tier or "Est."} | {price:.4f} | {money(cost)} | {status} |')
    other=sum(r[PARTS]*D('1.03')+D('.12') for r in unpriced)*n
    magnetic=sum(r[FITTED] for r in magnets)*n
    if kit is not None:
        magnetic+=n*sum((kit-r[PARTS])*D('1.03') for r in magnets if r['Reference'] in ('T321','T341','T361'))
    fees=assembly(n,feeders)
    # Approximate rail premium scales with bare board price for sensitivity runs.
    rail=RAIL5*BARE[n]/BARE[5]
    service=BARE[n]+rail+sum(fees.values())
    material=other+catalog
    pcba=service+material
    test=(TEST+QA)*n
    complete=pcba+magnetic+test+extra
    print(f'\n{n} boards, USD, HOLD')
    print('Counts',dict(counts))
    def display(label,value):
        print(f'{label:28}{money(value/n):>12}{money(value):>14}')
    for k,v in fees.items():display(k,v)
    for k,v in [('Bare PCB',BARE[n]),('Rails',rail),('Assembly fees',sum(fees.values())),
                ('PCB + rails + service',service),('Catalog use',catalog-attrition-minimums),
                ('Minimum order excess',minimums),('Attrition above minima',attrition),
                ('Catalog budget',catalog),('Unpriced parts allowance',other),('Materials',material),
                ('Standard PCBA scope',pcba),('Custom magnetics',magnetic),('Independent testing',test),
                ('Extra lot fees',extra),('Complete board estimate',complete),
                ('Sourcing reserve',reserve),('With reserve',complete+reserve)]:
        display(k,v)
    if report:
        assert n==5
        title=['# S4 component cost check for five cards','',
            'Public JLCPCB listings checked 16 December 2026. Prices in USD. No stock reserved. No parts substituted.',
            '', 'The first 71 codes come from the assembly BOM. The last nine are exact manufacturer-number leads for review. Click a code for the current listing. A listed quantity covers nominal demand only. Short means less than five boards’ demand. Preorder denotes an estimated unit price, even where a page displays some inventory. Stock is a snapshot and may belong to a different sourcing channel.',
            '', 'Lot cost includes the greater of a 3% attrition allowance or minimum purchase excess. This is a budgeting rule, not an order quantity calculated by the vendor. Figures use full precision before rounding. See [scope and fees](../JLCPCB.md).','',
            '| Code | Part | References | Need | Stock | Min | Break | Unit | Lot | Status |',
            '|---|---|---|---:|---:|---:|---:|---:|---:|---|']
        lines+=['',f'**Catalog subtotal for 252 placements per board is ${money(catalog)} for five.**','',
                '## Remaining material allowances','',
                'These 51 placements still need an acceptable supplier and package. The original project allowance includes 3% attrition and $0.12 for each unmatched placement. Assembly labor is counted separately.','',
                '| References | Part or specification | Value | Process | Five cards, USD |','|---|---|---|---|---:|']
        pending={r['Reference']:r for r in unpriced}
        for g in read('BOM-HOLD.csv'):
            names=g['Designator'].split(',')
            if names[0] not in pending:continue
            total=n*sum(pending[ref][PARTS]*D('1.03')+D('.12') for ref in names)
            lines.append(f'| {g["Designator"]} | {g["MPN"]} | {g["Comment"]} | {g["Process"]} | {money(total)} |')
        lines+=['',f'**Unmatched allowance for five cards is ${money(other)}.**','']
        (ROOT/'review/jlcpcb-parts.md').write_text('\n'.join(title+lines),encoding='utf-8')
    return complete,complete+reserve

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--report',action='store_true',help='Regenerate the five-board parts table')
    p.add_argument('--kit',type=D,help='Cost of each complete auxiliary core kit before assembly')
    p.add_argument('--extra-lot',type=D,default=D(0),help='Additional cost for entire lot')
    args=p.parse_args()
    if any(v is not None and (not v.is_finite() or v<0) for v in (args.kit,args.extra_lot)):p.error('Use nonnegative amounts')
    for qty in BARE:run(qty,args.report and qty==5,args.kit,args.extra_lot)
