"""Reproduce the S5 to S6 fill comparison directly from saved zone polygons."""
from pathlib import Path
import sys,csv,json,math
out=Path(__file__).resolve().parents[1]/'review'
windows=[('S5',156,195),('S6',156,195)]
if __name__=='__main__' and '--sample' in sys.argv:
    import pcbnew as k
    for rev,x,y in windows:
        b=k.LoadBoard(str(out.parents[1]/('PA300ONE-'+rev)/('PA300ONE_'+rev+'.kicad_pcb')))
        sets=[[z.GetFilledPolysList(l) for z in b.Zones() if z.GetNetname()=='/PRI_GND' and z.GetLayer()==l] for l in [k.In1_Cu,k.In2_Cu]]
        data=bytearray()
        for iy in range(-280,280):
            for ix in range(-160,160):
                p=k.VECTOR2I(round((x+(ix+.5)/8)*1e6),round((y+(iy+.5)/8)*1e6))
                data.append(sum((1<<i)*any(s.Contains(p) for s in polys) for i,polys in enumerate(sets)))
        (out/(rev+'.fill')).write_bytes(data)
        data=bytearray()
        for iy in range(-340,340):
            for ix in range(-220,220):
                p=k.VECTOR2I(round((69+(ix+.5)/8)*1e6),round((72+(iy+.5)/8)*1e6))
                data.append(sum((1<<i)*any(s.Contains(p) for s in polys) for i,polys in enumerate(sets)))
        (out/(rev+'-permit.fill')).write_bytes(data)
    sys.exit()
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as pl
from matplotlib.colors import ListedColormap
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
def read(name):
    with (out/name).open() as f:return list(csv.DictReader(f))
segments=read('signal-geometry.csv')
stats=read('coverage.csv')
bg='#0b1623';fg='#e7f3f6';muted='#acc6d3';mint='#6aebc3';coral='#ff785f'
pl.rcParams.update({'font.family':'DejaVu Sans','text.color':fg,'axes.labelcolor':muted,'xtick.color':muted,'ytick.color':muted,'font.size':10})
fig=pl.figure(figsize=(12,8.6),facecolor=bg)
fig.text(.045,.94,'Where the guard signals lose their return plane',fontsize=21,weight='bold')
fig.text(.045,.899,'Filled primary ground in the guard area   /   Top view, millimetres   /   0.125 mm pixels',color=muted,fontsize=12)
for j,(rev,x,y) in enumerate(windows):
    ax=fig.add_axes([.061+.305*j,.181,.257,.63],facecolor=bg)
    img=np.frombuffer((out/(rev+'.fill')).read_bytes(),np.uint8).reshape(560,320)
    ax.imshow(img,extent=(x-20,x+20,y+35,y-35),origin='upper',cmap=ListedColormap(['#111b28','#275054','#275054','#37686d']),vmin=0,vmax=3,interpolation='nearest')
    for net,color in [('SOURCE_OK','#e8f7fb'),('EXT_EN','#ffcd71')]:
        for code in [0,1,2]:
            seg=[[(float(r['X1']),float(r['Y1'])),(float(r['X2']),float(r['Y2']))] for r in segments if r['Board']==rev and r['Net']==net and int(r['Code'])==code]
            ax.add_collection(LineCollection(seg,color=coral if code==2 else color,lw=3 if code==2 else 1.7,capstyle='round'))
    ax.set_title(rev+'   /   '+('Baseline' if j==0 else 'Revised return'),loc='left',color=fg,fontsize=13,pad=11)
    ax.set(xlim=(x-20,x+20),ylim=(y+35,y-35))
    ax.tick_params(length=0,pad=5)
    for spine in ax.spines.values():spine.set_visible(False)
    ax.grid(color=fg,alpha=.08)
