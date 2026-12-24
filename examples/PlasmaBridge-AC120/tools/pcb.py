#!/usr/bin/env python3
"""PlasmaBridge AC120 board: placement, power copper and gate loops by hand, everything else by kiroute.py."""
import sys,json,os
from board import *
from place import W,H,PL,TX,TY,LEG,at
b=Board();b.load(None);b.outline(W,H)
N=IN;F,I1,I2,B='F.Cu','In1.Cu','In2.Cu','B.Cu'
POUR=[]                                # power shapes the router must respect
def pour(net,layers,pts,clr=0.5,prio=5,mw=0.4):
    for l in([layers] if isinstance(layers,str) else layers): b.zone(N[net],l,pts,clr=clr,prio=prio,solid=True,name=net,mw=mw,isl=0);POUR.append((net,l,pts))
def vias(net,pts,s=0.6,d=0.3):
    for x,y in pts: b.via(N[net],x,y,s,d)
def grid(x0,y0,nx,ny,dx=1.2,dy=1.2): return [(x0+dx*i,y0+dy*j) for i in range(nx) for j in range(ny)]
def rect(x0,y0,x1,y1): return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
def tr(net,layer,w,*p): b.seg(N[net],layer,w,*p)
def plane(net,layers,pts,clr=0.3,prio=0,bridge=1.5):      # through-hole pins get four wide spokes so they can be hand soldered
    for l in layers:
        b.zone(N[net],l,pts,clr=clr,prio=prio,solid=False,name=net+' plane',mw=0.25,isl=0);z=b.items[-1];one(z,'connect_pads').insert(1,'thru_hole_only')
        f=one(z,'fill');one(f,'thermal_gap')[1]=0.4;one(f,'thermal_bridge_width')[1]=bridge
# ------------------------------------------------------------------ the two sides of the barrier
PRI=[(0.8,0.8),(74.6,0.8),(74.6,46.6),(93.6,46.6),(93.6,51.0),(104.3,51.0),(104.3,127.2),(44.6,127.2),(44.6,81.6),(0.8,81.6)]
SEC=[(111.7,51.0),(149.0,51.0),(149.0,60.4),(166.0,60.4),(170.0,62.2),(179.2,62.2),(179.2,127.2),(111.7,127.2)]
DOM={'PRI':PRI,'SEC':SEC}
plane('PGND',[F,I1,I2,B],PRI,clr=0.5);plane('SGND',[F,I1,I2,B],SEC,bridge=1.0)
for x,y in(PL[f'H{k}'][:2] for k in(1,2,3,4)):                         # bare board around the mounting screws: 6.2 mm
    P=[(x+6.2*math.cos(math.radians(a)),y+6.2*math.sin(math.radians(a))) for a in range(0,360,20)];b.keep([F,I1,I2,B],[(min(max(p,.1),W-.1),min(max(q,.1),H-.1)) for p,q in P],tracks=False,name='screw')
# ------------------------------------------------------------------ mains input, on both outer layers
for l in(F,B):
    pour('L_IN',l,[(7.9,89.8),(16,85.4),(22.2,85.4),(22.2,89.2),(17,89.4),(12,94.1),(7.9,94.1)],clr=2.5)
    pour('L_F',l,[(40.9,84.6),(45.6,84.6),(45.6,107.5),(53.2,108.6),(53.2,112.6),(45.6,112.6),(44.8,113),(42,117.4),(38.2,117.4),(38.2,114.6),(42,112.5),(42,108.4),(41,105.6),(41,97.4),(30.6,97.4),(30.6,93.4),(40.9,93.4)],clr=2.5)
    pour('N_IN',l,[(7.8,105.3),(25.6,105.3),(26,101.6),(30,101.6),(30,105.3),(30.7,108),(30.7,112),(34.3,112.3),(34.3,120.5),(45.5,120.5),(48,115.6),(57,115.6),(57,126.6),(53.6,126.6),(53.2,121.4),(36,123.4),(13,123.4),(7.8,117)],clr=2.5)
    pour('L_R',l,[(59.6,111.6),(63.4,111.6),(65.4,117),(65.4,126.6),(61.2,126.6),(60,118)],clr=2.5)
    pour('PE',l,[(8,98),(20.2,98),(20.8,94),(24,94),(24,97.5),(22.8,101.4),(8,101.4)],clr=2.5)
