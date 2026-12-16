"""Make a review figure from simulation results. No drawing or marketing voltages substituted."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from pathlib import Path
import csv,json
import numpy as np
root=Path(__file__).resolve().parent
read=lambda f:list(csv.DictReader((root/f).open()))
signal=np.genfromtxt(root/'selected.csv',delimiter=',',names=True)
m=json.loads((root/'selected.json').read_text())
cols=read('lowbank-corners.csv')
fg='#e9f1fc'; dim='#a8bed4'; grid='#324150'; bg='#0d1621'; mint='#6ce6c8'; gold='#ffd27a'; red='#ff937d'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.facecolor':bg,'axes.labelcolor':dim,'xtick.color':dim,'ytick.color':dim,'axes.edgecolor':grid,'text.color':fg,'axes.titleweight':'bold'})
fig,axes=plt.subplots(2,2,figsize=(14.7,9.4),facecolor=bg)
fig.subplots_adjust(left=.076,right=.967,top=.81,bottom=.125,hspace=.58,wspace=.24)
fig.text(.055,.937,'PA300ONE   /   S1',size=12,color=mint,weight='bold')
fig.text(.947,.937,'SIMULATION ONLY    /    ENGINEERING HOLD',ha='right',size=11,color=red,weight='bold')
fig.text(.055,.875,'Ignition pulse and transfer limits',size=25,weight='bold')
for a in axes.ravel():
    a.spines[['top','right']].set_visible(False)
    a.grid(True,axis='y',color=grid,linewidth=.65)
    a.set_axisbelow(True);a.tick_params(length=0,pad=6)
def title(a,text):
    a.set_title(text,loc='left',pad=14,size=14)
a=axes[0,0]
title(a,'01    Nominal open-gap pulse')
t=signal['time_s']*1e6
a.plot(t,signal['head_V']/1000,c=mint,lw=2)
a.set(xlim=(0,13),ylim=(-2.5,10.5),xlabel='Time (\u00b5s)',ylabel='Terminal voltage (kV)')
a.axhline(6,color=gold,lw=1,ls='--')
a.text(4.1,8.23,f"{m['nominal']['peak_V']/1000:.2f} kV peak   /   {m['nominal']['hot_us_above_6k']:.3f} \u00b5s above 6 kV",color=mint)
a.text(9.5,6.35,'6 kV target',color=gold)
a=axes[0,1]
title(a,'02    Sensitivity to terminal capacitance')
a.axhspan(6,10,color=mint,alpha=.085)
a.axhline(6,color=gold,lw=1,ls='--');a.axhline(10,color=gold,lw=1,ls='--')
for x in sorted(set(int(c['c']) for c in cols)):
    ds=[float(c['peak_V'])/1000 for c in cols if int(c['c'])==x]
    a.vlines(x,min(ds),max(ds),color=mint,lw=2)
    a.scatter([x]*3,[min(ds),np.median(ds),max(ds)],s=[30,50,30],c=[red if min(ds)<6 else mint,fg,mint],zorder=4)
a.set(xlim=(5,325),ylim=(5.3,10.3),xticks=[30,60,100,150,200,300],xlabel='Lumped load (pF)',ylabel='Peak range (kV)')
a.text(15,5.55,'5 of 972 cases below target',color=red)
a=axes[1,0]
title(a,'03    Switch stress at early cutoff')
for has,c,y in [('False',red,665),('True',mint,412)]:
    d=sorted([i for i in read('clamp.csv') if i['snubber']==has and i['snubber_nH']=='12'],key=lambda r:float(r['package_nH']))
    a.plot([float(q['package_nH']) for q in d],[float(q['vds_V']) for q in d],c=c,marker='o',lw=2,label='With RC network' if has=='True' else 'Without RC network')
a.axhline(650,color=gold,ls='--',lw=1)
a.set(xticks=[2,5,10],xlabel='Assumed inductance per package lead (nH)',ylabel='Peak drain–source voltage (V)',ylim=(210,850))
a.legend(frameon=False,ncol=2,loc='lower left',fontsize=10)
a.text(8.8,592,'650 V',color=gold)
a=axes[1,1]
title(a,'04    Transfer into ideal resistors')
for filename,col,legend in [('transfer-low.csv',mint,'Reduced bank'),('transfer.csv',red,'Initial screen')]:
    rows=read(filename)
    vs=sorted(set(float(r['bank_initial_V']) for r in rows))
    ys=[max(float(r['peak_period_W']) for r in rows if float(r['bank_initial_V'])==v) for v in vs]
    a.plot(vs,ys,c=col,marker='o',lw=2,label=legend)
a.axhline(300,color=gold,ls='--',lw=1)
a.set(xticks=[100,120,140,180,230,300],xlabel='Initial bank voltage (V)',ylabel='Worst cycle average (W)',ylim=(170,780))
a.text(265,322,'300 W',color=gold);a.legend(frameon=False,loc='upper left',fontsize=10)
fig.text(.055,.043,'The pulse and transfer models are separate. Neither establishes breakdown, sustained plasma, insulation strength or hardware safety.',color=dim,size=11)
fig.savefig(root.parent/'review/results.png',dpi=145)
