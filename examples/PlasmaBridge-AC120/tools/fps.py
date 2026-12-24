#!/usr/bin/env python3
"""Collect the project land patterns and build the planar transformer."""
import os,sys,math,uuid
from sx import parse,dump,Q,find,one
HERE=os.path.dirname(os.path.abspath(__file__));OUT=HERE+'/../AC120.pretty';os.makedirs(OUT,exist_ok=True)
KB=os.environ.get('KICAD_FP') or os.environ['KB']+'/share/kicad/footprints'
NS=uuid.UUID('7c41d6b0-52ae-4f0b-9a1e-120ac0a51200')
def uid(*a): return Q(str(uuid.uuid5(NS,'fp/'+'/'.join(map(str,a)))))
def save(n,f): f[1]=Q(n);open(f'{OUT}/{n}.kicad_mod','w').write(dump(f)+'\n')
STD={'Resistor_SMD':['R_0603_1608Metric','R_1206_3216Metric','R_2512_6332Metric'],'Capacitor_SMD':['C_0603_1608Metric','C_0805_2012Metric','C_1206_3216Metric','C_1210_3225Metric'],
 'Capacitor_THT':['CP_Radial_D12.5mm_P5.00mm','C_Rect_L18.0mm_W8.0mm_P15.00mm_FKS3_FKP3','CP_Radial_D25.0mm_P10.00mm_SnapIn'],'Package_TO_SOT_SMD':['TO-252-2_TabPin1','SOT-23','SOT-23-5','SOT-89-3'],'Diode_SMD':['D_SMA','D_SOD-123'],'LED_SMD':['LED_0603_1608Metric'],
 'Package_SO':['SOIC-16W_7.5x10.3mm_P1.27mm','SOIC-8_3.9x4.9mm_P1.27mm'],'Transformer_SMD':['Transformer_CurrentSense_8.4x7.2mm'],'Connector_JST':['JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical'],'TestPoint':['TestPoint_Pad_D1.5mm'],'MountingHole':['MountingHole_3.2mm_M3'],
 'Converter_ACDC':['Converter_ACDC_Hi-Link_HLK-5Mxx'],'Diode_THT':['Diode_Bridge_32.0x5.6x17.0mm_P10.0mm_P7.5mm'],'Potentiometer_THT':['Potentiometer_Bourns_3296W_Vertical'],'Varistor':['RV_Disc_D15.5mm_W5mm_P7.5mm'],'Package_DIP':['SMDIP-4_W9.53mm']}
REN={'Varistor/RV_Disc_D21.5mm_W6.1mm_P10mm':'NTC_Disc_D21.5mm_W6.1mm_P10.0mm','Capacitor_THT/C_Disc_D12.5mm_W5.0mm_P10.00mm':'C_Disc_Y1_P10.00mm','Package_TO_SOT_SMD/TO-263-2':'TO-263-2_G1_D2_S3','Fuse/Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open':'Fuseholder_5x20_P22.5mm'}
def load(p): return parse(open(f'{KB}/{p}.kicad_mod').read())
for l,ns in STD.items():
    for n in ns: save(n,load(f'{l}.pretty/{n}'))
for p,n in REN.items():
    l,m=p.split('/')
    if not os.path.exists(f'{KB}/{l}.pretty/{m}.kicad_mod'): m='RV_Disc_D21.5mm_W6.3mm_P10mm'
    save(n,load(f'{l}.pretty/{m}'))
f=parse(open(OUT+'/Fuseholder_5x20_P22.5mm.kicad_mod').read())
for p in find(f,'pad'):
    if p[2]=='thru_hole': one(p,'drill')[1:]=['1.5'];one(p,'size')[1:]=['3.4','3.4']      # takes 22.5 and 22.6 mm holders
f[:]=[e for e in f if not(isinstance(e,list) and e[0]=='fp_line' and str(one(e,'layer')[1])=='F.SilkS' and one(e,'start')[1]==one(e,'end')[1])]
save('Fuseholder_5x20_P22.5mm',f)
# 1206 resistors and SMA diodes: shorter lands, so more board between them
for n,x,w in(('R_1206_3216Metric',1.45,1.0),('D_SMA',2.15,2.0)):
    f=parse(open(f'{OUT}/{n}.kicad_mod').read())
    for p in find(f,'pad'): one(p,'at')[1]=round(math.copysign(x,float(one(p,'at')[1])),3);one(p,'size')[1]=w
    save(n,f)
