"""Generate the exact top-view registration and sidewall map using KiCad 10 Python."""
import pcbnew as k
from review import readcsv,ROOT
from xml.sax.saxutils import escape
board=k.LoadBoard(str(ROOT/'PA300ONE_S2.kicad_pcb'))
gold='#ffc756'
mint='#63e2c0'
blue='#70bafa'
red='#ff9972'
white='#f1f5fc'
light='#b7c9d9'
base='#0d1520'
g=['<svg xmlns="http://www.w3.org/2000/svg" width="1644" height="1650" viewBox="-32 -61 548 550">',
   '<rect x="-32" y="-61" width="548" height="550" fill="#0d1520"/>']
def line(x,y,u,v,color,w=.42):
    g.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{color}" stroke-width="{w}"/>')
def label(x,y,s,color=white,h=5,align='middle',bold=500):
    g.append(f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" text-anchor="{align}" font-size="{h}" font-weight="{bold}" fill="{color}">{escape(s)}</text>')
def circle(x,y,r,c):
    g.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
label(-10,-41,'PA300ONE    /    Sidewalls and via fences',white,10.5,'start',700)
label(494,-41,'S2     /     REVIEW ONLY',red,5,'end',700)
label(-10,-28,'TOP VIEW      •      484 × 410 mm      •      Lower-left datum      •      ENIG on the six highlighted spans only',light,5,'start')
line(-10,-22,494,-22,'#364c64')
label(0,-7,'N',gold,4.6)
label(0,424,'S',gold,4.6)
for i in range(20,484,20):line(i,1,i,409,'#1d303e',.28)
for i in range(20,410,20):line(1,i,483,i,'#1d303e',.28)
for d in board.GetDrawings():
    if d.GetLayer()==k.Edge_Cuts:line(*k.ToMM(d.GetStart()),*k.ToMM(d.GetEnd()),light,.64)
for f in board.GetFootprints():
    for p in f.Pads():
        x,y=k.ToMM(p.GetPosition())
        if 0<x<484 and 0<y<410:
            a,b=k.ToMM(p.GetSize())
            circle(x,y,min(3,max(.37,min(a,b)/2)),'#354962')
            if p.GetDrillSize().x:circle(x,y,k.ToMM(p.GetDrillSize().x)/2,base)
for t in board.FindFootprintByReference('T2').GraphicalItems():
    if t.GetLayer()==k.F_Cu:line(*k.ToMM(t.GetStart()),*k.ToMM(t.GetEnd()),'#ad7351',k.ToMM(t.GetWidth()))
for row in readcsv(ROOT/'edge-map.csv'):
    left,right,y=(int(row[k]) for k in ('X1 mm','X2 mm','Y mm'))
    y=410-y
    line(left,y,right,y,gold,3)
    for x in (left,right):
        sign=1 if y else -1
        line(x,y+2*sign,x,y+5*sign,gold,.4)
        label(x,y+10*sign+1.8,str(x),gold,4.8)
    label((left+right)/2,422 if y else -8,str(right-left)+' mm',light,4.5)
for f in readcsv(ROOT/'fences.csv'):
    x=float(f['X mm'])
    y=410-float(f['Y mm'])
    color=dict(D=mint,P=blue,S=red)[f['ID'][0]]
    circle(x,y,.94,color)
    circle(x,y,.27,base)
for x,y,s in [(23,111,'USB / RP2350'),(99,20,'BRIDGE'),(224,59,'T1'),(348,44,'RECTIFIER'),(436,44,'CHOKE'),(99,160,'AUXILIARIES'),(270,149,'CONTACTS'),(331,149,'GUARD'),(420,149,'SENSE'),(398,304,'T2'),(398,348,'PRINTED PRIMARY'),(170,332,'EDGE LOGIC'),(298,354,'DISCHARGE CELL'),(42,145,'U201')]:
    label(x,y,s,light,4.8,'middle',700)
for x,y,s in [(32,62,'D1'),(20,99,'D2'),(56,48,'P1'),(44,104,'P2'),(61,94,'P5'),(195,177,'P6'),(216,177,'P7'),(221,335,'P8'),(239,335,'P9'),(359,180,'P3'),(359,216,'P4'),(387,180,'S3'),(387,216,'S4')]:
    label(x,y,s,dict(D=mint,P=blue,S=red)[s[0]],4.6,'middle',700)
label(224,102,'UNPLATED SLOTS',white,4.1)
label(220,201,'01    /    S2',light,6)
label(-6,137,'Y',light,5,'end')
label(491,411,'X',light,5,'start')
label(-6,411,'0',light,4.6,'end')
label(-6,2,'410',light,4.6,'end')
line(-10,431,494,431,'#364c64')
for x,c,s in [(1,mint,'22    DGND'),(114,blue,'144    PRI_GND'),(245,red,'16    SEC_GND'),(386,gold,'6    ENIG spans')]:
    circle(x,445,2,c)
    label(x+6,447,s,white,6.1,'start',700)
label(-2,462,'Via symbols enlarged for legibility. Nominal 0.85 mm land, 0.40 mm drill, 2.5 mm pitch. Keep returns separate.',light,5,'start')
label(-2,474,'Leave short ends, bevels, tab gaps and all internal slots unplated. Confirm the plating process and panel plan with the supplier.',light,4.7,'start')
(ROOT/'review/edge-map.svg').write_text('\n'.join(g+['</svg>'])+'\n',encoding='utf8')
