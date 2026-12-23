#!/usr/bin/env python3
"""PlasmaBridge R5 board: placement, power and high-voltage copper by hand, digital tracks in digital.py, small signals by kiroute.py."""
import sys,json
from board import *
from place import W,H,PL,LX0,LP,LYT,LYB
b=Board();b.load(None);b.outline(W,H)
N=IN;xy=b.xy
F,I1,I2,I3,I4,B='F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'
POUR=[]                                # power shapes the router must respect
def pour(net,layer,pts,clr=0.5,prio=5,mw=0.4,plane=False):
    clr=max(clr,0.57) if net in('LX1','LX2','+120V','XF_P1') else clr;b.zone(N[net],layer,pts,clr=clr,prio=prio,solid=True,name=net,mw=mw,isl=0)
    POUR.append((net,layer,pts))
def vias(net,pts,s=0.7,d=0.35):
    for x,y in pts: b.via(N[net],x,y,s,d)
def grid(x0,y0,nx,ny,dx=1.2,dy=1.2): return [(x0+dx*i,y0+dy*j) for i in range(nx) for j in range(ny)]
def tr(net,layer,w,*p): b.seg(N[net],layer,w,*p)
# ------------------------------------------------------------------ domains (edges of the ground planes)
PRI=[(0.7,0.7),(62,0.7),(62,46.6),(51.2,46.6),(51.2,76),(26.2,76),(26.2,78.4),(21.2,78.4),(21.2,81.1),(13,81.1),(13,100),(17,102.5),(17,109),(0.7,109)]
SEC=[(16.6,82.2),(22.3,82.2),(22.3,79.8),(26.2,79.8),(26.2,81.2),(54.3,81.2),(54.3,52.7),(62.4,52.7),(62.4,66.5),(108,66.5),(108,100.5),(130.2,100.5),(130.2,115.2),(113.2,115.2),(113.2,141.6),(107,143),(107,151.3),(2,151.3),(2,142.4),(30.4,142.4),(30.4,101),(26.5,99.4),(16.6,93)]
ISO=[(119.4,125),(119.4,119.6),(128.4,119.6),(128.4,151.3),(110.4,151.3),(110.4,144.4),(119.4,144.4)]
DOM={'PRI':PRI,'SEC':SEC,'ISO':ISO}
def plane(net,layers,pts,clr=0.25,prio=0):
    b.items_zone_start=len(b.items)
    for l in layers:
        b.zone(N[net],l,pts,clr=clr,prio=prio,solid=False,name=net+' plane',mw=0.5 if l==F else 0.25,isl=0)
        z=b.items[-1];c=one(z,'connect_pads');c.insert(1,'thru_hole_only')
        f=one(z,'fill');one(f,'thermal_gap')[1]=0.35;one(f,'thermal_bridge_width')[1]=1.0
