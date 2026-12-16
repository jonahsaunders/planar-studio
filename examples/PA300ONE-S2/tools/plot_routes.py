"""Draw selected copper from the intermediate coordinates exported by route_views.py."""
import json,sys,csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.lines import Line2D
dest=Path(__file__).resolve().parents[1]/'review'
records=json.loads(Path(sys.argv[1]).read_text())
report=json.loads((dest/'routing.json').read_text())
with (dest/'routes.csv').open(newline='') as f:metrics={r['Group']:r for r in csv.DictReader(f)}
bg='#0a1220';field='#101f30';ink='#edf4fb';mute='#a5bfd1';sea='#47d8c1';sun='#ffbf5e';ice='#76acfc';rose='#f68c9e'
fig=plt.figure(figsize=(12,14.3),facecolor=bg)
def note(x,y,s,size=10,col=ink,weight='normal',align='left'):
    fig.text(x,y,s,fontsize=size,color=col,weight=weight,va='center',ha=align)
note(.043,.962,'PA300ONE    /    Routing comparison',21,ink,'bold')
note(.957,.962,'S2     /     ENGINEERING HOLD',10,sun,'bold','right')
note(.043,.932,'KiCad track coordinates, viewed from above. Matching scale within each pair. Layers overlaid.',11,mute)
panels=[
    (.856,.245,(34,108,310,330),'01   Request and permission', [('P_REQ P_DIFF',sea,'Request'),('FIRE_LINE FIRE_CMD',sun,'Driver input'),('EXT_EN SOURCE_OK',ice,'Permission')]),
    (.555,.197,(283,294,378,342),'02   Pulse stage', [('KICK',sun,'Feed'),('P_CAP',rose,'Capacitor'),('PRI_GND',ice,'Return'),('DRV_OUT Q_GATE',sea,'Gate')]),
    (.296,.186,(80,30,141,66),'03   Bridge leg A', [('HO_A GH_A LO_A GL_A',sea,'Gate'),('LINK_P',sun,'DC link'),('SW_A',ice,'Switch node')])]
def length(key):return float(metrics[key][rev+' mm'])
for row,(yt,ht,(x,y,u,v),title,groups) in enumerate(panels):
    note(.043,yt+.042,title,13,ink,'bold')
    xp=.471
    for nets,color,name in groups:
        fig.add_artist(Line2D([xp,xp+.017],[yt+.042]*2,color=color,linewidth=3,transform=fig.transFigure))
        note(xp+.024,yt+.042,name,9,mute)
        xp+=.029+.0086*len(name)
    palette={n:c for group,c,name in groups for n in group.split()}
    for j,rec in enumerate(records):
        rev=rec['rev']
        if rec['sha256']!=report[rev]['board_sha256']:raise ValueError('rerun coordinate export')
        left=.043+j*.469;ww=.445
        note(left,yt+.014,rev,10,sea if j else mute,'bold')
        if row==0:
            detail=f"Request   {length('Request to C204'):.1f} mm     /     {metrics['Request to C204'][rev+' vias']} vias"
        elif row==1:detail=f"Feed   {length('Pulse feed'):.1f} mm"
        else:detail=f"Gate nets, both legs   {length('Bridge high gates')+length('Bridge low gates'):.1f} mm"
        note(left+ww,yt+.014,detail,10,ink,'normal','right')
        ax=fig.add_axes([left,yt-ht,ww,ht],facecolor=field)
        w=max(u-x,(v-y)*12*ww/(14.3*ht))
        h=w*14.3*ht/(12*ww)
        scale=ww*12*72/w
        ax.set_xlim((u+x-w)/2,(u+x+w)/2);ax.set_ylim((v+y+h)/2,(y+v-h)/2)
        ax.set_xticks([]);ax.set_yticks([])
        for sp in ax.spines.values():sp.set_color('#26384b')
        for n,layer,d,a,b in rec['tracks']:
            if min(a[0],b[0])>u+12 or max(a[0],b[0])<x-12 or min(a[1],b[1])>v+8 or max(a[1],b[1])<y-8:continue
            fg=n in palette
            ax.plot([a[0],b[0]],[a[1],b[1]],lw=max(scale*d,1.7 if fg else .42),c=palette.get(n,'#36506a'),
                    solid_capstyle='round',zorder=4 if fg else 1,alpha=(.9 if fg else .62))
        pp={}
        for ref,a,b,l1,l2,rot,d1,d2 in rec['pads']:
            pp[ref]=(a,b)
            if not x-10<a<u+10 or not y-8<b<v+8:continue
            ax.scatter([a],[b],s=max(1,(min(l1,l2)*scale*.81)**2),facecolor='#d1dae2',alpha=.58,zorder=5,linewidths=0)
            if d1:ax.add_patch(Circle((a,b),d1/2,facecolor=bg,zorder=6))
        for n,a,b in rec['vias']:
            if n in palette and x<a<u and y<b<v:
                ax.scatter([a],[b],s=16,facecolor=field,edgecolor=palette[n],linewidth=1.1,zorder=8)
        if row==0:labels=[('U201.14','U201',-6,-12),('R206.1','R206',0,11),('U205.3','U205',-18,-11),('C204.1','C204',16 if not j else -20,-13)]
        elif row==1:labels=[('Q201.2','Q201',-17,18),('C201.1','C201',13,7),('T2.2','T2',10,-16),('D201.2','D201',-5,-16)]
        else:labels=[('U1.12','U1',-15,7),('Q1.2','Q1',-7,-24),('Q2.2','Q2',-5,23),('C4.1','C4',20,-5)]
        for ref,s,dx,dy in labels:
            ax.annotate(s,pp[ref],xytext=(dx,dy),textcoords='offset points',ha='center',va='center',
                        color=ink,fontsize=8,zorder=9,bbox=dict(fc=bg,alpha=.87,pad=1.5,ec='none'))
note(.043,.073,'Distances sum the stored segments in each selected net, including branches. Via barrels and pad lengths are excluded.',9.2,mute)
note(.043,.052,'Dots locate pad centers. Rings mark selected vias. Track widths are enlarged for legibility. Fills and winding graphics are hidden.',9.2,mute)
note(.043,.031,'Geometric inspection only. The charge and drive paths remain inhibited.',9.2,sun)
fig.savefig(dest/'routing.png',dpi=178,facecolor=bg)
