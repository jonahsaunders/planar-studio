#!/usr/bin/env python3
"""Collect the project land patterns and build the planar transformer."""
import os,sys,math,uuid
from sx import parse,dump,Q,find,one
HERE=os.path.dirname(os.path.abspath(__file__));OUT=HERE+'/../PB_R5.pretty';os.makedirs(OUT,exist_ok=True)
KB=os.environ.get('KICAD_FP') or os.environ['KB']+'/share/kicad/footprints'
NS=uuid.UUID('5b0e7a52-9d1c-4d0e-8c55-3a0f5e2d5005')
def uid(*a): return Q(str(uuid.uuid5(NS,'fp/'+'/'.join(map(str,a)))))
def save(n,f): f[1]=Q(n);open(f'{OUT}/{n}.kicad_mod','w').write(dump(f)+'\n')
STD={'Resistor_SMD':['R_0603_1608Metric','R_1206_3216Metric','R_2512_6332Metric'],'Capacitor_SMD':['C_0603_1608Metric','C_0805_2012Metric','C_1206_3216Metric','C_1210_3225Metric','C_1812_4532Metric'],
 'Capacitor_THT':['CP_Radial_D12.5mm_P5.00mm','C_Rect_L18.0mm_W8.0mm_P15.00mm_FKS3_FKP3'],'Package_TO_SOT_SMD':['TO-252-2_TabPin1','SOT-23','SOT-23-5','SOT-23-6'],'Diode_SMD':['D_SMA','D_SMC','D_SOD-123'],'LED_SMD':['LED_0603_1608Metric'],
 'Package_SON':['Infineon_PG-TDSON-8_6.15x5.15mm'],'Fuse':['Fuse_Littelfuse-NANO2-451_453'],'Package_SO':['SOIC-16W_7.5x10.3mm_P1.27mm','SOIC-20W_7.5x12.8mm_P1.27mm','SOIC-8_3.9x4.9mm_P1.27mm','SOIC-8_5.3x5.3mm_P1.27mm'],
 'Package_DFN_QFN':['QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm'],'Connector_USB':['USB_C_Receptacle_HRO_TYPE-C-31-M-12'],'Button_Switch_SMD':['SW_Push_1P1T_XKB_TS-1187A'],'Crystal':['Crystal_SMD_3225-4Pin_3.2x2.5mm'],'Transformer_SMD':['Transformer_CurrentSense_8.4x7.2mm'],'Connector_JST':['JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical','JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical'],'TestPoint':['TestPoint_Pad_D1.5mm'],'MountingHole':['MountingHole_3.2mm_M3']}
REN={'Varistor/RV_Disc_D15.5mm_W4.2mm_P7.5mm':'NTC_Disc_D16.0mm_W6.0mm_P7.5mm','Converter_DCDC/Converter_DCDC_Murata_CRE1xxxxxxSC_THT':'DCDC_SIP4_11.6x6.0mm',
 'Converter_DCDC/Converter_DCDC_RECOM_R-78E-0.5_THT':'DCDC_SIP3_11.6x8.5mm','TerminalBlock_Phoenix/TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal':'TerminalBlock_P5.08mm_1x02'}
def load(p): return parse(open(f'{KB}/{p}.kicad_mod').read())
for l,ns in STD.items():
    for n in ns: save(n,load(f'{l}.pretty/{n}'))
for p,n in REN.items(): l,m=p.split('/');f=load(f'{l}.pretty/{m}');save(n,f)
def drillset(n,num,d,sz=None):
    f=parse(open(f'{OUT}/{n}.kicad_mod').read())
    for p in find(f,'pad'):
        if num is None or str(p[1]) in num:
            one(p,'drill')[1:]=[d]
            if sz: one(p,'size')[1:]=list(sz)
    save(n,f)
drillset('DCDC_SIP4_11.6x6.0mm',None,'1.0',('1.5','2.0'))      # Mornsun: 1.00 mm holes; narrow along the row, 1.04 mm between primary and secondary pins
# 2 kV capacitors: 3.3 mm between pads, the full gap the 4.5 mm body allows
f=parse(open(f'{OUT}/C_1812_4532Metric.kicad_mod').read())
for p in find(f,'pad'): one(p,'at')[1]=round(math.copysign(2.3,float(one(p,'at')[1])),3);one(p,'size')[1]='1.3'
for e in find(f,'fp_rect'):
    if str(one(e,'layer')[1])=='F.CrtYd': one(e,'start')[1]=-3.2;one(e,'end')[1]=3.2
