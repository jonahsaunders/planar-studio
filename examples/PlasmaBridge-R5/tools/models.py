"""Give every land pattern a 3D model inside the project, so the board shows complete on any computer.
KiCad library models are copied (CC-BY-SA 4.0 with the KiCad library exception). Parts KiCad has no model for are built here with CadQuery."""
import os,shutil,glob
from sx import parse,dump,Q,find,one
HERE=os.path.dirname(os.path.abspath(__file__));M=HERE+'/../models';KM=os.environ.get('KB','')+'/share/kicad/3dmodels'
CUSTOM={}      # land pattern -> (file, z offset, rotation)
def own(fp,name,z=0,rot=0): CUSTOM[fp]=(name,z,rot)
own('Fuse_Littelfuse-NANO2-451_453','Fuse_Nano2_6.1x2.7mm');own('Infineon_PG-TDSON-8_6.15x5.15mm','PG-TDSON-8');own('Transformer_CurrentSense_8.4x7.2mm','CT_FC-SCT5.0')
own('DCDC_50.8x25.4mm_LD','DCDC_50.8x25.4x12mm');own('L_Toroid_Vertical_L22.3mm_W11.5mm_P10.2mm','Choke_Toroid_22.3x11.5mm');own('Lug_M4','Terminal_M4_ring');own('T1_PlanarStudio_E43_6T_32T','Core_ELP43_I43')
own('MountingHole_3.2mm_M3','Screw_M3_standoff');own('TestPoint_Pad_D1.5mm','TestPoint_D1.5mm');own('Relay_DPST_Hongfa_HF115F-2H','Relay_HF115F-2H')
own('USB_C_Receptacle_HRO_TYPE-C-31-M-12',None);own('SW_Push_1P1T_XKB_TS-1187A','Switch_TS-1187A')
def build():
    import cadquery as cq
    os.makedirs(M,exist_ok=True);C=lambda r,g,b:cq.Color(r,g,b);TIN=C(.78,.78,.8);BLK=C(.1,.1,.11);CU=C(.72,.38,.18);GOLD=C(.83,.66,.25);FER=C(.22,.22,.24);GRY=C(.55,.56,.6);WHT=C(.92,.92,.9)
    B=lambda x,y,z,cx=0,cy=0,z0=0:cq.Workplane('XY').box(x,y,z,centered=(True,True,False)).translate((cx,cy,z0));Cy=lambda d,h,x=0,y=0,z0=0:cq.Workplane('XY').circle(d/2).extrude(h).translate((x,y,z0))
    def out(name,*p):
        a=cq.Assembly(name=name)
        for i,(s,c) in enumerate(p): a.add(s,name=f'p{i}',color=c)
        a.export(f'{M}/{name}.step')
    out('Fuse_Nano2_6.1x2.7mm',(B(3.6,2.6,2.6),WHT),(B(1.3,2.69,2.69,-2.4),TIN),(B(1.3,2.69,2.69,2.4),TIN))
    ld=B(.65,.42,.25,-2.75,1.905)
    for y in(.635,-.635,-1.905): ld=ld.union(B(.65,.42,.25,-2.75,y))
    for y in(1.905,.635,-.635,-1.905): ld=ld.union(B(.5,.42,.25,2.85,y))
    out('PG-TDSON-8',(B(5.7,5.1,1.0,0,0,.02).edges('|Z').fillet(.15),BLK),(ld.union(B(4.0,4.3,.25,.8)),TIN),(Cy(.5,.02,-2.2,2.0,1.02),WHT))
    pins=None
    for x,y in((-3.55,-1.85),(-3.55,0),(-3.55,1.85),(3.55,-1.85),(3.55,0),(3.55,1.85)): b=B(1.3,.8,.4,x,y);pins=b if pins is None else pins.union(b)
    out('CT_FC-SCT5.0',(B(6.6,6.6,1.6,0,0,.4),BLK),(B(5.6,6.0,3.6,0,0,2.0),FER),(pins.union(B(1.6,1.2,.4,0,-2.62)).union(B(1.6,1.2,.4,0,2.62)),TIN),(B(1.2,6.6,1.0,0,0,3.0),CU))
    p=None
    for x,y in((-22.86,-7.62),(-22.86,-2.54),(-22.86,7.62),(22.86,10.16),(22.86,0),(22.86,-10.16)): b=Cy(1.0,5.0,x,y,-4.0);p=b if p is None else p.union(b)
    out('DCDC_50.8x25.4x12mm',(B(50.8,25.4,11.5,0,0,.5).edges('|Z').fillet(1.0),BLK),(p,TIN),(B(30,14,.03,0,0,12.0),GRY))
    ring=cq.Workplane('XZ').circle(8.6).circle(4.9).extrude(7.4).translate((0,3.7,11.9));w=None
    import math
    for i in range(30):
        a=i*12+6;t=cq.Workplane('XZ').rect(6.0,1.0).extrude(9.6).edges('|Y').fillet(.3).translate((0,4.8,0)).translate((6.8,0,0)).rotate((0,0,0),(0,1,0),a).translate((0,0,11.9));w=t if w is None else w.union(t)
    out('Choke_Toroid_22.3x11.5mm',(ring,FER),(w,CU),(B(1.0,.9,5.5,0,5.1,-3).union(B(1.0,.9,5.5,0,-5.1,-3)),CU))
    out('Terminal_M4_ring',(Cy(8.0,1.0).cut(Cy(4.3,1.0)).union(B(5.0,9,1.0,0,7.5)),TIN),(Cy(7.0,3.0,0,0,1.0).cut(cq.Workplane('XY').polygon(6,3.4).extrude(2).translate((0,0,2.2))),GRY),(Cy(3.9,12,0,0,-9),GRY),(cq.Workplane('XY').polygon(6,8.1).extrude(3.2).translate((0,0,-4.8)),GRY))
    e=B(43.2,27.9,9.5,0,0,-9.5+1.62+.0).cut(B(35.4-8.1,30,5.4).translate((0,0,0)).translate((0,0,1.62-5.4))).union(B(8.1,27.9,5.4,0,0,1.62-5.4))
    zt=1.62+1.89                          # legs meet the plate above the board
    e=B(43.2,27.9,4.1,0,0,zt-9.5).union(B(8.1,27.9,5.4,0,0,zt-5.4)).union(B(3.9,27.9,5.4,-19.65,0,zt-5.4)).union(B(3.9,27.9,5.4,19.65,0,zt-5.4))
    out('Core_ELP43_I43',(e.edges('|Z').fillet(.4),FER),(B(43.2,27.9,4.1,0,0,zt+.05).edges('|Z').fillet(.4),FER))
    out('Screw_M3_standoff',(Cy(5.5,2.0,0,0,0).cut(cq.Workplane('XY').polygon(6,2.9).extrude(1.5).translate((0,0,.6))),GRY),(Cy(2.9,8,0,0,-7),GRY),(cq.Workplane('XY').polygon(6,6.3).extrude(10).translate((0,0,-11.62)),GOLD))
    out('Switch_TS-1187A',(B(5.1,5.1,1.2,0,0,.1).edges('|Z').fillet(.3),BLK),(B(4.7,4.7,.2,0,0,1.3).edges('|Z').fillet(.4),TIN),(Cy(2.0,.4,0,0,1.4),BLK),(B(.9,.7,.2,-3,1.875).union(B(.9,.7,.2,3,1.875)).union(B(.9,.7,.2,-3,-1.875)).union(B(.9,.7,.2,3,-1.875)),TIN))
    out('TestPoint_D1.5mm',(Cy(1.4,.05),GOLD))
    k=None
    for x,y in((0,0),(0,-7.5),(20.16,0),(20.16,-7.5),(25.2,0),(25.2,-7.5)): b=B(.9,.5,3.8,x,y,-3.5);k=b if k is None else k.union(b)
    out('Relay_HF115F-2H',(B(29,12.7,15.4,11.4,-3.75,.3).edges('|Z').fillet(.6),C(.16,.17,.2)),(k,TIN),(B(18,6,.03,11.4,-3.75,15.7),WHT))
