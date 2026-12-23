"""BOM and placement in JLCPCB's column layout, plus a pin-1 list for the placement preview."""
import csv,sys
from parts import P,T
from place import H
pos,out=sys.argv[1:3];rows=list(csv.DictReader(open(pos)));have={r['Ref'] for r in rows}
g={}
for r,t in P.items():
    if T[t][3]: g.setdefault(t,[]).append(r)
key=lambda r:(''.join(c for c in r if c.isalpha()),int(''.join(c for c in r if c.isdigit())))
with open(out+'/PlasmaBridge_R5-BOM.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['Comment','Designator','Footprint','JLCPCB Part #','Manufacturer Part','Qty'])
    for t,L in sorted(g.items(),key=lambda x:key(sorted(x[1],key=key)[0])): L.sort(key=key);w.writerow([T[t][1],','.join(L),T[t][2],T[t][3],T[t][4],len(L)])
import board;b=board.Board();b.load(None)
def mid(r):   # through-hole footprints have their origin on pin 1; the placement file wants the middle
    ps=[p for p in b.pads if p['ref']==r['Ref'] and p['kind']=='thru_hole']
    if not ps: return r['PosX'],r['PosY']
    X=[p['x'] for p in ps];Y=[p['y'] for p in ps];return f'{(min(X)+max(X))/2:.4f}',f'{-(min(Y)+max(Y))/2:.4f}'
n=0
with open(out+'/PlasmaBridge_R5-CPL.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for r in sorted(rows,key=lambda r:key(r['Ref'])):
        if T[P[r['Ref']]][3]: w.writerow([r['Ref'],*mid(r),'T' if r['Side']=='top' else 'B',r['Rot']]);n+=1
miss=[r for L in g.values() for r in L if r not in have]
polar=('D','U','Q','PS','K','BR','T2','C1','C2','J')
with open(out+'/pin1-check.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['Designator','Part','Pin 1 is (from part centre)','Pin 1 net'])
    for r in sorted((r for r in have if ''.join(c for c in r if c.isalpha()) in('D','U','Q','PS','K','J','Y') or r in('C1','C2','T2')),key=key):
        ps=[p for p in b.pads if p['ref']==r and p['num']];p1=next((p for p in ps if p['num'] in('1','11','A1')),None)
        if r=='K1': p1=next(p for p in ps if p['num']=='A1')
        cx=(min(p['x'] for p in ps)+max(p['x'] for p in ps))/2;cy=(min(p['y'] for p in ps)+max(p['y'] for p in ps))/2;dx,dy=p1['x']-cx,p1['y']-cy
        s=' '.join(x for x in(('left' if dx<-.3 else 'right' if dx>.3 else ''),('up' if dy<-.3 else 'down' if dy>.3 else '')) if x);w.writerow([r,T[P[r]][4],s,board.INV.get(p1['net'],p1['net'])])
print(len(g),'BOM lines',sum(map(len,g.values())),'parts',n,'placements; not in placement file:',miss)