plane('PGND',[F,B],PRI,clr=0.55);plane('PGND',[I1,I3,I4],PRI,clr=0.4);plane('SGND',[F,I1,I4,B],SEC);plane('+3V3',[I3],SEC);plane('GND_ISO',[F,I1,I4,B],ISO)
# 120 V fills the primary side about 1.75 mm inside the ground planes above and below it. It clears the mounting screw, the T1 pins, the high-side gate tracks and PS2.
P120=[(10.2,2.45),(56.9,2.45),(56.9,45.0),(54.4,45.0),(50.4,49.0),(26.8,49.0),(26.8,65.2),(11.5,80.5),(11.5,107.3),(2.45,107.3),(2.45,10.2)]
b.zone(N['+120V'],I2,P120,clr=0.4,prio=3,solid=False,name='+120V',mw=0.3,isl=0);z=b.items[-1];one(z,'connect_pads').insert(1,'thru_hole_only');one(one(z,'fill'),'thermal_bridge_width')[1]=1.2
# ------------------------------------------------------------------ input
pour('IN_P',F,[(6,14.4),(14,8.6),(17.3,8.6),(17.3,13.2),(12,17.6),(6,17.6)],clr=0.8)
pour('VFUSE',F,[(19.7,8.6),(27,6.3),(31,6.3),(31,9.6),(27,16.4),(22.3,16.4),(19.7,13.2)],clr=0.8)
pour('+120V',F,[(35,8.2),(38,8.2),(38,11.4),(35.6,17),(35.6,33),(32.4,33),(32.4,18)],clr=0.6)
# ------------------------------------------------------------------ bridge
for x,lx in((46,'LX1'),(32,'LX2')):
    pour('+120V',F,[(x-7.5 if x==46 else x-7,39.6),(x+4.3 if x==46 else x+4.8,39.6),(x+4.3 if x==46 else x+4.8,47.6),(x+2.9,48.9),(x-2.9,48.9),(x-7,45.4)] if x==32 else [(38.6,39.6),(51.9,39.6),(51.9,46.4),(49.0,48.9),(43.1,48.9),(38.6,45.4)],clr=0.4)
    vias('+120V',grid(x-1.5,42.4,5,1,1.1)+grid(x-1.6,44.9,4,4,1.07,1.07)+[(x-3.6,44.6),(x-3.6,46),(x-3.6,47.4),(x+3.6,44.6),(x+3.6,46.0)])
    tr('+120V',F,1.0,(x-6.7,57.9),(x-6.7,56.5)) if x==32 else None;vias('+120V',[(x-6.7,57.9)] if x==32 else [])
    vias('PGND',grid(x-1.6,64.9,4,2,1.0,1.1));vias('PGND',[(x-1.88,64.0),(x-0.35,64.0),(x+0.45,64.0)],0.6,0.3)
for n_,x in(('LX1',46),('LX2',32)): pour(n_,B,[(x-2.6,56.8),(x+2.6,56.8),(x+2.6,61.9),(x-2.6,61.9)],clr=0.45);vias(n_,grid(x-1.6,57.7,4,4,1.07,1.07))
pour('LX1',F,[(42.6,49.3),(49.9,49.3),(52.4,47.0),(52.4,46.6),(55.6,46.6),(55.6,49.5),(53.88,49.5),(53.05,50.33),(53.05,51.7),(52.7,52.05),(52.7,57.5),(49.4,60.8),(49.4,62.2),(42.6,62.2)],clr=0.35)
pour('LX2',F,[(28.6,49.3),(39.8,49.3),(39.8,58.6),(35.4,58.6),(35.4,62.2),(28.6,62.2)],clr=0.35)
pour('LX2',B,[(35.4,50.4),(41.4,50.4),(41.4,38.4),(64.6,38.4),(64.6,32.2),(37.4,32.2),(35.4,34.2)],clr=0.6)
vias('LX2',grid(36.9,54.3,3,4,1.2,1.2));pour('LX2',B,[(35.4,50),(39.9,50),(39.9,58.6),(35.4,58.6)],clr=0.6,prio=6)
pour('XF_P1',F,[(58.1,46.6),(60.3,46.6),(60.3,41.2),(58.7,41.2),(58.7,38.7),(64.6,38.7),(64.6,46.2),(61.4,49.4),(58.1,49.4)],clr=0.6)
# ------------------------------------------------------------------ transformer secondary and rectifier (creepage by layout, 1.4 kV)
C=1.2
def tabB(net,x0,y0,x1,y1): pour(net,B,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],clr=C)
Y1_,Y2_,Y3_,Y4_=20.4,31.8,43.2,54.6
pour('SEC_A',F,[(136.8,24.5),(141.6,16.8),(149.97,16.8),(149.97,24.1),(141.9,24.1),(139.1,27.8),(139.2,33.0),(144.6,33.0),(144.6,35.1),(136.8,35.4)],clr=C)
pour('SEC_B',F,[(136.8,39.6),(139.4,39.6),(139.4,44.4),(144.6,44.4),(144.6,46.5),(142.4,50.9),(149.97,50.9),(149.97,58.2),(141.6,58.2),(136.8,52.0)],clr=C)
for net,y in(('M1',Y2_),('M2',Y3_)):
    pour(net,F,[(147.03,y-3.6),(154.1,y-3.6),(154.1,y+1.2),(160.6,y+1.2),(160.6,y+3.6),(147.03,y+3.6)],clr=C);tabB(net,148.72,y-3.6,157.5,y+3.6)
    vias(net,grid(149.1,y-2.9,4,6,1.3,1.16));tr(net,F,1.6,(143.2,y-2.3),(148,y-2.3))