tr('XD1',F,1.5,'R1.2','R2.1')
# ------------------------------------------------------------------ +170 V: In1 under each bridge leg, 0.21 mm from the top copper, then a wide band to C4-C6 and BR1
HV170=[(8,5.4),(18,5.4),(18,45.6),(55.5,45.6),(55.5,4.6),(68.6,4.6),(68.6,45.6),(74,47.4),(82,50.6),(82,82),(95,84),(95,99),(84,103),(84,127),(66,127),(66,109),(47,106),(47,84),(1.6,81.4),(1.6,20),(4,14)]
plane('+170V',[I1],HV170,clr=0.6,prio=3,bridge=1.5)
def loc(k,P): return [at(k,x,y) for x,y in P]
for k in(1,2):
    LX=f'LX{k}';A=lambda *p,k=k:at(k,*p);D=f'D{k+1}';rg,rp,lg,lp=(6,7,8,9) if k==1 else (12,13,14,15);cb=22 if k==1 else 25;cv=cb-1;rb=5 if k==1 else 11;U=f'U{k}'
    pour('+170V',F,loc(k,rect(12.3,-20.6,23.7,-9.1)));vias('+170V',loc(k,grid(13.6,-19.8,9,1,1.1)+grid(14.7,-16.8,4,4,2.2,2.0)))
    lx=[(19.2,-8.1),(23.6,-8.1),(23.6,8),(12.4,8),(12.4,-.8),(10.9,-.8),(10.9,-2.0),(19.2,-2.4)]
    pour(LX,F,loc(1,lx) if k==1 else [A(19.2,-8.1),A(23.6,-8.1),(71,20.6),(75.2,20.6),(75.2,24.2),(71,25.4),A(23.6,5),A(23.6,8),A(12.4,8),A(12.4,-.8),A(10.9,-.8),A(10.9,-2.0),A(19.2,-2.4)],clr=.4)
    vias('PGND',loc(k,[(18.2,11),(18.2,12.4),(18.2,13.8)]+grid(18.2,15.6,5,1,1.1)))
    # gate loops
    tr(f'OH{k}',F,.5,U+'.15',f'R{rg}.1');tr(f'GH{k}',F,.6,f'R{rg}.2',A(15.46,-3.2));tr(LX,F,.5,U+'.14',A(11,-1.905),f'R{rp}.2')
    tr(LX,F,.4,f'C{cb}.2',A(8.2,-5.6),A(8.2,-1.905));tr(f'BST{k}',F,.5,U+'.16',A(5.4,-4.5),f'C{cb}.1');tr(f'BST{k}',F,.5,f'C{cb}.1',A(6.6,-7.6),D+'.1')
    tr(f'BR{k}',F,.5,D+'.2',f'R{rb}.1');tr(f'OL{k}',F,.5,U+'.10',f'R{lg}.1');tr(f'GL{k}',F,.6,f'R{lg}.2',A(10.3,4.4),A(10.3,10.7),f'R{lp}.1',A(15.46,11.775))
    # 12 V for the driver runs under its body, from the input side to the low-side output side
    tr('+12V_P',F,.5,U+'.3',A(-2.5,-1.905),A(-2.5,4.445),U+'.8');tr('+12V_P',F,.5,A(-2.5,4.445),A(1.6,4.445),A(2.4,3.6),A(2.4,1.905),U+'.11',A(6.2,1.7),f'C{cv}.1')