# ---------- helpers for new parts
def base(n,descr,ref=(0,-3),val=(0,3),attr='through_hole',extra=[]):
    e=lambda s,h=False:['effects',['font',['size',s,s],['thickness',0.15]]]+([['hide','yes']] if h else [])
    f=['footprint',Q(n),['version','20260206'],['generator',Q('pcbnew')],['generator_version',Q('10.0')],['layer',Q('F.Cu')],['descr',Q(descr)],
       ['property',Q('Reference'),Q('REF**'),['at',*ref,0],['layer',Q('F.SilkS')],['uuid',uid(n,'r')],e(1.0)],['property',Q('Value'),Q(n),['at',*val,0],['layer',Q('F.Fab')],['uuid',uid(n,'v')],e(1.0)],
       ['property',Q('Datasheet'),Q(''),['at',0,0,0],['layer',Q('F.Fab')],['hide','yes'],['uuid',uid(n,'d')],e(1.0)],['property',Q('Description'),Q(''),['at',0,0,0],['layer',Q('F.Fab')],['hide','yes'],['uuid',uid(n,'x')],e(1.0)],['attr']+attr.split()]+extra
    return f
r3=lambda v:round(v,4)
def ln(n,i,a,b,layer,w): return ['fp_line',['start',r3(a[0]),r3(a[1])],['end',r3(b[0]),r3(b[1])],['stroke',['width',w],['type','solid']],['layer',Q(layer)],['uuid',uid(n,layer,i)]]
def rect(n,i,x0,y0,x1,y1,layer,w): 
    c=[(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)];return [ln(n,f'{i}{k}',c[k],c[k+1],layer,w) for k in range(4)]
def pth(n,num,x,y,sx,sy,d,shape='oval',k=0): return ['pad',Q(num),'thru_hole',shape,['at',r3(x),r3(y)],['size',sx,sy],['drill']+([d] if not isinstance(d,tuple) else ['oval',*d]),['layers',Q('*.Cu'),Q('*.Mask')],['remove_unused_layers','no'],['uuid',uid(n,'p',num,k,x,y)]]
# vertical toroid choke
n='L_Toroid_Vertical_L22.3mm_W11.5mm_P10.2mm';f=base(n,'XR068125TS221MVL8, 22.3 x 11.5 mm, leads 0.8 mm at the faces, slotted for 9.0 to 11.4 mm pitch',(0,-6.8),(0,6.8))
for num,y in(('1',-5.1),('2',5.1)): f.append(pth(n,num,0,y,2.6,3.4,(1.3,2.5)))
f+=rect(n,'s',-11.3,-6.98,11.3,6.98,'F.SilkS',0.12)+rect(n,'f',-11.15,-5.75,11.15,5.75,'F.Fab',0.1)+rect(n,'c',-11.6,-7.0,11.6,7.0,'F.CrtYd',0.05);f.append(['embedded_fonts','no']);save(n,f)
# three-way barrier block, 7.62 mm
n='Barrier_KF7.62_1x03_P7.62mm';f=base(n,'Three-way barrier terminal block, 7.62 mm pitch. Outline is generous; check it against the block you buy',(7.62,-9.4),(7.62,9.4))
for k in range(3): f.append(pth(n,str(k+1),7.62*k,0,3.4,3.4,1.7,'circle' if k else 'rect'))
f+=rect(n,'s',-5.0,-8.2,20.24,8.2,'F.SilkS',0.15)+rect(n,'f',-4.9,-8.1,20.14,8.1,'F.Fab',0.1)+rect(n,'c',-5.2,-8.4,20.44,8.4,'F.CrtYd',0.05);f.append(['embedded_fonts','no']);save(n,f)
# ---------- T1: copper taken from Planar Studio (magnetics/T1-artwork.json), y flipped to KiCad's frame
import json
def simplify(P,eps=0.01):
    if len(P)<3: return P
    a,b=P[0],P[-1];L=math.dist(a,b) or 1e-9;d=[abs((b[0]-a[0])*(a[1]-p[1])-(a[0]-p[0])*(b[1]-a[1]))/L if L>1e-6 else math.dist(a,p) for p in P];k=max(range(len(P)),key=d.__getitem__)
    return simplify(P[:k+1],eps)[:-1]+simplify(P[k:],eps) if d[k]>eps else [a,b]
