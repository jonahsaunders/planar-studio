from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os,numpy as np,csv,json
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
os.chdir(Path(__file__).resolve().parents[1])
def read(f):return np.genfromtxt('analysis/'+f+'.csv',names=True,delimiter=',')
navy='#122f3d'; teal='#007368';red='#ae451f';gold='#cf8b17';gray='#52707b'
plt.rcParams.update({'font.size':10,'axes.edgecolor':'#c6d6d3','axes.spines.right':False,'axes.spines.top':False,'text.color':navy,'axes.labelcolor':navy,'xtick.color':gray,'ytick.color':gray,'axes.titleweight':'bold'})
geom=json.load(open('analysis/winding.json'))
fig,axs=plt.subplots(2,2,figsize=(9.3,5.3),layout='constrained')
for ax,(name,n,mt) in zip(axs.ravel(),[('SW_A','L1   /   Primary A',teal),('SW_B','L2   /   Primary B',teal),('SEC_B','L3   /   Secondary B',navy),('SEC_A','L4   /   Secondary A',navy)]):
 a,b=zip(*geom[name]['points'])
 ax.set(xlim=(140,308),ylim=(121,39));ax.set_aspect('equal');ax.axis('off')
 ax.set_title(n,loc='left',pad=3,fontsize=11)
 ax.plot(a,b,lw=geom[name]['width']*1.85,color=mt,solid_capstyle='round')
 ax.scatter([a[0],a[-1]],[b[0],b[-1]],s=24,color=gold,zorder=6)
 ax.add_patch(Rectangle((203.5,71.5),41,17,fc='#e8ece9',ec=gray,lw=.7,ls='--'))
 ax.text(224,80,'POST',size=8,color=gray,ha='center',va='center')
for a in axs.ravel():a.set_facecolor('white')
fig.savefig('documents/windings.png',dpi=205);plt.close()
def frame(ax,title,y,x,legend=True):
 ax.set_title(title,loc='left',pad=7,fontsize=11)
 ax.set(xlabel=x,ylabel=y);ax.grid(axis='y',color='#e0e9e5');ax.set_axisbelow(True)
 if legend:ax.legend(frameon=False,fontsize=8.8,loc='best')
fig,axes=plt.subplots(1,2,figsize=(11,2.9),layout='constrained')
a=read('extinction-wave')
for n,c,l in [(0,red,'Without D8'),(1,teal,'With D8')]:
 z=a[a['D8']==n];axes[0].plot(z['us'],z['v'],label=l,color=c,lw=2.1)
axes[0].axhline(340,color=navy,ls=':',lw=1.35);axes[0].set_xlim(0,52)
frame(axes[0],'Arc opens at 103 V and 3.12 A','Modeled voltage (V)','Time after interruption (µs)')
a=read('heat')
for k,c in [(.18,teal),(.35,red)]:
 z=a[(a['plate_K_W']==k)&(a['Eoss_uJ']==12)&(a['I_A']==12)]
 axes[1].plot(z['overlap_ns'],z['Tj_C'],label=str(k)+' K/W',color=c,linewidth=2.1,marker='o')
axes[1].axhline(125,color=navy,ls=':',lw=1.35)
frame(axes[1],'Junction temperature at 40 °C inlet','Estimated junction (°C)','Combined transition overlap (ns)')
fig.savefig('documents/fault-thermal.png',dpi=210);plt.close()
fig,axes=plt.subplots(1,2,figsize=(11,2.9),layout='constrained')
a=read('waveform')
for r,c in [(34,teal),(68,navy),(270,gold),(375,red)]:
 z=a[a['R']==r];axes[0].plot(z['us'],z['IL'],label=str(r)+' Ω',color=c,lw=2.0)
axes[0].set_xlim(0,3.85);axes[0].set_ylim(.55,3.3);axes[0].legend(loc='center',bbox_to_anchor=(.48,.51),frameon=False,ncol=4,columnspacing=.9,handlelength=1,fontsize=8)
frame(axes[0],'Choke current over one rectified period','Current (A)','Time (µs)',False)
a=read('loop-response')
for k,c in [(12,red),(32,teal)]:
 z=a[(a['Kp']==k)&(a['neg_slope']==-25)]
 axes[1].plot(z['ms'],z['IL_A'],label='PI '+('A' if k==12 else 'B'),color=c,lw=1.8)
axes[1].plot(z['ms'],z['request_A'],ls=':',color=navy,label='Request');axes[1].set(xlim=(0,3),ylim=(1.49,1.94))
frame(axes[1],'Example arc with −25 Ω incremental slope','Choke current (A)','Time (ms)')
fig.savefig('documents/load.png',dpi=210);plt.close()
# B2 independent screens. Display high-current source-fed peak and finite bootstrap recharge.
fig,axes=plt.subplots(1,2,figsize=(11,3.04),layout='constrained')
a=read('driven-ringing')
for mult,color in [(1,navy),(2,gold),(3,red)]:
 z=a[(a['Ipri']==11.32)&(a['Rseries']==0)&(a['leakX']==mult)]
 axes[0].plot(z['pF'],z['peak_V'],marker='o',lw=1.7,label=str(mult)+'× leakage',color=color)
axes[0].axhline(1700,color=teal,ls='--',lw=1.4,label='Diode rating')
axes[0].set_xscale('log');axes[0].set_xticks([50,100,200,500],labels=[50,100,200,500])
axes[0].minorticks_off()
frame(axes[0],'Secondary stress with the source present','Peak proxy (V)','Stray capacitance (pF)')
a=read('bootstrap')
for val,color in [(1,teal),(.6,gold),(.35,red)]:
 z=a[(a['supply_V']==11.4)&(a['Q_nC']==270)&(a['Rpath']==10)&(a['Ceff_uF']==val)]
 axes[1].plot(z['recharge_us'],z['steady_low_V'],marker='o',color=color,label=str(val)+' µF',lw=1.7)
axes[1].axhline(8.05,color=navy,ls='--',lw=1.4,label='UVLO corner')
axes[1].set_ylim(6.8,10.7)
frame(axes[1],'High-side bias with a 10 Ω recharge path','Minimum bias (V)','Available recharge (µs)')
fig.savefig('documents/stress.png',dpi=200);plt.close()