for net,y in(('M3',Y1_),('M4',Y4_)):
    pour(net,F,[(152.4,y-3.4),(165.9,y-3.4),(165.9,y+3.6),(159.0,y+3.6),(159.0,y-1.2),(152.4,y-1.2)],clr=C);tabB(net,156.4,y-3.6,165.9,y+3.6)
    vias(net,grid(160.0,y-2.9,5,6,1.25,1.16));tr(net,F,1.6,(165,y+2.3),(169.8,y+2.3))
for net,y in(('SEC_A',Y1_),('SEC_B',Y4_)): tr(net,F,1.6,(149.0,y+2.3),(153.8,y+2.3));vias(net,grid(146.0,y-2.9,4,6,1.2,1.16));tabB(net,145.4,y-3.6,150.4,y+3.6)
pour('RECT_P',F,[(162.96,28.3),(171.2,28.3),(181.4,39.6),(181.4,45.6),(177.6,48.0),(177.6,52.2),(175.6,52.2),(175.6,46.7),(162.96,46.7)],clr=C)
for y in(Y2_,Y3_): tr('RECT_P',F,1.6,(159.2,y-2.3),(164,y-2.3))
tabB('RECT_P',163.0,28.3,170.2,46.7);vias('RECT_P',grid(163.62,Y2_-2.9,4,6,1.2,1.16)+grid(163.62,Y3_-2.9,4,6,1.2,1.16))      # kept left so a 4 mm return fits between them and L1
tr('M5',F,1.8,'D12.1','D13.2')
pour('VCLAMP',F,[(166.08,62.45),(181.05,62.45),(181.05,65.2),(166.08,65.2)],clr=C)
tr('CLM',F,1.0,'C28.2','C29.1')
# RECT_N joins the two negative rows to L4 on In4, 0.35 mm under the return trunk
Yn1,Yn2=Y1_-2.3,Y4_-2.3
vias('RECT_N',[(168.83+dx,y+dy) for y in(Yn1,Yn2) for dx in(0,.7) for dy in(-.7,0,.7)],0.6,0.3);pour('RECT_N',F,[(168.35,Yn1-1),(171.6,Yn1-1),(171.6,Yn1+1),(168.35,Yn1+1)],clr=C)
pour('RECT_N',I4,[(168.1,Yn1-1.2),(174.6,Yn1-1.2),(176.8,15.3),(181.2,15.3),(181.2,18.7),(177.4,21.4),(174.8,24.0),(174.8,51.0),(172.8,53.0),(168.1,53.0),(168.1,51.0),(170.9,51.0),(171.7,50.2),(171.7,20.4),(170.9,19.6),(168.1,19.6)],clr=C)
tr('RECT_N',B,1.5,(169.2,52.3),(170.4,53.5),(170.4,59.3),(168.5,61.2),(158.6,61.2),(157.8,61.2));vias('RECT_N',[(157.95,61.36)],0.7,0.35);tr('RECT_N',F,0.8,(157.95,61.36),'C29.2')
def chain_tr(refs,w,net):
    for i,(p,q) in enumerate(zip(refs,refs[1:]),1): tr(net+str(i),F,w,p+'.2',q+'.1')