def attach(folder):
    os.makedirs(M,exist_ok=True)
    if not all(os.path.exists(f'{M}/{v[0]}.step') for v in CUSTOM.values() if v[0]): build()
    done=0;bad=[]
    for f in sorted(glob.glob(folder+'/*.kicad_mod')):
        d=parse(open(f).read());n=os.path.basename(f)[:-10];old=find(d,'model');d[:]=[e for e in d if not(isinstance(e,list) and e[0]=='model')]
        c=CUSTOM.get(n)
        if c and c[0]: m=['model',Q('${KIPRJMOD}/models/'+c[0]+'.step'),['offset',['xyz',0,0,c[1]]],['scale',['xyz',1,1,1]],['rotate',['xyz',0,0,c[2]]]]
        else:
            if not old: bad.append(n);continue
            m=old[0];src=str(m[1]).split('}/',1)[1];p=f'{KM}/{src}'
            if not os.path.exists(p): p=HERE+'/../../coil-tile/kicad/3dmodels/'+src
            b=os.path.basename(src)
            if not os.path.exists(p) and not os.path.exists(f'{M}/{b}'): bad.append(n+' '+src);continue
            if os.path.exists(p): shutil.copy(p,f'{M}/{b}')
            m[1]=Q('${KIPRJMOD}/models/'+b)
        i=next((i for i,e in enumerate(d) if isinstance(e,list) and e[0]=='embedded_fonts'),len(d));d.insert(i+1,m) if i<len(d) else d.append(m)
        open(f,'w').write(dump(d)+'\n');done+=1
    print('models attached',done,'without a model',bad or 'none')
