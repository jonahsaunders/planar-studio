"""JLCPCB BOM and placement for the surface-mount parts, a pin-1 list for the placement preview, and the shopping list for the parts soldered by hand."""
import csv,sys
from parts import P,T
import board
pos,out=sys.argv[1:3];rows=list(csv.DictReader(open(pos)));N='PlasmaBridge_AC120'
key=lambda r:(''.join(c for c in r if c.isalpha()),int(''.join(c for c in r if c.isdigit())))
J,Hd={},{}
for r,t in P.items():
    if T[t][5]=='J': J.setdefault(t,[]).append(r)
    elif T[t][5]=='H': Hd.setdefault(t,[]).append(r)
def wr(f,g,head,row):
    with open(f'{out}/{N}-{f}.csv','w',newline='') as h:
        w=csv.writer(h);w.writerow(head)
        for t,L in sorted(g.items(),key=lambda x:key(sorted(x[1],key=key)[0])): L.sort(key=key);w.writerow(row(t,L))
wr('BOM',J,['Comment','Designator','Footprint','JLCPCB Part #','Manufacturer Part','Qty'],lambda t,L:[T[t][1],','.join(L),T[t][2],T[t][3],T[t][4],len(L)])
wr('hand-solder',Hd,['Part','Designator','Qty','LCSC (where one was found)','Buy'],lambda t,L:[T[t][1],','.join(L),len(L),T[t][3],T[t][4]])
smd={r for L in J.values() for r in L};n=0
with open(f'{out}/{N}-CPL.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for r in sorted(rows,key=lambda r:key(r['Ref'])):
        if r['Ref'] in smd: w.writerow([r['Ref'],r['PosX'],r['PosY'],'T' if r['Side']=='top' else 'B',r['Rot']]);n+=1
b=board.Board();b.load(None)
with open(out+'/pin1-check.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['Designator','Part','Pin 1 is (from part centre)','Pin 1 net'])
    for r in sorted((r for r in smd if r[0] in 'DUQT'),key=key):
        ps=[p for p in b.pads if p['ref']==r and p['num']];p1=next(p for p in ps if p['num']=='1');cx=(min(p['x'] for p in ps)+max(p['x'] for p in ps))/2;cy=(min(p['y'] for p in ps)+max(p['y'] for p in ps))/2;dx,dy=p1['x']-cx,p1['y']-cy
        w.writerow([r,T[P[r]][4],' '.join(x for x in(('left' if dx<-.3 else 'right' if dx>.3 else ''),('up' if dy<-.3 else 'down' if dy>.3 else '')) if x),board.INV.get(p1['net'],p1['net'])])
print(len(J),'BOM lines',len(smd),'parts',n,'placements; not placed:',sorted(smd-{r['Ref'] for r in rows}));print('hand solder:',len(Hd),'lines',sum(map(len,Hd.values())),'parts')
