#!/usr/bin/env python3
"""What the board costs, line by line, from production/*.csv and prices.csv. cost.py [boards assembled]"""
import csv,sys
P={r['key']:r for r in csv.DictReader(open('prices.csv'))}
BARE=[('Engineering fee',25.00),('Board, 180 x 128 mm, 4 layers, 1.6 mm',14.30),('1 oz inner copper instead of 0.5 oz',17.49)]     # JLCPCB quote page, 5 pcs, leaded HASL
CORE=[('TDK B66291G ELP43 half (DigiKey list)',5.97),('TDK B66291K I43 plate (DigiKey list)',7.49)]
EST=[('5 x 20 mm T10AH fuse',.75),('Heatsink 30 x 40 mm for D4 to D7, with insulating pad',2.5),('Gap pads and polyimide film for the core',2.5),('Heatsink for BR1',3.0),('60 mm 12 V fan',5.0),('80 C thermostat',1.0),('Fused IEC inlet with filter and switch',6.0)]
def run(n,show):
    def price(k,q): r=P[k if k in P else 'R0603'];return float(r['usd10'] if q>=10 else r['usd1']),r
    smt=[];ext=0;joints=0
    for r in csv.DictReader(open('../production/PlasmaBridge_AC120-BOM.csv')):
        q=int(r['Qty'])*n;u,p=price(r['JLCPCB Part #'],q);buy=q+(10 if u<.1 else 0);smt.append((r['Comment'],r['Designator'],int(r['Qty']),u,u*buy/n));ext+=int(p['ext'])
    hand=[]
    for r in csv.DictReader(open('../production/PlasmaBridge_AC120-hand-solder.csv')):
        k=r['LCSC (where one was found)']
        if k: q=int(r['Qty'])*n;u,_=price(k,q);hand.append((r['Part'],r['Designator'],int(r['Qty']),u,u*int(r['Qty'])))
    fee=[('Setup',8.18),('Stencil',1.53),(f'{ext} Extended part types at 3.07',ext*3.07),('Joints, about 450 per board at 0.0016',.0016*450*n)]
    S=lambda L:sum(x[-1] for x in L)
    if show:
        for t,L in(('SMT',smt),('HAND',hand)):
            print(f'-- {t}, per board, at the {n}-board quantity')
            for c,d,q,u,x in sorted(L,key=lambda x:-x[-1]): print(f'{x:7.2f}  {q:2d} x {u:.4f}  {c}  {d}')
    tot=S(BARE)+S(fee)+n*(S(smt)+S(hand)+S(CORE)+S(EST))
    print(f'{n} assembled: bare boards {S(BARE):.2f} | assembly fees {S(fee):.2f} ({", ".join(f"{a} {b:.2f}" for a,b in fee)}) | SMT parts {n*S(smt):.2f} ({S(smt):.2f} each) | hand parts {n*S(hand):.2f} ({S(hand):.2f}) | core {n*S(CORE):.2f} | estimated extras {n*S(EST):.2f} | total {tot:.2f}, {tot/n:.2f} each')
    if n==2: one=S(BARE)+S(fee)+n*S(smt)+S(hand)+S(CORE)+S(EST);print(f'2 assembled (the minimum), 1 finished with hand parts, core and extras: {one:.2f}; {S(BARE)+S(fee):.2f} of it is spent before the first part')
    return tot
run(2,True);run(5,False)