rr=lambda p,a,c:[f'{p}{i}' for i in range(a,c+1)]
chain_tr(rr('R',13,17),1.2,'VC');chain_tr(rr('R',21,25),1.2,'VB');chain_tr(rr('R',29,38),1.2,'RO');chain_tr(rr('R',63,86),1.0,'HD')
for k in range(1,3):
    for net,a in(('LN',3+k),('LP',k)): tr(net+str(k),F,3.0,f'L{a}.2',f'L{a+1}.1');tr(net+str(k),B,3.0,f'L{a}.2',f'L{a+1}.1')
# ------------------------------------------------------------------ VX, output damping
pour('VX',F,[(219.0,41.0),(221.8,41.0),(221.8,39.65),(224.4,39.65),(224.4,42.7),(231.2,42.8),(231.2,44.4),(219.0,45.6)],clr=C)
tr('VX',B,2.6,'L3.2',(219.3,60.4),(217.0,63.2),(204,68.6),(162.3,68.6),(162.3,80.5),(155.7,87.1),(142.6,87.1),(140.9,88.8),(140.9,104.6))
vias('VX',[(217.2,62.6),(217.2,63.6),(217.2,64.6)]);tr('VX',F,1.4,'R21.1',(186.8,68.6));vias('VX',[(186.8,69.4),(186.8,68.4)])
tr('VX',F,2.4,(219.3,46),(219.3,61),(217.4,63.2))
tr('CXM',F,1.0,'C33.2','C34.1');tr('XR0',F,2.0,(229.6,38.3),'R18.1');tr('XR1',F,2.0,'R18.2','R19.1');tr('XR2',F,2.0,'R19.2','R20.1')
# ------------------------------------------------------------------ return: load current on In2, control-side ground on In3, one above the other
RT=4.0;XR=172.89          # one width from end to end; XR is midway between the RECT_P vias and L1 pin 1, 3.3 mm from each (1.72 kV)
tr('OUT_RTN',I2,RT,'J3.1',(229.6,30),(174.89,30),(XR,32),(XR,74.8),(170.89,76.8),(155.6,76.8),(152,80.4),(144.4,80.4),(134.4,90.4),(134.4,146.2),(135.1,146.9),(138.6,146.9))
tr('OUT_RTN',I2,2.6,(134.4,92.0),(131.8,94.6),(130,94.6))
tr('SGND',I3,RT,'L6.2',(219.3,26.0),(215.3,30),(174.89,30),(XR,32),(XR,71.0),(170.89,73.0),(152,73.0),(149,76.0))
pour('OUT_RTN',F,[(229.2,15.2),(246,12),(246,16),(232.8,18.8),(229.2,18.8)],clr=C);vias('OUT_RTN',[(236.5,15.0),(236.5,16.2),(237.7,14.8),(237.7,16.0)])
tr('OUT_RTN',I2,RT,(237.1,15.6),(240.55,19.05))
tr('OUT_RTN',F,1.8,(223.1,31.65),(223.1,30.4));vias('OUT_RTN',[(222.5,29.6),(223.7,29.6),(222.5,30.7),(223.7,30.7)])
for n,x,y in(('OUT_RTN',154.96,76.2),('SGND',149.04,75.4)): vias(n,grid(x-.36,y,2,3,.72,.8),0.6,0.3)
b.zone(N['SGND'],I3,[(135.2,72.6),(152.0,72.6),(152.0,81.0),(141.0,81.0),(139.6,83.4),(139.6,86.4),(136.4,89.6),(136.4,99.6),(132.4,103.6),(132.4,107.2),(127.4,107.2),(127.4,103.9),(135.2,90)],clr=0.35,prio=2,name='SGND link',isl=0)
for l in(F,B): b.zone(N['SGND'],l,[(135.5,71.4),(145.4,71.4),(148.6,74.4),(150.0,74.6),(150.0,78.2),(146.0,79.4),(140.6,79.8),(135.5,80.8)],clr=0.3,prio=1,name='SGND at the shunt',isl=0)
vias('SGND',[(136.2,73),(136.2,74.8),(136.2,78.6),(138,73),(140,73),(142,73),(144,73)],0.6,0.3)
vias('OUT_RTN',[(129.96,93.7),(129.96,94.6),(129.96,95.5)],0.6,0.3)
# Kelvin sense and its amplifier
tr('OUT_RTN',F,0.3,'R109.1',(146.62,79.9));vias('OUT_RTN',[(146.62,79.9)],0.6,0.3);tr('SGND',F,0.3,'R110.1',(149.0,76.0))      # OUT_RTN is sensed on the In2 tail behind the shunt pad, which carries no load current
tr('SH_P',F,0.3,'R109.2','C63.1',(142.6,78.54),'U5.3');tr('SH_N',F,0.3,'R110.2','C63.2',(142.6,76.26),'U5.4')
# ------------------------------------------------------------------ strike drive
for y0 in(71.4,79.0):      # milled slots between the open relay contacts
    b.line('Edge.Cuts',0.1,(115.7,y0+.5),(115.7,y0+4.66));b.line('Edge.Cuts',0.1,(116.7,y0+.5),(116.7,y0+4.66));b.arc('Edge.Cuts',0.1,(115.7,y0+.5),(116.2,y0),(116.7,y0+.5));b.arc('Edge.Cuts',0.1,(116.7,y0+4.66),(116.2,y0+5.16),(115.7,y0+4.66))