pour('+170V',F,rect(11.9,5.9,17.3,8.9));vias('+170V',grid(12.4,6.6,5,1,1.0));pour('+170V',F,rect(59.0,43.7,64.4,46.1));vias('+170V',grid(59.6,45.5,5,1,0.95))
pour('+170V',F,rect(68.5,110.9,73.2,113.9));vias('+170V',grid(69.2,111.4,2,2,1.0,1.9))
pour('LX1',B,[(4.6,19.4),(15.9,19.4),(17.5,28.4),(69.6,28.4),(69.6,33),(73.4,36),(73.4,51.8),(64.6,51.8),(64.6,47.4),(65.8,46.2),(65.8,33),(4.6,33)],clr=.5);vias('LX1',loc(1,grid(14.7,0,4,4,2.2,2.2)))
pour('LX2',B,loc(2,rect(12.4,-8.2,23.7,2.4)),clr=.5);vias('LX2',loc(2,grid(14.7,-.6,4,2,2.2,2.0)+[(22.6,-7.2),(22.6,-5.8),(22.6,-4.4)]))
pour('LX1',F,[(67.7,46.1),(71.1,46.1),(71.1,48.4),(73.4,48.4),(73.4,51.8),(64.6,51.8),(64.6,48.4),(67.7,48.4)],clr=.4);vias('LX1',grid(65.3,49.6,8,2,1.05,1.2))
pour('XF_P1',F,[(69.5,28),(75.2,28),(75.2,31.2),(71.9,35),(71.9,41.2),(71.1,41.6),(71.1,43.5),(67.7,43.5),(67.7,41.6),(67.1,41.2),(67.1,35),(68.2,31)],clr=.4)
# ------------------------------------------------------------------ controller: straight out to the bridge, then one three-track bundle on B.Cu, right under the whole In2 ground
tr('AOUT',F,.3,'U3.11','R28.1');tr('BOUT',F,.3,'U3.14','R29.1');tr('+12V_P',F,.4,'U3.15','C36.1','C35.1');tr('+12V_P',F,.4,'U3.15',(89.4,67.175),(89.4,64.635),'U3.13');tr('VREF',F,.3,'U3.2',(94.6,67.175),(94.6,63.365),'U3.5')
tr('+12V_P',F,.8,'PS1.4',(85.5,100.7),(85.5,71.0),'C35.1')
tr('PWM_A',F,.3,'R28.2',(81.4,62.1));tr('PWM_B',F,.3,'R29.2',(81.4,65.9));tr('+12V_P',F,.45,'C36.1',(83.9,68.75),(81.4,68.75))
vias('PWM_A',[(81.4,62.1),(37.7,36.0)]);vias('PWM_B',[(81.4,65.9),(36.9,37.1)]);vias('+12V_P',[(81.4,68.75),(33.7,36.2)]);tr('+12V_P',F,.5,(33.7,36.2),'R5.2')
tr('PWM_A',B,.3,(81.4,62.1),(81.4,57.4),(80.0,56.0),(39.1,56.0),(37.7,54.6),(37.7,36.0));tr('PWM_B',B,.3,(81.4,65.9),(80.6,65.1),(80.6,57.4),(79.8,56.6),(38.5,56.6),(36.9,55.0),(36.9,37.1))
tr('+12V_P',B,.6,(81.4,68.75),(79.9,67.25),(79.9,58.1),(79.2,57.4),(38.1,57.4),(36.0,55.3),(36.0,38.5),(33.7,36.2))
# ------------------------------------------------------------------ secondary rectifier. RECT_N fills In1 and In2 under all of it: the return runs 0.21 mm below the pulse, and the planes carry the heat away
C=1.35
for l in(I1,I2): b.zone(N['RECT_N'],l,[(149.3,1),(168,1),(179.2,12)]+[(179.2,60.6),(171.0,60.6),(169.4,61.2),(166.6,59.2),(149.9,59.2)]+[(149.9,50.8),(149.3,50.2)],clr=C,prio=4,name='RECT_N plane',mw=.25,isl=0)
b.zone(N['RECT_N'],B,[(149.9,48.7),(173.3,48.7),(173.3,60.6),(171.0,60.6),(169.4,61.2),(166.6,59.2),(149.9,59.2)],clr=C,prio=4,name='RECT_N plane',mw=.25,isl=0)
pour('SEC_A',F,[(149,23.9),(149,21),(149.5,20.4),(149.5,3),(164.4,3),(164.4,14.9),(169.6,14.9),(169.6,18.3),(161.7,18.3),(161.7,14.8),(156.4,14.8),(156.4,20.0),(153.6,21.4),(153,23.9)],clr=C)
pour('SEC_A',B,rect(149.5,3,164.4,15.4),clr=C);vias('SEC_A',grid(150.6,4.4,2,9,1.6,1.3)+grid(154.4,8.0,4,3,1.75,2.4)+grid(154.4,4.4,6,1,1.75)+grid(162.0,8,2,3,1.4,2.4))
pour('SEC_B',F,[(149,28.1),(152.3,28.1),(152.3,37.2),(157.2,37.2),(157.2,32.2),(160.6,32.2),(160.6,36.2),(169.6,36.2),(169.6,38.9),(165,39.4),(165,47.2),(149.5,47.2),(149.5,31.5),(149,31)],clr=C)
pour('SEC_B',B,rect(149.5,37.0,165,47.2),clr=C);vias('SEC_B',grid(154.4,38.9,4,3,1.75,2.4)+grid(150.6,37.8,2,7,1.6,1.4)+grid(154.4,46.2,6,1,1.75)+grid(162.3,38.9,2,3,1.5,2.4))
pour('RECT_P',F,[(165.7,2.0),(169.4,2.0),(169.4,9.6),(170.6,11.0),(178.9,11.0),(178.9,75.6),(174.8,75.6),(174.8,49.7),(165,49.7),(165,50.6),(162.3,50.6),(162.3,48.6),(171,48.6),(171,35.6),(165.7,34.4),(165.7,19.7),(171,19.7),(171,13.7),(165.7,13.7)],clr=C)
pour('RECT_P',B,[(165.8,2.0),(169.4,2.0),(169.4,9.6),(170.6,11.0),(178.9,11.0),(178.9,75.6),(174.8,75.6),(174.8,49.4),(165.8,47.6)],clr=C)
pour('RECT_P',I2,[(165.7,2.0),(169.4,2.0),(169.4,9.6),(170.6,11.0),(178.9,11.0),(178.9,49.4),(165.7,49.4)],clr=C)
vias('RECT_P',grid(172.2,12.6,4,3,1.75,2.3)+grid(172.2,33.2,4,3,1.75,2.3)+grid(167.4,21,6,5,2.0,2.3)+grid(166.9,3.4,2,4,1.6,2.0)+grid(172.4,42.2,4,3,1.9,2.2)+[(176,58),(177.6,60),(176,62),(177.6,64),(176,66),(177.6,68)])
pour('RECT_N',F,[(157.75,16),(160.4,16),(160.4,19.9),(164.0,21),(164.0,30.6),(155.8,30.9),(155.8,36),(153.65,36),(153.65,25.4),(157.75,20.9)],clr=.5);vias('RECT_N',grid(156.0,24.6,7,4,1.2,1.6)+[(158.6,21.2),(159.8,21.2),(161,22),(154.4,29),(154.4,30.4),(154.4,31.6)])
pour('RECT_N',F,rect(152,51.6,155.9,59.2),clr=.5);vias('RECT_N',[(152.6,52.2),(153.5,52.2),(152.6,53.3),(152.6,54.4),(152.6,55.3),(154.6,55.4),(155.4,55.4),(153.6,55.4)])
pour('RECT_N',F,[(166.7,51.1),(168.1,51.1),(168.1,57.8),(168.8,57.8),(168.8,60.2),(167.3,60.2),(167.3,57.8),(166.7,57.8)],clr=.5,prio=6);vias('RECT_N',[(167.7,58.7),(168.45,58.7),(167.7,59.6),(168.45,59.6)])
pour('SNUB',F,[(159.9,51.7),(162.6,52.3),(164.3,52.4),(164.3,53.9),(161.3,55),(161.3,59.1),(159.9,59.1)],clr=C)
pour('VCLAMP',F,[(169.6,51.1),(173.4,51.6),(173.4,55),(172.2,61.6),(170.4,61.6),(169.6,57.6)],clr=C)
tr('VCL_M',F,1.0,'R18.2',(164.6,61.2),'R57.1')
# ------------------------------------------------------------------ output
pour('+120V_OUT',F,[(150.5,67.6),(168.4,67.6),(168.4,88),(172.4,92.5),(172.4,97),(165,97),(157.5,101),(152.5,101),(152.5,104.8),(147.3,104.8),(147.3,96.6),(150.5,96.6)],clr=.6)
pour('+120V_OUT',B,[(153.2,70),(168.4,70),(168.4,88),(172.4,92.5),(172.4,97),(165,97),(157.5,101),(153.2,101)],clr=.6)
tr('RECT_N',F,.3,'R46.1',(153.3,64.6),(153.3,60.0),'R23.2')
tr('PGND',F,.5,'U2.9',at(2,6.0,5.2),at(2,6.0,8.4));vias('PGND',[at(2,6.0,8.4)]);tr('PGND',F,.5,'U1.9',at(1,6.0,5.2),at(1,6.0,8.4));vias('PGND',[at(1,6.0,8.4)])
vias('SGND',grid(143.4,55.0,3,3,1.0,1.0))
json.dump(dict(dom=DOM),open('/tmp/ac_dom.json','w'))
def finish():
    MN={N[k] for k in('L_F','N_IN','L_R','XD1')};HN={N[k] for k in('SEC_A','SEC_B','RECT_P','SNUB','VCLAMP','VCL_M')}
    def inside(P_,x,y):
        c=False
        for (x0,y0),(x1,y1) in zip(P_,P_[1:]+P_[:1]):
            if (y0>y)!=(y1>y) and x<(x1-x0)*(y-y0)/(y1-y0)+x0: c=not c
        return c
    def ds(x,y,a,q):
        L=(q[0]-a[0])**2+(q[1]-a[1])**2;t=max(0,min(1,((x-a[0])*(q[0]-a[0])+(y-a[1])*(q[1]-a[1]))/L)) if L else 0;return math.hypot(x-a[0]-t*(q[0]-a[0]),y-a[1]-t*(q[1]-a[1]))
    edge=lambda P_,x,y:min(ds(x,y,p,q) for p,q in zip(P_,P_[1:]+P_[:1]))
    segs=[((one(i,'start')[1:3]),(one(i,'end')[1:3]),one(i,'width')[1]/2,str(one(i,'net')[1])) for i in b.items if i[0]=='segment'];vs=[(one(i,'at')[1],one(i,'at')[2],one(i,'size')[1]/2) for i in b.items if i[0]=='via'];n=0
    for dom,net,clr in((SEC,'SGND',.42),(PRI,'PGND',.55)):
        xs=[p[0] for p in dom];ys=[p[1] for p in dom]
        for i in range(int((max(xs)-min(xs))/2)):
            for j in range(int((max(ys)-min(ys))/2)):
                x,y=min(xs)+1+2*i,min(ys)+1+2*j
                if not inside(dom,x,y) or edge(dom,x,y)<.8: continue
                if any(math.hypot(x-PL[f'H{k}'][0],y-PL[f'H{k}'][1])<6.8 for k in(1,2,3,4)): continue
                if any(math.hypot(x-v[0],y-v[1])<3.4 for v in vs if v[2]==.301): continue
                if any(math.hypot(x-v[0],y-v[1])<v[2]+.3+clr for v in vs) or any(ds(x,y,a,q)<w+.3+clr+(1.2 if m in HN else 0) for a,q,w,m in segs): continue
                if any(math.hypot(max(0,abs((x-p['x'])*math.cos(math.radians(p['a']))-(y-p['y'])*math.sin(math.radians(p['a'])))-p['sx']/2),max(0,abs((x-p['x'])*math.sin(math.radians(p['a']))+(y-p['y'])*math.cos(math.radians(p['a'])))-p['sy']/2))<(2.9 if p['net'] in MN else 1.75 if p['net'] in HN else .35+clr) for p in b.pads): continue
                if any(inside(P_,x,y) or edge(P_,x,y)<.3+max(clr,.5 if m not in('L_IN','L_F','N_IN','L_R','PE') else 2.6) for m,l,P_ in POUR): continue
                if net=='PGND' and (inside(HV170,x,y) or edge(HV170,x,y)<1) and (i%3 or j%3): continue
                b.via(N[net],x,y,0.6,0.3);vs.append((x,y,.301));n+=1
    print(n,'stitching vias')
if __name__=='__main__':
    rf=HERE+'/routes.json'
    if os.path.exists(rf) and '--bare' not in sys.argv:
        R=json.load(open(rf))
        for net,l,w,p,q in R['seg']: b.seg(net,l,w,tuple(p),tuple(q))
        for net,x,y,s,d in R['via']: b.via(net,x,y,s,d)
    if '--stage' in sys.argv: b.write(sys.argv[-1]);sys.exit()
    finish()
    try: import silk;silk.draw(b)
    except ImportError: pass
    b.write(ROOT+'/PlasmaBridge_AC120.kicad_pcb')
