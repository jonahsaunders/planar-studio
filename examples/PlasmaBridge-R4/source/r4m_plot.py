"""Plot simulated points from the delay sweep. No interpolation of a trip deadline."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from parts import ROOT,rows,require

dest=ROOT/'R4M/protection'
table=rows(dest/'study.csv')
plt.rcParams.update({'font.family':'DejaVu Sans','svg.fonttype':'none','svg.hashsalt':'r4m',
                     'axes.edgecolor':'#cbd5e1','axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,2,figsize=(11,4.5),gridspec_kw={'width_ratios':[1.55,1]})
fig.subplots_adjust(left=.073,right=.96,bottom=.24,top=.73,wspace=.22)
fig.text(.053,.887,'Shutdown delay and load power',fontsize=18,color='#142d42',weight='bold')
fig.text(.053,.813,'140 V stress model   /   108 starting states per point   /   300 W moving cycle limit',color='#425c70',fontsize=11)
for ax in axes:
    ax.tick_params(labelsize=9,length=0,pad=6,colors='#364b60')
    ax.grid(axis='y',color='#e3eaee',linewidth=.85)
    ax.set_axisbelow(True)
    ax.set_xlabel('Assumed delay after detection (µs)',fontsize=9,color='#364b60',labelpad=8)
    ax.axhline(300,color='#ba4234',linestyle='--',lw=1.6)
    ax.set_ylabel('Worst cycle average (W)',fontsize=9,color='#364b60')
axes[0].set(xlim=(.2,8.35),ylim=(270,351),xticks=[.5,1.5,2,4,6,8],yticks=[275,300,325,350])
axes[1].set(xlim=(.38,2.12),ylim=(292,306),xticks=[.5,.75,1,1.5,2],yticks=[292,296,300,304])
for load,color,mark in [(230,'#067569','s'),(300,'#244e9a','o')]:
    matches=[r for r in table if r['scenario'].startswith(f'140V / {load}W /')]
    require(len(matches)==7,'Missing latency rows')
    x=[float(r['delay_open']) for r in matches]
    y=[float(r['rolling_W']) for r in matches]
    for ax in axes[:1] if load==230 else axes:
        take=5 if ax is axes[1] else 7
        ax.plot(x[:take],y[:take],color=color,marker=mark,linewidth=1.6,ms=5,label=f'{load} W preload')
axes[0].legend(loc='upper left',fontsize=9,frameon=False)
axes[1].text(.49,304.4,'300 W preload',fontsize=10,weight='bold',color='#244e9a')
axes[1].annotate('3 of 108 over',xy=(1.5,300.14),xytext=(.8,301.7),fontsize=9,color='#912c23',
                 arrowprops=dict(arrowstyle='->',color='#912c23'))
axes[1].text(.75,294.4,'296.09 W',fontsize=9,color='#244e9a',ha='center')
fig.text(.053,.034,'R4M   /   Simulation only. Lines join sampled delays. Hardware timing remains unverified.',fontsize=9,color='#526a7d')
plot=dest/'latency.svg'
fig.savefig(plot,metadata={'Date':None})
plot.write_text('\n'.join(line.rstrip() for line in plot.read_text().splitlines())+'\n')