pour('SEC_B',F,[(136.8,50.4),(138.2,52),(138.2,59.8),(133.4,64.7),(119.0,64.7),(114.3,69.4),(114.3,74),(113.0,74),(113.0,68.7),(118.4,63.3),(132.8,63.3),(136.8,59.2)],clr=C)
tr('SEC_A',B,0.96,'T1.3',(138.75,34.55),(144.04,34.55),(144.04,43.6),(137.6,50.0),(137.5,60),(124.2,73.3),(124.2,84.6),(121.7,87.1),(116.4,87.1),(113.66,84.3));tr('SEC_A',B,0.8,(113.66,84.4),'K1.21')
pour('KA',F,[(117.9,73.2),(121.6,69.5),(126.7,69.5),(126.7,71.0),(122.6,71.0),(119.5,74.1),(119.5,74.8),(117.9,74.8)],clr=C)
pour('LI',F,[(123.3,74.3),(131.4,75.6),(131.4,77.0),(123.3,75.6)],clr=C)
pour('KB',F,[(117.9,80.8),(119.5,80.8),(123.5,84.4),(123.5,85.9),(120.1,85.9),(117.9,83.0)],clr=C)
pour('KR',F,[(120.1,89.3),(123.5,89.3),(124.6,91.8),(124.6,96.2),(123.4,96.2),(123.4,92.9),(121.2,90.8),(120.1,90.8)],clr=C)
tr('U0',F,0.8,'R27.2',(129.8,86.8),(134.5,91.5),(134.5,120.0),(138.0,123.5),'D15.1')
for i in range(6):
    x=LX0+LP*i;h=LP/2;n0='OUT_RTN' if i==0 else f'S{i}';c=41+2*i;yt,yb=LYT,LYB
    tr(f'LA{i}',F,1.8,f'D{15+4*i}.2',f'D{14+4*i}.1');tr(f'LB{i}',F,1.8,f'D{16+4*i}.1',f'D{17+4*i}.2');tr(f'U{i}',F,1.8,f'D{15+4*i}.1',f'D{16+4*i}.2')
    if i<5: tr(f'U{i}',F,1.8,(x+h,yt+5.1),(x+h+1.2,yt+3.9));tr(f'U{i}',F,1.3,(x+h+1.2,yt+3.9),f'C{c+1}.1')
    if i: tr(f'U{i}',F,1.8,(x,yt+5.1),(x-1.2,yt+3.9));tr(f'U{i}',F,1.3,(x-1.2,yt+3.9),f'C{c-1}.2')
    if i: tr(n0,F,1.8,(x-h,yt+21.5),(x,yt+21.5));tr(n0,F,1.8,(x-h,yt+21.5),(x-h-1.2,yb-3.7));tr(n0,F,1.3,(x-h-1.2,yb-3.7),f'C{c-2}.2')
    tr(n0,F,1.8,(x,yt+21.5),(x+1.2,yb-3.7));tr(n0,F,1.3,(x+1.2,yb-3.7),f'C{c}.1')