save('C_1812_4532Metric',f)
# parts that stand end to end at the same node: 1206 with 1.0 mm lands, DPAK courtyard drawn to the lands
f=parse(open(f'{OUT}/R_1206_3216Metric.kicad_mod').read())
for p in find(f,'pad'): one(p,'at')[1]=round(math.copysign(1.45,float(one(p,'at')[1])),3);one(p,'size')[1]='1.0'
for e in find(f,'fp_rect'):
    if str(one(e,'layer')[1])=='F.CrtYd': one(e,'start')[1]=-2.05;one(e,'end')[1]=2.05
save('R_1206_3216Metric',f)
for n,x,w in(('D_SMA',2.15,2.0),('C_1210_3225Metric',1.55,1.1)):       # 2.3 mm and 2.0 mm between lands
    f=parse(open(f'{OUT}/{n}.kicad_mod').read())
    for p in find(f,'pad'): one(p,'at')[1]=round(math.copysign(x,float(one(p,'at')[1])),3);one(p,'size')[1]=w
    save(n,f)
f=parse(open(f'{OUT}/TO-252-2_TabPin1.kicad_mod').read())
for e in find(f,'fp_line'):
    if str(one(e,'layer')[1])=='F.CrtYd':
        for k in('start','end'): q=one(e,k);q[1]=-6.75 if float(q[1])<0 else 5.6
for p in find(f,'pad'):
    at=one(p,'at');sz=one(p,'size')
    if str(p[1])in('1','2') and float(at[1])<0: at[1]=-5.25;sz[1]=2.8      # 2.4 mm from the leads to the tab
save('TO-252-2_TabPin1',f)
for p in find(f,'pad'):
    if str(p[1])=='1' and float(one(p,'at')[1])<0: p[1]=Q('2')
save('TO-252-2_NC_A_TabK',f)       # STTH512B: ST marks the first lead NC, so both leads carry the anode node
f=load('Relay_THT.pretty/Relay_DPDT_Hongfa_HF115F-2Z-x4');f[:]=[x for x in f if not(isinstance(x,list) and x[0]=='pad' and str(x[1]) in('12','22'))];
for p in find(f,'pad'): one(p,'size')[1:]=['1.6','1.6']       # 3.4 mm between the open contacts, with a milled slot added on the board
save('Relay_DPST_Hongfa_HF115F-2H',f)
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
# isolated 20 W brick: YLPTEC / Mornsun LD case, top view
n='DCDC_50.8x25.4mm_LD';f=base(n,'YLPTEC URB1D_LD-20WR3, 50.8 x 25.4 x 12.0 mm, datasheet page 6, top view',(0,-14),(0,14))
for num,x,y in(('1',-22.86,7.62),('2',-22.86,2.54),('3',-22.86,-7.62),('4',22.86,-10.16),('5',22.86,0),('6',22.86,10.16)): f.append(pth(n,num,x,y,2.5,2.5,1.5,'circle' if num!='1' else 'rect'))
f+=rect(n,'s',-25.5,-12.8,25.5,12.8,'F.SilkS',0.15)+rect(n,'f',-25.4,-12.7,25.4,12.7,'F.Fab',0.1)+rect(n,'c',-25.9,-13.2,25.9,13.2,'F.CrtYd',0.05);f.append(['embedded_fonts','no']);save(n,f)
# vertical toroid choke
n='L_Toroid_Vertical_L22.3mm_W11.5mm_P10.2mm';f=base(n,'XR068125TS221MVL8, 22.3 x 11.5 mm, leads 0.8 mm at the faces, slotted for 9.0 to 11.4 mm pitch',(0,-6.8),(0,6.8))
for num,y in(('1',-5.1),('2',5.1)): f.append(pth(n,num,0,y,2.6,3.4,(1.3,2.5)))
f+=rect(n,'s',-11.3,-5.9,11.3,5.9,'F.SilkS',0.15)+rect(n,'f',-11.15,-5.75,11.15,5.75,'F.Fab',0.1)+rect(n,'c',-11.6,-7.0,11.6,7.0,'F.CrtYd',0.05);f.append(['embedded_fonts','no']);save(n,f)
# M4 lug
n='Lug_M4';f=base(n,'Plated 4.3 mm hole with 9 mm land for an M4 ring terminal',(0,-6),(0,6),'exclude_from_pos_files exclude_from_bom')
f.append(pth(n,'1',0,0,9.0,9.0,4.3,'circle'));f+=[['fp_circle',['center',0,0],['end',5.0,0],['stroke',['width',0.05],['type','solid']],['fill','no'],['layer',Q('F.CrtYd')],['uuid',uid(n,'c')]],['embedded_fonts','no']];save(n,f)
# ---------- T1: copper taken from Planar Studio (magnetics/T1-artwork.json), y flipped to KiCad's frame
import json
def simplify(P,eps=0.01):
    if len(P)<3: return P
    a,b=P[0],P[-1];L=math.dist(a,b) or 1e-9;d=[abs((b[0]-a[0])*(a[1]-p[1])-(a[0]-p[0])*(b[1]-a[1]))/L if L>1e-6 else math.dist(a,p) for p in P];k=max(range(len(P)),key=d.__getitem__)
    return simplify(P[:k+1],eps)[:-1]+simplify(P[k:],eps) if d[k]>eps else [a,b]
