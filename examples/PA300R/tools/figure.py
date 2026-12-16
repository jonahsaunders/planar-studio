"""Redraw the review figure with matplotlib. Reads the numeric screen and ngspice CSV."""
from pathlib import Path
import csv,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter
root=Path(__file__).resolve().parents[1]
stats=json.loads((root/'checks.json').read_text())
with (root/'simulation'/'response.csv').open() as stream:rows=list(csv.DictReader(stream))
paper='#eff2f4';ink='#142331';gray='#466172';gold='#ffd163';navy='#152534'
red='#a23b2d';purple='#904f8d';teal='#00766f';blue='#1b5c9b';white='#ffffff'
fig=plt.figure(figsize=(14,10),dpi=144,facecolor=paper)
def rect(x,y,w,h,c):fig.add_artist(Rectangle((x/1400,1-(y+h)/1000),w/1400,h/1000,fc=c,ec='none',zorder=-1))
def t(x,y,v,s=12,c=ink,w='normal',align='left',mono=False):
    fig.text(x/1400,1-y/1000,v,fontsize=s,color=c,ha=align,weight=w,family='DejaVu Sans Mono' if mono else 'DejaVu Sans')
rect(0,0,1400,95,navy)
t(54,61,'PA300R',27,white,'bold');t(252,56,'DC SOURCE INTERFACE     /     SYSTEM STUDY',13,gold,mono=True)
t(1346,56,'R0    ·    ENGINEERING HOLD',12,white,'bold','right')
t(54,146,'Power path under consideration',20,ink,'bold')
def part(x,y,width,tag,title,note,color):
    rect(x,y,width,123,white);rect(x,y,width,4,color)
    t(x+18,y+34,tag,10,color,'bold',mono=True)
    t(x+18,y+67,title,14,ink,'bold')
    for j,q in enumerate(note):t(x+18,y+92+19*j,q,10,gray)
part(54,171,269,'FACILITY','120 V AC outlet',['Grounded equipment power','Cabinet protection pending'],gray)
part(372,171,301,'COMMERCIAL CANDIDATE','GENH300-2.5',['Programmable DC source','Static load study only'],blue)
part(725,171,285,'REQUIRED  /  OPEN','Energy control',['Independent interruption','Discharge and fault feedback'],red)
part(1061,171,285,'REQUIRED  /  OPEN','Reactor assembly',['Matched ignition and handover','Process and gas containment'],red)
for x in [347,699,1035]:t(x,240,'→' if x!=1035 else '×',21,gray if x==347 else red,'bold','center')
t(55,344,'What R0 implements',19,ink,'bold')
rect(54,370,1292,89,navy)
for x,title,subtitle in [(76,'01    Request simulator','0–2.5 V reference range'),(424,'02    PA300R circuit','Dual analog gain stages'),(778,'03    Port model','0–5 V command and return'),(1119,'04    Capture','Buffered half scale')]:
    t(x,404,title,12,gold,'bold');t(x,433,subtitle,10.8,white)
for x in [374,721,1065]:t(x,425,'↔' if x==721 else '→',18,white,'bold','center')
t(54,490,'The signal model ends at a simulator. There is no live connection to the power path.',12,red,'bold')
rect(54,525,630,373,white);rect(715,525,631,373,white)
t(78,565,'Calculated output into a fixed resistor',14,ink,'bold')
t(739,565,'Simulated low-voltage step response',14,ink,'bold')
def axes(x,w):
    ax=fig.add_axes([x/1400,.172,w/1400,.19])
    for name,sp in ax.spines.items():sp.set_visible(False)
    ax.grid(axis='y',color='#d5dfe4');ax.set_axisbelow(True)
    ax.tick_params(labelsize=9,colors=gray,length=0,pad=7)
    return ax
L=axes(118,530);R=axes(769,542)
v,i=[stats['limit_model'][k]['equivalent_limit'] for k in 'VI']
ohms=sorted([r for r in range(1,401)]+[v/i])
L.plot(ohms,[min(v*v/r,i*i*r) for r in ohms],lw=2.7,c=teal)
L.set(xlim=(0,400),ylim=(0,320),xticks=[0,68,150,200,270,350,400],yticks=[0,100,200,300])
L.axhline(300,ls='--',lw=1,c=red);L.text(6,270,'300 W target',fontsize=9,color=red)
for n in (68,270):
    y=min(v*v/n,i*i*n);L.scatter([n],[y],c=navy,s=28,zorder=3)
    L.annotate(f'{y:.1f} W',(n,y),xytext=((-22,17) if n==68 else (7,8)),textcoords='offset points',fontsize=10,color=ink)
L.set_xlabel('Resistance (Ω)',color=gray,labelpad=8)
t(78,603,'Nominal request limits    /    Peak product 262.1 W',10.5,teal)
for k,(name,title,color) in enumerate([('vprog','V request',blue),('iprog','I request',purple),('vadc','V return',teal),('iadc','I return',red)]):
    R.plot([float(q['time_us'])/1000 for q in rows],[float(q[name+'_V']) for q in rows],lw=2.0,c=color)
    t(739+k*144,603,title,10.4,color,'bold')
R.set(xlim=(0,2),ylim=(0,5),xticks=[0,.5,1,1.5,2],yticks=[0,1,2,3,4,5])
R.set_xlabel('Time (ms)',color=gray,labelpad=8)
R.yaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x:.0f} V'))
t(54,942,'STATIC DC AND LINEAR SIGNAL MODELS ONLY',11,gray,'bold',mono=True)
t(54,973,'The plots do not describe an arc, a safe operating area or measured hardware. No fabrication or power release.',11,ink)
fig.savefig(root/'system.png',dpi=148)
if __name__=='__main__' and '--proof' in __import__('sys').argv:fig.savefig('work/small.png',dpi=78)