x=LX0+LP*5+LP/2
tr('S6',F,1.8,(x,LYT+21.5),(x-1.2,LYB-3.7));tr('S6',F,1.3,(x-1.2,LYB-3.7),'C51.2');tr('S6',F,1.8,(x,LYT+21.5),(x+6.4,LYB),(242.6,LYB),(245.6,144.4))
vias('OUT_RTN',[(138.4,146.0),(138.4,146.9),(138.4,147.8),(139.4,146.0),(139.4,146.9),(139.4,147.8)]);tr('OUT_RTN',F,2.6,(138.9,146.9),(141.9,146.9))
# ------------------------------------------------------------------ blocking string: one six-layer copper cell per node carries the heat
from place import SX0,SP,SY,RY,DY
YT,YB=92.4,109.5          # 7.8 mm to the ladder: at breakdown the string drops to zero while the ladder still holds 7.8 kV
def cell(net,x0,x1,y0,y1,skip):
    for l in(F,I1,I2,I3,I4,B): pour(net,l,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],clr=1.2,prio=7)
    nx=int((x1-x0-1.2)/1.27);ny=int((y1-y0-1.2)/1.27);ox=(x1-x0-1.27*nx)/2;oy=(y1-y0-1.27*ny)/2
    vias(net,[(x0+ox+1.27*i,y0+oy+1.27*j) for i in range(nx+1) for j in range(ny+1) if not any(a<x0+ox+1.27*i<c_ and e<y0+oy+1.27*j<g for a,e,c_,g in skip)],0.6,0.3)
for i in range(1,9):
    c0=SX0+SP*(i-.5);n='HV_OUT' if i==8 else f'Y{i}';x0=round(c0-1.475,3);x1=round(c0+SP-3.85,3) if i<8 else 239.2
    cell(n,x0,x1,YT,YB,[])
    tx=SX0+SP*i;tr(n,F,1.0,(tx,RY),(tx,YT+1))
    chain_tr([f'R{36+3*i+k}' for k in range(3)],1.0,f'B{i}_')
    if i<8: tr(n,F,1.0,f'R{38+3*i}.2',f'R{39+3*i}.1')
pour('VX',F,[(139.0,94),(141.95,94),(141.95,106.4),(139.0,106.4)],clr=1.2);vias('VX',grid(140.6,94.9,1,3,1,1.2)+[(141.4,95.5),(141.4,96.7),(140.6,101.4),(141.4,101.4),(140.6,105.7),(141.4,105.7)],0.6,0.3)
tr('VX',F,1.0,'R39.1',(140.22,95));vias('VX',[(140.85,92.7)],0.6,0.3)
for l in(F,B): pour('HV_OUT',l,[(236.9,81.5),(236.9,77.0),(242.0,68.0),(242.4,61),(249.2,61),(249.2,70.9),(243.6,70.9),(239.2,78.4),(239.2,96),(236.9,96)],clr=1.2)
vias('HV_OUT',[(238.1,86.0),(238.1,87.2),(238.1,79.2),(239.6,76.4)],0.7,0.35)
# divider foot
tr('HV_SENSE',F,0.4,'R86.2',(139.4,83.0),'R87.1','C52.1')
tr('HV_SENSE',F,0.4,'C52.1',(135.03,84.3),(135.0,84.3));vias('HV_SENSE',[(135.0,84.3)],0.6,0.3)
tr('IMON',F,0.3,'U5.1',(139.95,79.75),(139.5,80.2));vias('IMON',[(139.5,80.2)],0.6,0.3)
tr('+3V3',F,0.4,'U5.5','C64.1',(137.3,76.38));vias('+3V3',[(137.3,76.38)],0.6,0.3)
tr('VX_SENSE',F,0.4,'R25.2',(148.4,71.0),'R26.1','C36.1');tr('VX_SENSE',F,0.4,'R26.1',(147.62,69.6));vias('VX_SENSE',[(147.62,69.6)],0.6,0.3)
tr('SGND',F,0.4,'U5.2',(140.9,79.4))
# ------------------------------------------------------------------ digital block: fence of ground vias under an exposed gold rail
FX0,FX1,FY0,FY1=71.5,106.4,97.4,H-1.6
FENCE=[[(83.4,FY1),(FX0,FY1),(FX0,FY0),(FX1,FY0),(FX1,FY1),(95.6,FY1)]]
def rail(P,w=1.4,pitch=2.0):
    tr('SGND',F,w,*P);b.line('F.Mask',w-.3,*P)
    left=0.0
    for p,q in zip(P,P[1:]):
        L=math.dist(p,q);n=round(L/pitch)
        for i in range(n+(q==P[-1])): b.via(N['SGND'],p[0]+(q[0]-p[0])*i/n,p[1]+(q[1]-p[1])*i/n,0.7,0.35)
