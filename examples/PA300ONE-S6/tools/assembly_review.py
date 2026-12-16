"""Split engineering review lists and draw the six edge-plating callouts from CAM."""
from pathlib import Path
import csv,re,zipfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
base=Path(__file__).resolve().parents[1]
root=base/'review'
out=root/'assembly'
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with (out/p).open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
pop={p['Reference']:p for p in read(root/'population.csv')}
bom=read(root/'BOM-HOLD.csv')
cpl=read(root/'CPL-HOLD.csv')
smt=[r for r in bom if r['Process']=='SMT']
place=[r for r in cpl if pop[r['Designator']]['Process']=='SMT']
post=[p for p in pop.values() if p['Process'] in ('THT','Custom magnetic')]
names=[name for r in smt for name in r['Designator'].split(',')]
assert len(names)==len(set(names))==len(place)==286 and set(names)=={r['Designator'] for r in place}
assert all(r['Layer']=='T' for r in place) and len(post)==31
assert set(names).isdisjoint(p['Reference'] for p in post)
write('SMT-BOM-HOLD.csv',smt)
write('SMT-CPL-HOLD.csv',place)
write('secondary-assembly-HOLD.csv',post)
print('SMT',len(names),'outside SMT',len(post),'open SMT',sum(not pop[n]['Candidate code'] for n in names))
with zipfile.ZipFile(root/'CAM-HOLD.zip') as z:
    profile=z.read('PA300ONE_S6-Edge_Cuts.gbr').decode()
fig=plt.figure(figsize=(13.7,9.0),facecolor='#f6f7f4')
ax=fig.add_axes([.027,.085,.597,.805])
ax.set_aspect('equal');ax.axis('off')
ax.set(xlim=(-16,406),ylim=(-24,395))
navy='#17344a';gold='#cf6507';teal='#026965';red='#a42c2c';gray='#476374'
for x,y,m in re.findall(r'X(-?\d+)Y(-?\d+)D0([12])\*',profile):
    p=(int(x)/1e6,int(y)/1e6)
    if m=='1':ax.plot([cur[0],p[0]],[cur[1],p[1]],lw=1.05,c=navy)
    cur=p
for pos,sign in [(370,1),(0,-1)]:
    for x in [10,105,121,269,285,380]:
        ax.plot([x,x],[pos,pos+sign*7],lw=.7,c=gray)
        ax.text(x,pos+sign*12,str(x),ha='center',va='center',fontsize=9,color=navy)
for row in read(base/'edge-map.csv'):
    y,a,d=[float(row[n+' mm']) for n in ('Y','X1','X2')]
    ax.plot([a,d],[y,y],lw=4.5,c=gold,solid_capstyle='butt')
    ax.text((a+d)/2,y+(-10 if y else 10),str(int(d-a))+' mm',ha='center',va='center',color=gold,fontsize=10,fontweight=700)
for p in read(out/'fiducials.csv'):
    x,y=float(p['Top X mm']),370-float(p['Top Y mm'])
    ax.scatter([x],[y],color=teal,s=28)
ax.text(146,333,'CASE_N',ha='center',fontsize=12,weight=700,color=navy)
ax.text(146,34,'CASE_S',ha='center',fontsize=12,weight=700,color=navy)
ax.scatter(0,0,marker='+',s=105,color=navy)
ax.text(-6,-5,'0',ha='right',va='top',fontsize=9,color=navy)
ax.add_patch(Rectangle((0,324.2),7.7,11.3,fill=False,ec=red,lw=1.35))
ax.annotate('J3   USB-C',xy=(8,330),xytext=(28,314),color=red,fontsize=10,arrowprops=dict(arrowstyle='-',color=red,lw=.9))
def label(x,y,s,pt,color=navy,bold=False):
    fig.text(x,y,s,va='top',fontsize=pt,color=color,weight='bold' if bold else 'normal',linespacing=1.48)
label(.054,.952,'PA300ONE   /   S6      Selective edge plating',22,bold=True)
label(.675,.943,'ENGINEERING HOLD',13,red,True)
label(.665,.852,'01    Finish',14,navy,True)
label(.665,.802,'Plate only the six orange sidewalls.\nENIG finish on both long edges.\nNo plating on internal windows,\ncorner bevels or remaining edges.',11,gray)
label(.665,.629,'02    Endpoints in mm',14,navy,True)
label(.665,.578,'Both Y = 0 and Y = 370\nX = 10–105, 121–269, 285–380\nEach edge totals 338 mm of plating.\nKeep both 16 mm gaps open.',11,gray)
label(.665,.412,'03    Panel review',14,navy,True)
label(.665,.362,'Three teal fiducials mark the top face.\nReserve J3 mating clearance. Review\ntabs, rails and fixture locations before\nreleasing the panel drawing.',11,gray)
label(.665,.196,'390 × 370 mm    /    2.0 mm thick',12,teal,True)
label(.665,.149,'Top view, X right, Y up. The origin is\nthe lower-left bounding-box corner.',10,gray)
label(.054,.053,'PROFILE FROM EDGE.CUTS      /      COORDINATES FROM EDGE-MAP.CSV      /      MARKERS ENLARGED FOR REVIEW',8.7,gray,True)
fig.savefig(out/'plating-map.png',dpi=165)
plt.close(fig)