if __name__=='__main__':
    A=json.load(open(HERE+'/../magnetics/T1-artwork.json'));fl=lambda p:(p[0],-p[1]);n='T1_PlanarStudio_E43_6T_32T'
    ys=[-p['y'] for p in A['pads']];f=base(n,'6 : 32 planar transformer from Planar Studio, for TDK ELP 43/10/28 with I 43/4/28 or a second ELP 43/10/28',(0,min(ys)-6),(0,max(ys)+4),'exclude_from_pos_files exclude_from_bom',[['net_tie_pad_groups',Q('1,PM,2'),Q('3,SA,SB,SC,4')]])
    name={}
    for p in A['pads']: name[(p['x'],p['y'])]=p['number']
    tr=[v for v in A['vias'] if v['net']=='T1_SEC'];pm=[v for v in A['vias'] if v['net']=='T1_PRI'][0]
    for p in A['pads']:
        out=1 if p['y']>0 else -1;hv=p['number'] in '34'
        for k in range(2 if hv else 4): f.append(pth(n,p['number'],p['x'],-(p['y']+out*1.3*k),1.1,1.1,0.6,'circle',k))
        l={'1':'F.Cu','2':'B.Cu','3':'In1.Cu','4':'In4.Cu'}[p['number']];f.append(ln(n,'bar'+p['number'],(p['x'],-p['y']),(p['x'],-(p['y']+out*1.3*(1 if hv else 3))),l,1.1 if hv else 1.6))
    for k,dx in enumerate((-1.0,0,1.0)): f.append(pth(n,'PM',pm['x']+dx,-pm['y'],0.9,0.9,0.5,'circle',k))     # three barrels where the design has one
    for v,nm in zip(sorted(tr,key=lambda v:(v['x'])),('SA','SB','SC')): f.append(pth(n,nm,v['x'],-v['y'],1.0,1.0,0.5,'circle'))
    c=0
    for t in A['tracks']:
        P=simplify([fl(p) for p in t['pts']])
        for a,b in zip(P,P[1:]): f.append(ln(n,f"w{c}",a,b,t['layer'],t['width']));c+=1
    r=0.5
    for i,o in enumerate(A['outline'][1:]):
        X=[p[0] for p in o['pts']];Y=[-p[1] for p in o['pts']];x0,x1,y0,y1=min(X),max(X),min(Y),max(Y)
        for k,(a,b) in enumerate((((x0+r,y0),(x1-r,y0)),((x1,y0+r),(x1,y1-r)),((x1-r,y1),(x0+r,y1)),((x0,y1-r),(x0,y0+r)))): f.append(ln(n,f'e{i}{k}',a,b,'Edge.Cuts',0.1))
        for k,(cx,cy,a) in enumerate([(x1-r,y0+r,-90),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)]):
            pt=lambda q:(r3(cx+r*math.cos(math.radians(q))),r3(cy+r*math.sin(math.radians(q))))
            f.append(['fp_arc',['start',*pt(a)],['mid',*pt(a+45)],['end',*pt(a+90)],['stroke',['width',0.1],['type','solid']],['layer',Q('Edge.Cuts')],['uuid',uid(n,'ea',i,k)]])
    f+=rect(n,'k',-21.6,-13.95,21.6,13.95,'F.Fab',0.1)+rect(n,'q',-22.6,-14.7,22.6,14.7,'F.CrtYd',0.05)+rect(n,'q',-22.6,-14.7,22.6,14.7,'B.CrtYd',0.05)
    f.append(['embedded_fonts','no']);save(n,f);print(n,c,'winding segments',[(p['number'],p['x'],-p['y']) for p in A['pads']])
    import models;models.attach(OUT)