fig.text(.685,.819,'Full route gaps',size=15,weight='bold')
fig.text(.685,.779,'No inner fill, in millimetres',color=muted,size=11)
for i,n in enumerate(['SOURCE_OK','EXT_EN','PERMIT']):
    y=.714-i*.145
    fig.text(.685,y,n,weight='bold',size=11)
    for j,rev in enumerate(['S5','S6']):
        length=float(next(r['Neither mm'] for r in stats if r['Board']==rev and r['Net']==n))
        p=y-.037-j*.033
        fig.text(.686,p,rev,color=muted,size=10)
        fig.add_artist(pl.Rectangle((.716,p+.001),.168*length/10,.012,color=mint if j else '#8199af',transform=fig.transFigure))
        fig.text(.944,p,f'{length:.2f}',ha='right',size=10)
totals=json.loads((out/'routing.json').read_text())
fig.text(.686,.246,'%.2f → %.2f mm'%(totals['S5']['neither_mm'],totals['S6']['neither_mm']),size=19,weight='bold',color=mint)
met=totals['objective_met']
fig.text(.686,.207,'Below the 10 mm review target.' if met else '10 mm review target still open.',size=10,color=mint if met else '#ffcd71')
fig.legend([Line2D([0],[0],color=c,lw=3) for c in ['#e8f7fb','#ffcd71',coral,'#37686d','#275054']],['SOURCE_OK','EXT_EN','No reference fill','Two planes','One plane'],loc='lower left',bbox_to_anchor=(.044,.077),frameon=False,ncol=5,fontsize=10)
fig.text(.05,.042,'PA300ONE S6    /    Centerline samples every 0.1 mm or less. Copper coverage alone cannot establish return impedance.',color=muted)
fig.savefig(out/'returns.png',dpi=156)

pl.close(fig)
fig=pl.figure(figsize=(11,9),facecolor=bg)
fig.text(.058,.932,'PERMIT stays on the front copper in S6',fontsize=21,weight='bold')
fig.text(.058,.885,'The longer route removes four vias and keeps the entire trace over the nearest ground plane.',size=12,color=muted)
for j,(rev,_,_) in enumerate(windows):
    ax=fig.add_axes([.078+.463*j,.17,.384,.613],facecolor=bg)
    img=np.frombuffer((out/(rev+'-permit.fill')).read_bytes(),np.uint8).reshape(680,440)
    ax.imshow(img,extent=(41.5,96.5,114.5,29.5),origin='upper',cmap=ListedColormap(['#111b28','#275054','#275054','#37686d']),vmin=0,vmax=3,interpolation='nearest')
    for layer,color in [('B.Cu','#ffcd71'),('F.Cu','#e8f7fb')]:
        for code in [0,1,2]:
            seg=[[(float(r['X1']),float(r['Y1'])),(float(r['X2']),float(r['Y2']))] for r in segments if r['Board']==rev and r['Net']=='PERMIT' and int(r['Code'])==code and r['Layer']==layer]
            ax.add_collection(LineCollection(seg,color=coral if code==2 else color,lw=3.4 if code==2 else 2,capstyle='round'))
    via=[(float(r['X']),float(r['Y'])) for r in read('transitions.csv') if r['Board']==rev and r['Net']=='PERMIT']
    if via:ax.scatter(*zip(*via),s=65,fc='none',ec=coral,zorder=5)
    route=next(r for r in read('route-nets.csv') if r['Nets']=='PERMIT')
    ax.set_title(f"{rev}    /    {float(route[rev+' mm']):.2f} mm    /    {len(via)} vias",loc='left',color=fg,fontsize=13,pad=11)
    ax.set(xlim=(41.5,96.5),ylim=(114.5,29.5))
    ax.tick_params(length=0,pad=5)
    for spine in ax.spines.values():spine.set_visible(False)
    ax.grid(color=fg,alpha=.08)
fig.legend([Line2D([0],[0],color=c,lw=3) for c in ['#e8f7fb','#ffcd71',coral,'#37686d','#275054']],['Front','Back','Gap or via','Two ground planes','One ground plane'],loc='lower left',bbox_to_anchor=(.07,.077),frameon=False,ncol=5,fontsize=10)
fig.text(.078,.04,'PA300ONE S6    /    Top view in millimetres. The shading shows filled PRI_GND on the two inner layers.',color=muted)
fig.savefig(out/'permit.png',dpi=156)
