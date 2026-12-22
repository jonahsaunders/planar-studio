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
 'Capacitor_THT':['CP_Radial_D12.5mm_P5.00mm','C_Rect_L18.0mm_W8.0mm_P15.00mm_FKS3_FKP3'],'Package_TO_SOT_SMD':['TO-252-2_TabPin1','SOT-23','SOT-23-5'],'Diode_SMD':['D_SMA','D_SMC','D_SOD-123'],'LED_SMD':['LED_0603_1608Metric'],
 'Package_SON':['Infineon_PG-TDSON-8_6.15x5.15mm'],'Fuse':['Fuse_Littelfuse-NANO2-451_453'],'Package_SO':['SOIC-16W_7.5x10.3mm_P1.27mm','SOIC-20W_7.5x12.8mm_P1.27mm','SOIC-8_3.9x4.9mm_P1.27mm'],
 'Module':['RaspberryPi_Pico_SMD'],'Transformer_SMD':['Transformer_CurrentSense_8.4x7.2mm'],'Connector_JST':['JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical','JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical'],'TestPoint':['TestPoint_Pad_D1.5mm'],'MountingHole':['MountingHole_3.2mm_M3']}
REN={'Diode_THT/Diode_Bridge_32.0x5.6x17.0mm_P10.0mm_P7.5mm':'GBJ_30.0x4.6mm_P10.0mm_P7.5mm','Varistor/RV_Disc_D15.5mm_W4.2mm_P7.5mm':'NTC_Disc_D16.0mm_W6.0mm_P7.5mm','Converter_DCDC/Converter_DCDC_Murata_CRE1xxxxxxSC_THT':'DCDC_SIP4_11.6x6.0mm',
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
drillset('DCDC_SIP4_11.6x6.0mm',None,'1.0',('2.0','1.4'))      # Mornsun: 1.00 mm holes
f=load('Relay_THT.pretty/Relay_DPDT_Hongfa_HF115F-2Z-x4');f[:]=[x for x in f if not(isinstance(x,list) and x[0]=='pad' and str(x[1]) in('12','22'))];save('Relay_DPST_Hongfa_HF115F-2H',f)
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
# ---------- planar transformer.  Local frame: winding heads at -y (primary) and +y (secondary)
CW,CL=8.9/2,29.1/2          # centre slot half width, half length
XI,XO=17.05,22.40           # outer slots
WIN=XI-CW
def loop(d,H,s): return None
def spiral(offs,J,Ht,Hb):
    """clockwise path (y down). offs: centreline offset of each turn in travel order. J: 't' or 'b' = head that holds the jogs"""
    P=[]
    def arc(cx,cy,r,a0,a1,m=10):
        for i in range(m+1):
            a=math.radians(a0+(a1-a0)*i/m);P.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    yt,yb=-(CL+Ht),CL+Hb
    for d in offs:
        if J=='t':  # start at (+CW, yt-d)
            arc(CW,yt,d,-90,0);arc(CW,yb,d,0,90);arc(-CW,yb,d,90,180);arc(-CW,yt,d,180,270)
        else:
            arc(-CW,yb,d,90,180);arc(-CW,yt,d,180,270);arc(CW,yt,d,-90,0);arc(CW,yb,d,0,90)
    return P
WP,GP_E=2.40,0.60;pp=(WIN-2*GP_E-WP)/3;po=[GP_E+WP/2+pp*i for i in range(4)]      # inner..outer
WS,GS_E=0.70,0.90;ps=(WIN-2*GS_E-WS)/10;so=[GS_E+WS/2+ps*i for i in range(11)]
HTp,HBp,HTs,HBs=2.3,5.45,1.7,2.65
yv=-(CL+1.75);PM=[(x,yv) for x in(-3.0,-1.8,-0.6,0.6,1.8,3.0)]
SV1=[(3.3,CL+1.0),(2.2,CL+1.0)];SV3=[(-0.5,CL+2.6),(0.6,CL+2.6)];YP=-(CL+HTp+WIN-GP_E+2.6);YS=CL+HBp+WIN-GP_E+3.0+1.4;SV2=[(-0.7,YS),(0.7,YS)]
P1=[(6.2+1.5*i,YP) for i in range(4)];P2=[(-6.2-1.5*i,YP) for i in range(4)];S1=[(-10.5-1.5*i,YS) for i in range(2)];S2=[(10.5+1.5*i,YS) for i in range(2)]
W={}
F=spiral(po[::-1],'t',HTp,HBp);W['F.Cu']=([(6.2,YP),(CW+0.6,-(CL+HTp+po[3]+0.3))]+F+[(-3.0,yv)],WP)
B=spiral(po,'t',HTp,HBp);W['B.Cu']=([(3.0,yv)]+B+[(-CW-0.6,-(CL+HTp+po[3]+0.3)),(-6.2,YP)],WP)
a=spiral(so[::-1],'b',HTs,HBs);W['In1.Cu']=([S1[0]]+a+[SV1[0],SV1[1]],WS)
b=spiral(so,'b',HTs,HBs);W['In2.Cu']=([SV1[0],SV1[1],(-CW+0.5,CL+1.0)]+b+[SV2[1],SV2[0]],WS)
c=spiral(so[::-1],'b',HTs,HBs);W['In3.Cu']=([SV2[1],SV2[0]]+c+[SV3[1],SV3[0]],WS)
d=spiral(so,'b',HTs,HBs);W['In4.Cu']=([SV3[1],SV3[0]]+d+[S2[0]],WS)
if __name__=='__main__':
    n='T1_Planar_E43_8T_44T';f=base(n,'8 : 44 planar transformer for TDK ELP 43/10/28 with I 43/4/28 or ELP 43/10/28',(0,YP-3.5),(0,YS+3),'exclude_from_pos_files exclude_from_bom',[['net_tie_pad_groups',Q('1,PM,2'),Q('3,SA,SB,SC,4')]])
    for num,L,s,dr in(('2',P1,1.5,0.8),('1',P2,1.5,0.8),('PM',PM,1.0,0.5),('3',S1,1.5,0.7),('4',S2,1.5,0.7),('SA',SV1,0.9,0.4),('SB',SV2,0.9,0.4),('SC',SV3,0.9,0.4)):
        for k,(x,y) in enumerate(L): f.append(pth(n,num,x,y,s,s,dr,'circle',k))
    for l,(pts,w) in W.items():
        k=0
        for p,q in zip(pts,pts[1:]):
            if math.hypot(p[0]-q[0],p[1]-q[1])>1e-6: f.append(ln(n,k,p,q,l,w));k+=1
        # wide end pads: join every hole of a terminal on its winding layer
    for l,L,w in(('F.Cu',PM,1.5),('B.Cu',PM,1.5),('F.Cu',P1,1.5),('B.Cu',P2,1.5),('In1.Cu',S1,1.2),('In4.Cu',S2,1.2)): f.append(ln(n,'bar',L[0],L[-1],l,w))
    def cut(x0,x1,y,i,r=0.5):
        o=[];pts=[(x0+r,-y,x1-r,-y),(x1,-y+r,x1,y-r),(x1-r,y,x0+r,y),(x0,y-r,x0,-y+r)]
        for k,q in enumerate(pts): o.append(ln(n,f'e{i}{k}',q[:2],q[2:],'Edge.Cuts',0.1))
        h=r*math.sqrt(.5)
        for k,(cx,cy,a) in enumerate([(x1-r,-y+r,-90),(x1-r,y-r,0),(x0+r,y-r,90),(x0+r,-y+r,180)]):
            pt=lambda t:(r3(cx+r*math.cos(math.radians(t))),r3(cy+r*math.sin(math.radians(t))))
            o.append(['fp_arc',['start',*pt(a)],['mid',*pt(a+45)],['end',*pt(a+90)],['stroke',['width',0.1],['type','solid']],['layer',Q('Edge.Cuts')],['uuid',uid(n,'ea',i,k)]])
        return o
    f+=cut(-CW,CW,CL,'c')+cut(XI,XO,CL,'r')+cut(-XO,-XI,CL,'l')
    f+=rect(n,'k',-21.6,-13.95,21.6,13.95,'F.Fab',0.1)+rect(n,'q',-22.6,-14.7,22.6,14.7,'F.CrtYd',0.05)+rect(n,'q',-22.6,-14.7,22.6,14.7,'B.CrtYd',0.05)
    f.append(['embedded_fonts','no']);save(n,f)
    L=lambda P:sum(math.dist(p,q) for p,q in zip(P,P[1:]));rho=1.72e-8
    for l,(p,w) in W.items(): print(f'{l}: length {L(p)/1000:.3f} m, width {w}, R(70um,25C) {rho*L(p)/1000/(w*1e-3*70e-6)*1e3:.1f} mR')
    print('primary pitch',round(pp,3),'gap',round(pp-WP,3),'jog gap',round(pp*math.cos(math.atan(pp/(2*CW)))-WP,3),'| secondary pitch',round(ps,3),'gap',round(ps-WS,3),'| extents y',round(YP,2),round(YS,2))