for P_ in FENCE: rail(P_)
import digital,control,gate;digital.draw(b,N);control.draw(b,N);gate.draw(b,N)
ux,uy=PL['U6'][:2];vias('SGND',grid(ux-1.05,uy-1.05,3,3,1.05,1.05),0.6,0.3)
tr('SGND',F,0.2,'U6.19',(PL['U6'][0]+1.0,PL['U6'][1]-1.4))
jx,jy=PL['J8'][:2]
for k in(-1,1): tr('SGND',F,0.4,(jx+3.25*k,jy-3.4),(jx+4.32*k,jy-2.95))      # USB ground pads to the shell
tr('SGND',F,0.4,'R87.2','C52.2',(136.5,79.6));tr('SGND',F,0.4,'R26.2','C36.2')
vias('SGND',[(128.5,106.9),(129.4,106.2),(129.9,107.2)])
EXTRA=[]
for n,P_ in(('VX_SENSE',[(147.62,69.6),(134.3,69.6),(132.9,71.0),(132.9,98.2),(129.4,101.7)]),('+3V3',[(137.3,76.38),(134.4,76.38),(133.5,77.28),(133.5,98.6),(129.4,102.7),(125.0,102.7)]),('IMON',[(139.5,80.2),(134.8,80.2),(134.1,80.9),(134.1,99.0),(129.4,103.7)]),('HV_SENSE',[(135.0,84.3),(134.7,84.6),(134.7,99.4),(129.4,104.7)])):
    tr(n,I3,0.3,*P_);P_[-1][0]>129 and vias(n,[P_[-1]],0.6,0.3)