if __name__=='__main__':
    A=json.load(open(HERE+'/../magnetics/T1-artwork.json'));fl=lambda p:(p[0],-p[1]);n='T1_PlanarStudio_E43_6T_8T'
    ys=[-p['y'] for p in A['pads']];f=base(n,'6 : 8 planar transformer from Planar Studio, for TDK ELP 43/10/28 with I 43/4/28',(0,min(ys)-6),(0,max(ys)+6),'exclude_from_pos_files exclude_from_bom',[['net_tie_pad_groups',Q('1,PM,2'),Q('3,SM,4')]])
    LAYER={'1':'F.Cu','2':'In1.Cu','3':'In2.Cu','4':'B.Cu'}
    for p in A['pads']:
        out=1 if p['y']>0 else -1;t=next(t for t in A['tracks'] if t['layer']==LAYER[p['number']]);assert min(math.dist(t['pts'][0],(p['x'],p['y'])),math.dist(t['pts'][-1],(p['x'],p['y'])))<.01
        for i in(-1,1):
            for k in range(3): f.append(pth(n,p['number'],p['x']+.65*i,-(p['y']+out*1.2*k),1.0,1.0,0.5,'circle',f'{i}{k}'))       # six barrels per terminal
        for l in('F.Cu','In1.Cu','In2.Cu','B.Cu'): f.append(ln(n,'bar'+p['number']+l,(p['x'],-p['y']),(p['x'],-(p['y']+out*2.4)),l,1.6))
    # Planar Studio keeps only the secondary's transition via away from the core. This core floats, so the primary's needs the same 2.5 mm:
    # it moves from y = -16.2 to -17.45 with smaller barrels, 2.5 mm from the slot and 5 mm from the secondary. The last bit of track follows, 1.8 mm wide.
    PMY=-17.45
    for v in A['vias']:
        pm=v['net']=='T1_PRI';nm,y,pad,dr=('PM',PMY,.8,.4) if pm else ('SM',-v['y'],.9,.5)
        for k,dx in enumerate((-1.0,0,1.0)): f.append(pth(n,nm,v['x']+dx,y,pad,pad,dr,'circle',k))     # three barrels where the design has one
        for l in(('F.Cu','In1.Cu') if pm else ('In2.Cu','B.Cu')): f.append(ln(n,'tr'+nm+l,(v['x']-1.0,y),(v['x']+1.0,y),l,pad))
    from shapely.geometry import LineString,box
    SLOT=[box(min(p[0] for p in o['pts']),-max(p[1] for p in o['pts']),max(p[0] for p in o['pts']),-min(p[1] for p in o['pts'])) for o in A['outline'][1:]];trim=[]
    pv=next((v['x'],-v['y']) for v in A['vias'] if v['net']=='T1_PRI');c=0
    for t in A['tracks']:
        P=simplify([fl(p) for p in t['pts']])
        for a,b in zip(P,P[1:]):
            w=t['width'];q=next((k for k in(a,b) if math.dist(k,pv)<.01),None)
            if q: o=b if q==a else a;e=(math.copysign(.9,o[0]),PMY-.5);a,b=o,e;w=1.8
            gapto=lambda a,b:min(LineString([a,b]).distance(k) for k in SLOT)-w/2
            m=1 if gapto(a,b)>=2.5-1e-6 else math.ceil(math.dist(a,b))
            for k in range(m):               # shave the few bits that lean toward a slot corner
                u,v=[tuple(a[z]+(b[z]-a[z])*h/m for z in(0,1)) for h in(k,k+1)];d=gapto(u,v);wk=w if d>=2.5-1e-6 else round(w-2*(2.5-d)-.01,3)
                if wk<w: trim.append((t['layer'],wk,math.dist(u,v)))
                f.append(ln(n,f"w{c}",u,v,t['layer'],wk));c+=1
    r=0.5
    for i,o in enumerate(A['outline'][1:]):
        X=[p[0] for p in o['pts']];Y=[-p[1] for p in o['pts']];x0,x1,y0,y1=min(X),max(X),min(Y),max(Y);print('slot',[round(v,2) for v in(x0,x1,y0,y1)])
        for k,(a,b) in enumerate((((x0+r,y0),(x1-r,y0)),((x1,y0+r),(x1,y1-r)),((x1-r,y1),(x0+r,y1)),((x0,y1-r),(x0,y0+r)))): f.append(ln(n,f'e{i}{k}',a,b,'Edge.Cuts',0.1))
        for k,(cx,cy,a) in enumerate([(x1-r,y0+r,-90),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)]):
            pt=lambda q:(r3(cx+r*math.cos(math.radians(q))),r3(cy+r*math.sin(math.radians(q))))
            f.append(['fp_arc',['start',*pt(a)],['mid',*pt(a+45)],['end',*pt(a+90)],['stroke',['width',0.1],['type','solid']],['layer',Q('Edge.Cuts')],['uuid',uid(n,'ea',i,k)]])
    f+=rect(n,'k',-21.6,-13.95,21.6,13.95,'F.Fab',0.1)+rect(n,'q',-22.6,-14.7,22.6,14.7,'F.CrtYd',0.05)+rect(n,'qb',-22.6,-14.7,22.6,14.7,'B.CrtYd',0.05)
    f.append(['embedded_fonts','no']);save(n,f);print(n,c,'winding segments',[(p['number'],p['x'],-p['y']) for p in A['pads']],'primary transition at',PMY,'trimmed',len(trim),'segments, narrowest',min(trim,key=lambda t:t[1]) if trim else '',round(sum(t[2] for t in trim),1),'mm in all')
    import models;models.attach(OUT)