json.dump(dict(extra=EXTRA,pour=[(N[n],l,p) for n,l,p in POUR],dom=DOM),open('/tmp/r5_pour.json','w'))
if __name__=='__main__':
    import os
    rf=HERE+'/routes.json'
    if os.path.exists(rf) and '--bare' not in sys.argv:
        R=json.load(open(rf))
        for net,l,w,p,q in R['seg']: b.seg(net,l,w,tuple(p),tuple(q))
        for net,x,y,s,d in R['via']: b.via(net,x,y,s,d)
    # bottom rail: exposed copper wherever no signal crosses under the fence
    cross=[(one(i,'start')[1:3],one(i,'end')[1:3],one(i,'width')[1]/2) for i in b.items if i[0]=='segment' and str(one(i,'layer')[1])==B and str(one(i,'net')[1])!=N['SGND']]
    seg_d=lambda p,a,q:(lambda t:math.hypot(p[0]-a[0]-t*(q[0]-a[0]),p[1]-a[1]-t*(q[1]-a[1])))(max(0,min(1,((p[0]-a[0])*(q[0]-a[0])+(p[1]-a[1])*(q[1]-a[1]))/(((q[0]-a[0])**2+(q[1]-a[1])**2) or 1))))
    othervia=[(one(i,'at')[1:3],one(i,'size')[1]/2) for i in b.items if i[0]=='via' and str(one(i,'net')[1])!=N['SGND']]
    for P_ in FENCE:
        for p,q in zip(P_,P_[1:]):
            n=int(math.dist(p,q)/.2);run=None
            for i in range(n+1):
                c=(p[0]+(q[0]-p[0])*i/n,p[1]+(q[1]-p[1])*i/n);ok=all(seg_d(c,a_,q_)>w_+1.0 for a_,q_,w_ in cross) and all(math.dist(c,v)>r_+1.0 for v,r_ in othervia)
                if ok and run is None: run=c
                if run is not None and (not ok or i==n):
                    if math.dist(run,c)>3.5: tr('SGND',B,1.4,run,c);b.line('B.Mask',1.1,run,c)
                    run=None
    if '--stage' in sys.argv: b.write(sys.argv[-1]);sys.exit()
    # ground stitching: a via wherever a 4 mm grid point is clear on every layer
    def inside(P_,x,y):
        c=False
        for (x0,y0),(x1,y1) in zip(P_,P_[1:]+P_[:1]):
            if (y0>y)!=(y1>y) and x<(x1-x0)*(y-y0)/(y1-y0)+x0: c=not c
        return c
    def ds(x,y,a,q):
        L=(q[0]-a[0])**2+(q[1]-a[1])**2;t=max(0,min(1,((x-a[0])*(q[0]-a[0])+(y-a[1])*(q[1]-a[1]))/L)) if L else 0;return math.hypot(x-a[0]-t*(q[0]-a[0]),y-a[1]-t*(q[1]-a[1]))
    edge=lambda P_,x,y:min(ds(x,y,p,q) for p,q in zip(P_,P_[1:]+P_[:1]))
    segs=[((one(i,'start')[1:3]),(one(i,'end')[1:3]),one(i,'width')[1]/2) for i in b.items if i[0]=='segment'];vs=[(one(i,'at')[1],one(i,'at')[2],one(i,'size')[1]/2) for i in b.items if i[0]=='via'];n=0
    for dom,net,clr in((SEC,'SGND',.25),(PRI,'PGND',.45),(ISO,'GND_ISO',.25)):
        xs=[p[0] for p in dom];ys=[p[1] for p in dom]
        for i in range(int((max(xs)-min(xs))/2)):
            for j in range(int((max(ys)-min(ys))/2)):
                x,y=min(xs)+1+2*i,min(ys)+1+2*j
                if not inside(dom,x,y) or edge(dom,x,y)<.8: continue
                if any(math.hypot(x-v[0],y-v[1])<(3.4 if True else 0) for v in vs if v[2]==.301): continue
                if any(math.hypot(x-v[0],y-v[1])<v[2]+.3+clr for v in vs) or any(ds(x,y,a,q)<w+.3+clr for a,q,w in segs): continue
                if any(math.hypot(max(0,abs((x-p['x'])*math.cos(math.radians(p['a']))-(y-p['y'])*math.sin(math.radians(p['a'])))-p['sx']/2),max(0,abs((x-p['x'])*math.sin(math.radians(p['a']))+(y-p['y'])*math.cos(math.radians(p['a'])))-p['sy']/2))<.35+clr for p in b.pads): continue
                if any(inside(P_,x,y) or edge(P_,x,y)<.3+max(clr,.5) for m,l,P_ in POUR): continue
                if net=='PGND' and (inside(P120,x,y) or edge(P120,x,y)<.8) and (i%2 or j%2): continue
                b.via(N[net],x,y,0.6,0.3);vs.append((x,y,.301));n+=1
    print(n,'stitching vias')
    import silk;silk.draw(b)
    b.write(ROOT+'/PlasmaBridge_R5.kicad_pcb')
