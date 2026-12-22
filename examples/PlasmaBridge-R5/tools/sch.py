#!/usr/bin/env python3
"""Draw the R5 schematic (KiCad 10 format). Run, then check with kicad-cli erc and check_net.py."""
import os,sys
from sheet import Sheet
import symlib,parts
from parts import rr
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
S={}
def new(k,*a,idx=0,**kw): s=Sheet(*a,**kw);s.idx=idx;S[k]=s;return s
# ------------------------------------------------------------------ 2 input and bias
s=new('in','Input and bias','Input.kicad_sch','A3','120 V input and bias supplies',('YLPTEC URB1D_LD-20WR3; Mornsun B_S-1WR3.','Input fuse, inrush limiter and three isolated or regulated bias rails.'),idx=2)
s.box(5,5,99,37,'120 V input')
s.hl('IN_P',(9,16));s.p('F1',17,16,90);s.w((9,16),'F1.1',c='hv');s.p('RT1',31,16,90)
s.w('F1.2','RT1.1',c='hv');s.p('D1',24,21);s.w('D1.1',(24,16),c='hv');s.down('D1.2','PGND')
s.w('RT1.2',(60,16),c='hv');s.p('C1',40,21);s.p('C2',49,21)
for q in('C1','C2'): s.w(q+'.1','v',(40 if q=='C1' else 49,16),c='hv');s.down(q+'.2','PGND')
s.up((56,16),'+120V',2,c='hv');s.w((60,16),(66,16),c='hv');s.flag((66,16))
s.hl('PGND',(9,29),shape='passive');s.w((9,29),(18,29),c='gnd');s.down((18,29),'PGND');s.w((18,29),(24,29),c='gnd');s.flag((24,29))
s.p('C9',84,21);s.w('C9.1',(84,18),c='gnd');s.w((84,18),(80,18),c='gnd');s.down((80,18),'PGND');s.down('C9.2','SGND')
s.note(71,29.5,'C9 returns primary-to-secondary displacement current.');s.note(40,28.5,'D1 opens F1 if the input is reversed.')
s.box(5,39,99,71,'12 V isolated bias')
s.p('PS1',27,53);s.w('PS1.1',(14,51),c='hv');s.up((14,51),'+120V',2,c='hv');s.w('PS1.2',(14,55),c='gnd');s.down((14,55),'PGND',2);s.nc('PS1.3','PS1.4')
s.w('PS1.6',(70,51),c='rail');s.w('PS1.5',(38,55),c='gnd');s.down((38,55),'SGND',2)
s.p('C3',45,56);s.p('C4',53,56)
for q,x in(('C3',45),('C4',53)): s.w(q+'.1','v',(x,51),c='rail');s.down(q+'.2')
s.up((61,51),'+12V',2);s.p('TP1',70,51);s.note(66,56,'40 to 160 V in, 12 V / 1.67 A out,');s.note(66,58.2,'2250 VDC input to output.');
s.box(5,73,53,103,'12 V gate-drive bias')
s.p('PS2',28,86);s.w('PS2.2',(12,85),c='rail');s.up((16,85),'+12V',2);s.w('PS2.1',(20,87),c='gnd');s.down((20,87),'SGND',4);s.p('C5',12,89);s.w('C5.1',(12,85),c='rail');s.down('C5.2')
s.w('PS2.4',(45,85),c='rail');s.p('C6',45,89);s.w('C6.1',(45,85),c='rail');s.down('C6.2','PGND');s.up((40,85),'+12V_DRV',2);s.w('PS2.3',(36,87),c='gnd');s.down((36,87),'PGND',4)
s.box(55,73,99,103,'5 V logic bias')
s.p('PS3',77,86);s.w('PS3.1',(62,85),c='rail');s.up((66,85),'+12V',2);s.p('C7',62,89);s.w('C7.1',(62,85),c='rail');s.down('C7.2');s.w('PS3.2',(71,87),c='gnd');s.down((71,87),'SGND',4)
s.w('PS3.3',(91,85),c='rail');s.p('C8',91,89);s.w('C8.1',(91,85),c='rail');s.down('C8.2');s.up((88,85),'+5V',2);s.p('TP2',84,85)
s.box(101,5,159,95,'Input and bias calculations')
s.notes(103,9,['# Input','VIN = 110 to 125 V dc from an isolated, current-limited source.','300 W out at 0.90 efficiency: 333 W in, 2.8 A at 120 V.','500 W out: 4.6 A at 120 V. F1 is rated 7 A / 125 V dc.',
 '# Inrush','RT1 is 5 R cold: 120 V / 5 R = 24 A peak, tau = 5 R x 200 uF = 1 ms.','RT1 settles near 0.15 R at 3 A: 1.4 W.',
 '# Bus ripple','C1 + C2 = 200 uF. 220 kHz ripple is carried by C10-C15 at the bridge.','Stored energy = 0.5 x 200 uF x (125 V)^2 = 1.6 J.',
 '# 12 V load','UC3846 25 mA, K1 coil 33 mA, fan 200 mA, 5 V rail 130 mA, PS2 40 mA.','Total 0.43 A of 1.67 A.',
 '# Gate-drive load','4 x 29 nC x 12 V x 110 kHz = 0.15 W, plus 0.10 W of driver bias.','PS2 delivers 1 W and needs at least 0.1 W.',
 '# Isolation','PS1 2250 VDC, U1 and U2 reinforced, PS2 1500 VDC for one minute.','PS2 sets the limit: test primary to secondary at 1000 VDC.'])
# ------------------------------------------------------------------ 3 bridge
s=new('br','Full bridge','Bridge.kicad_sch',(594,300),'110 kHz full bridge and isolated gate drive',('TI UCC21520, SLUSCJ9; Infineon BSC320N20NS3 G.','One UCC21520 per leg. The UC3846 alternates diagonals A and B.'),idx=3)
s.box(5,5,130,52,'Leg 1');s.box(5,54,130,101,'Leg 2')
for (yb,u,qh,ql,lx,c0,r0,d,a,b,n) in((16,'U1','Q1','Q2','LX1',16,1,'D2','PWM_A','PWM_B',1),(65,'U2','Q3','Q4','LX2',22,7,'D3','PWM_B','PWM_A',2)):
    s.p(u,40,yb+11);x=lambda v:v
    for pin,row,nm in((1,0,a),(2,2,b),(5,4,'GATE_DIS')):
        s.w(f'{u}.{pin}',(14,yb+row),c='ctl')
        if n==1: s.hl(nm,(14,yb+row));s.lab(nm,(22,yb+row))
        else: s.lab(nm,(14,yb+row))
    s.p(f'R{r0}',30,yb+9);s.w(u+'.6','h',f'R{r0}.1');s.down(f'R{r0}.2')
    s.w(u+'.3',(13,yb+13),c='rail');s.w(u+'.8',(34,yb+14),(34,yb+13),c='rail');s.up((13,yb+13),'+12V_SAFE',1)
    for c,xx in((f'C{c0}',17),(f'C{c0+1}',25)): s.p(c,xx,yb+16);s.w(c+'.1','v',(xx,yb+13),c='rail');s.down(c+'.2')
    s.w(u+'.4',(33,yb+18),c='gnd');s.down((33,yb+18),'SGND',2);s.nc(u+'.7',u+'.12',u+'.13')
    s.p(f'R{r0+2}',74,yb,90);s.w(u+'.15',f'R{r0+2}.1');s.p(qh,100,yb);s.w(f'R{r0+2}.2',qh+'.4');s.p(f'R{r0+3}',90,yb+4);s.w(f'R{r0+3}.1','v',(90,yb));s.w(f'R{r0+3}.2','v',(90,yb+8),c='hv')
    s.w(u+'.14',(100.5,yb+8),c='hv')
    s.w(u+'.16',(66,yb+4),c='rail')
    for c,xx in((f'C{c0+4}',50),(f'C{c0+5}',58)): s.p(c,xx,yb+6);s.w(c+'.1','v',(xx,yb+4),c='rail');s.w(c+'.2','v',(xx,yb+8),c='hv')
    s.p(d,68,yb+4,90);s.p(f'R{r0+1}',76,yb+4,90);s.w((66,yb+4),d+'.1',c='rail');s.w(d+'.2',f'R{r0+1}.1',c='rail');s.w(f'R{r0+1}.2',(83,yb+4),c='rail');s.up((83,yb+4),'+12V_DRV',1)
    s.up(qh+'.5','+120V',2,c='hv');s.w(qh+'.1',(100.5,yb+8),c='hv')
    s.p(ql,100,yb+19);s.w((100.5,yb+8),ql+'.5',c='hv');s.w((100.5,yb+10),(118,yb+10),c='hv');s.lab(lx,(118,yb+10),just='right bottom')
    s.p(f'R{r0+4}',74,yb+19,90);s.w(u+'.10',f'R{r0+4}.1');s.w(f'R{r0+4}.2',ql+'.4');s.p(f'R{r0+5}',90,yb+22);s.w(f'R{r0+5}.1','v',(90,yb+19));s.down(f'R{r0+5}.2','PGND');s.down(ql+'.1','PGND',2)
    s.w(u+'.11',(68,yb+13),c='rail');s.up((68,yb+13),'+12V_DRV',1);
    for c,xx in((f'C{c0+2}',51),(f'C{c0+3}',59)): s.p(c,xx,yb+14);s.down(c+'.2','PGND',0.5)
    s.w(u+'.9',(48,yb+22),c='gnd');s.down((48,yb+22),'PGND',2)
s.items=[i for i in s.items]
s.box(132,5,178,52,'Bridge bypass')
s.w((134,18),(171.5,18),c='hv');s.up((140,18),'+120V',2,c='hv')
for i,c in enumerate(['C10','C11','C12','C13','C14','C15']): s.p(c,134+7.5*i,24,refat=(2.0,-1.0,'left'),valat=(2.0,1.0,'left'));s.w(c+'.1','v',(134+7.5*i,18),c='hv');s.down(c+'.2','PGND',0.5) if False else s.w(c+'.2','v',(134+7.5*i,31),c='gnd')
s.w((134,31),(171.5,31),c='gnd');s.down((154,31),'PGND',1)
s.notes(135,37,['C12, C13 sit across Q1/Q2. C14, C15 sit across Q3/Q4.','C10, C11 supply the 220 kHz pulse: 16 A at 300 W.'])
s.box(132,54,178,101,'Primary current and transformer drive')
s.p('T2',152,70);s.w('T2.8','v',(150,64),(138,64),c='hv');s.lab('LX1',(138,64));s.w('T2.7','v',(150,76),(168,76),c='hv');s.hl('XF_P1',(168,76),'r','output')
s.w('T2.1',(168,69),c='sense');s.hl('CT_A',(168,69),'r','output');s.w('T2.3',(168,71),c='sense');s.hl('CT_B',(168,71),'r','output');s.nc('T2.2')
s.w((138,84),(168,84),c='hv');s.lab('LX2',(138,84));s.hl('LX2',(168,84),'r','output')
s.notes(135,89,['T2 reads both half cycles and resets itself.','Its secondary crosses to the control ground.'])
s.box(180,5,229,101,'Bridge calculations')
s.notes(182,9,['# Operating point','fSW = 110 kHz per diagonal, 220 kHz ripple.','300 W at 285 V: D = 0.45, IPRI = 5.8 A flat, 4.9 A rms.','300 W at 100 V: D = 0.18, IPRI = 16.5 A flat, 7.5 A rms.',
 '# MOSFET loss','RDS(on) = 32 mR at 25 C, 60 mR hot.','Each device carries 3.4 A rms at 285 V: 0.7 W hot.','At 100 V / 3 A each device carries 5.3 A rms: 1.7 W hot.',
 '# Voltage stress','VDS = 125 V bus + 25 V ringing allowance = 150 V of 200 V.',
 '# Bootstrap','Q = 29 nC gate + 1.8 mA x 9 us bias = 45 nC.','dV = 45 nC / 1.1 uF = 41 mV per cycle.','2.2 R x 1.1 uF = 2.4 us recharge constant.',
 '# Dead time','UC3846 discharge interval sets 145 ns.','R1, R7 = 10 kR: UCC21520 enforces 100 ns if A and B overlap.',
 '# Two shutdown paths','SHDN stops the UC3846. GATE_DIS stops both drivers.','The E-stop loop removes +12V_SAFE, which is the driver input supply.',
 '# Single-fault behavior','A shorted MOSFET opens F1. T1 passes no dc to the output.'])
# ------------------------------------------------------------------ 4 transformer and rectifier
s=new('rx','Transformer and rectifier','Rectifier.kicad_sch',(594,254),'Planar transformer, rectifier and output chokes',('TDK B66291 ELP 43/10/28 with I 43/4/28; HXY HC3D05120E.','8 : 44 turns printed in the board. The choke is split between both output legs.'),idx=4)
s.box(5,5,64,56,'Planar transformer and full-wave rectifier')
s.p('T1',24,30);s.hl('XF_P1',(9,28));s.w((9,28),'T1.1',c='hv');s.hl('LX2',(9,32));s.w((9,32),'T1.2',c='hv')
for xx,top,mid,l2,l3,bot,yn in((44,'D5','D4','D9','D8',None,28),(56,'D7','D6','D11','D10',None,32)):
    s.p(top,xx,15);s.p(mid,xx,21);s.p(l2,xx,40);s.p(l3,xx,46)
    s.w(top+'.1','v',(xx,12),c='hv');s.w(top+'.2',mid+'.1',c='hv');s.w(mid+'.2',l2+'.1',c='hv');s.w(l2+'.2',l3+'.1',c='hv');s.w(l3+'.2','v',(xx,50),c='hv')
s.w('T1.3',(44,28),c='hv');s.w('T1.4',(56,32),c='hv');s.lab('SEC_A',(33,28));s.lab('SEC_B',(33,32))
s.w((29,28),(29,40),(16,40),c='hv');s.hl('SEC_A',(16,40),'l','output');s.w((31,32),(31,43),(16,43),c='hv');s.hl('SEC_B',(16,43),'l','output')
s.w((44,12),(93,12),c='hv');s.lab('RECT_P',(60,12));s.w((44,50),(93,50),c='hv');s.lab('RECT_N',(60,50))
s.box(66,5,126,56,'Ringing clamp and split choke')
s.p('D12',71,16,180);s.p('D13',71,21,180);s.w('D12.2','v',(71,12),c='hv');s.w('D12.1','D13.2',c='hv');s.w('D13.1','v',(71,26),c='hv')
s.w((71,26),(94,26),c='hv')
for i in range(4): s.p(f'C{28+i}',71+7*i,32);s.w(f'C{28+i}.1','v',(71+7*i,26),c='hv');s.w(f'C{28+i}.2','v',(71+7*i,50),c='hv')
s.lab('VCLAMP',(74,26))
for i in range(5): s.p(f'R{13+i}',98+5.5*i,26,90)
s.w((94,26),'R13.1',c='hv')
for i in range(4): s.w(f'R{13+i}.2',f'R{14+i}.1',c='hv')
for i in range(3): s.p(f'L{1+i}',99+8*i,12,90);s.p(f'L{4+i}',99+8*i,50,90)
s.w((93,12),'L1.1',c='hv');s.w((93,50),'L4.1',c='hv')
for a,b in(('L1','L2'),('L2','L3'),('L4','L5'),('L5','L6')): s.w(a+'.2',b+'.1',c='hv')
s.w('L6.2',(120,50),c='gnd');s.down((120,50),'SGND')
s.w('L3.2',(168,12),c='hv');s.w('R17.2',(124,26),(124,12),c='hv');s.hl('VX',(168,12),'r','output');s.lab('VX',(130,12))
s.box(128,5,174,56,'Handoff reserve and voltage sense')
for i in range(3): s.p(f'C{32+i}',132+6.5*i,17,refat=(1.9,-0.4,'left'),valat=(1.9,1.8,'left') if i==2 else (1.9,1.8,'left'));s.w(f'C{32+i}.1','v',(132+6.5*i,12),c='hv');s.w(f'C{32+i}.2','v',(132+6.5*i,21),c='hv')
s.w((132,21),(145,21),c='hv');prev=(132,21)
for i in range(3): s.p(f'R{18+i}',132,25+5*i);s.w(prev,f'R{18+i}.1',c='hv');prev=f'R{18+i}.2'
s.w('R20.2','v',(132,40),c='gnd');s.p('C35',152,17);s.w('C35.1','v',(152,12),c='hv');s.w('C35.2','v',(152,40),c='gnd');s.w((132,40),(168,40),c='gnd') if False else s.w((132,40),(152,40),c='gnd')
s.w((140,40),(140,46),(152,46),c='gnd');s.hl('OUT_RTN',(152,46),'r','passive')
prev=(161,12)
for i in range(5): s.p(f'R{21+i}',161,16+5*i);s.w(prev,f'R{21+i}.1',c='sense');prev=f'R{21+i}.2'
s.w('R25.2','v',(161,42),c='sense');s.p('R26',161,46);s.w((161,42),'R26.1',c='sense');s.down('R26.2');s.p('C36',167,46);s.w('C36.1','v',(167,42),c='sense');s.down('C36.2');s.w((161,42),(168,42),c='sense');s.hl('VX_SENSE',(168,42),'r','output')
s.box(176,5,229,83,'Transformer, rectifier and choke calculations')
s.notes(178,9,['# Core','TDK ELP 43/10/28 + I 43/4/28, N87 or N97. AE = 229 mm2, lE = 50.4 mm.','User fits the core. One 0.05 mm polyimide film on each mating face.','LM = 125 uH with that film.',
 '# Winding','Primary 8 turns: 4 on F.Cu, 4 on B.Cu, 2.6 mm wide.','Secondary 44 turns: 11 on each of In1 to In4, 0.70 mm wide.','70 um copper on all six layers. N = 44 / 8 = 5.5.',
 '# Flux','dB = 125 V x 4.5 us / (8 x 229 mm2) = 307 mT peak to peak at full duty.','B = 153 mT peak against 390 mT saturation at 100 C.','300 W at 285 V: B = 72 mT, core loss 0.3 W.',
 '# Voltage available for the spark','VSEC = 5.5 x 120 V = 660 V; 600 V sustained at the output, 1 A.','C28-C35 sit near 1.1 kV before breakdown and discharge first.',
 '# Rectifier stress','Open circuit: 1.4 kV across two series 1.2 kV diodes.','D12, D13 and C28-C31 catch the leakage ring. R13-R17 return it to VX.',
 '# Choke','L = 6 x 220 uH = 1.32 mH at zero bias, 0.8 mH at 3 A.','dI = VO (1 - D) / (L x 220 kHz) = 0.70 A pp at 285 V, 1 A.','Half sits in each output leg, so T1 sees no common-mode swing.',
 '# Voltage sense','R21-R25 + R26 = 501 kR. VX_SENSE = VX / 501.','1400 V reads 2.79 V. 285 V reads 0.57 V.'])
# ------------------------------------------------------------------ 5 strike
s=new('st','Strike and output','Strike.kicad_sch',(594,350),'Strike ladder, blocking string and output shunt',('ST STTH112; GBJ2516 1600 V bridges used as series rectifiers.','T1 drives the ladder through K1. K1 opens after the arc is established.'),idx=5)
s.box(5,5,56,60,'Ladder drive');s.hl('SEC_A',(9,40));s.hl('SEC_B',(9,44))
s.p('K1',26,30);s.w((9,40),(26,40),'K1.11',c='hv');s.w((9,44),(29,44),'K1.21',c='hv')
s.w('K1.A1','v',(22,25),c='rail');s.up((22,25),'+12V_SAFE',1);s.w('K1.A2','v',(22,36),(12,36),c='ctl');s.hl('K_DRV',(12,36))
s.w('K1.14','v',(26,14),(38,14),c='hv')
s.w('K1.24','v',(29,24),(38,24),c='hv')
for c1,c2,y in(('C37','C38',14),('C39','C40',24)):
    s.p(c1,42,y-1.5,90,refat=(0,-5.0),valat=(0,-3.2));s.p(c2,42,y+1.5,90,refat=(-6.8,0.6),valat=(8.8,0.6)) if False else s.p(c2,42,y+1.5,90,refat=(0,4.0),valat=(0,5.8))
    for z in(-1.5,1.5): s.w((38,y),(38,y+z),(41,y+z),c='hv');s.w((43,y+z),(46,y+z),(46,y),c='hv')
s.p('R27',51,14,90);s.w((46,14),'R27.1',c='hv');s.p('R28',51,24,90);s.w((46,24),'R28.1',c='hv');s.w('R28.2',(54,24),(54,50),c='hv');s.w((54,50),(66,50),c='gnd')
s.box(58,5,174,60,'Six-stage strike ladder')
X0=61;P=17;ya=14;yd=50;n=14;c=41;prev=(66,50)
s.w('R27.2',(X0+4,ya),c='hv')
for i in range(6):
    X=X0+P*i;a,b,e,f=(f'D{n+k}' for k in range(4));n+=4
    s.p(b,X+4,24);s.p(a,X+4,38);s.w(b+'.1','v',(X+4,ya),c='hv');s.w(a+'.1',b+'.2',c='hv');s.w(a+'.2','v',(X+4,yd),c='hv' if i else 'gnd')
    s.p(e,X+12,24,180);s.p(f,X+12,38,180);s.w(e+'.2','v',(X+12,ya),c='hv');s.w(e+'.1',f+'.2',c='hv');s.w(f+'.1','v',(X+12,yd),c='hv');s.w((X+4,ya),(X+12,ya),c='hv')
    s.p(f'C{c}',X+8,yd,90);s.w((X+4,yd),(X+7,yd),c='hv');s.w((X+9,yd),(X+12,yd),c='hv');c+=1
    if i<5: s.p(f'C{c}',X+16.5,ya,90);s.w((X+12,ya),(X+15.5,ya),c='hv');s.w((X+17.5,ya),(X+P+4,ya),c='hv');s.w((X+12,yd),(X+P+4,yd),c='hv');c+=1
s.lab('OUT_RTN',(57,50)) if False else None
s.box(5,62,174,88,'Output resistor and blocking string')
yR=68;s.w((X0+5*P+12,50),(X0+5*P+12,58),(170,58),(170,yR),c='hv')
for i in range(10): s.p(f'R{29+i}',166-5*i,yR,270)
s.w((170,yR),'R29.1',c='hv')
for i in range(9): s.w(f'R{29+i}.2',f'R{30+i}.1',c='hv')
s.hl('VX',(8,80));s.w((8,80),(15,80),c='hv');cx=[22,48,74,100]
r=39
for i,x in enumerate(cx):
    b=f'BR{i+1}';s.p(b,x,80,270,refat=(0,5.2),valat=(0,7.4))
    L=x-12.5;Rr=x+13.5
    s.w((x-13 if i else 15,80),b+'.4',c='hv');s.w(b+'.1',(x+13,80),c='hv')
    xs=[x-13+2.2+4.3*k for k in range(6)]
    for k in range(6): s.p(f'R{r+k}',round(xs[k]*2)/2,74,90)
    s.w((x-13 if i else 9,74),f'R{r}.1',c='sense')
    for k in range(5): s.w(f'R{r+k}.2',f'R{r+k+1}.1',c='sense')
    s.w(f'R{r+5}.2',(x+13,74),c='sense');s.w(b+'.2','v',(x-0.5,77),c='hv') if False else None
    s.w(b+'.2',b+'.3',c='hv');s.w(b+'.2',(x-0.5,74),c='hv')
    s.w((x+13,74),(x+13,80),c='sense');r+=6
s.w((9,74),(9,80),c='sense')
s.w('R38.2',(117,68),(117,80),c='hv');s.w((113,80),(170,80),c='hv');s.hl('HV_OUT',(170,80),'r','output');s.lab('HV_OUT',(122,80))
s.box(5,90,130,121,'Output voltage divider')
s.lab('HV_OUT',(9,99));s.w((9,99),(17,99),c='hv')
for k in range(12): s.p(f'R{63+k}',19+8.5*k,99,90)
for k in range(12): s.p(f'R{75+k}',112.5-8.5*k,107,270)
s.w((17,99),'R63.1',c='sense')
for k in list(range(11))+list(range(12,23)): s.w(f'R{63+k}.2',f'R{64+k}.1',c='sense')
s.w('R74.2',(117,99),(117,107),'R75.1',c='sense');s.w('R86.2',(10,107),(10,113),(92,113),c='sense')
s.p('R87',24,116.5) if False else s.p('R87',60,116);s.p('C52',70,116);s.w('R87.1','v',(60,113),c='sense');s.w('C52.1','v',(70,113),c='sense');s.down('R87.2','SGND',0.5);s.down('C52.2','SGND',0.5);s.hl('HV_SENSE',(92,113),'r','output')
s.box(132,90,174,121,'Output current shunt')
s.hl('OUT_RTN',(168,100),'r','bidirectional');s.w((140,100),(168,100),c='gnd');s.lab('OUT_RTN',(146,100));s.p('R88',140,105);s.w('R88.1','v',(140,100),c='gnd');s.w('R88.2','v',(140,110),c='gnd');s.down((140,110),'SGND',1)
s.note(146,104,'Ladder current returns at OUT_RTN,');s.note(146,106.2,'ahead of the shunt. The spark pulse');s.note(146,108.4,'does not pass through R88.')
s.lab('OUT_RTN',(57,50))
s.box(176,5,229,121,'Strike and output calculations')
s.notes(178,9,['# Ladder drive','SEC_B is held by C39 + C40. SEC_A then swings about 1.2 kV pp.','C37 + C38 = 540 pF limits the charging current to 70 mA.','R27, R28 limit the contact-closing pulse to 2.5 A.',
 '# Open-circuit voltage','VOUT = 6 x 1.27 kV = 7.6 kV at 120 V in.','Simulated 6.0 kV at 2.8 ms, 7.4 kV at 10 ms from a cold start.','A failed spark recharges and repeats in about 3 ms.',
 '# Ladder stress','D14-D37: two 1.2 kV diodes per position, 1.25 kV applied.','C41-C51: 1.25 kV on 2 kV parts.','Ladder energy at 7.5 kV: 11 x 0.5 x 2.5 nF x (1.25 kV)^2 = 21 mJ.',
 '# Blocking string','Four bridges: eight 1600 V junctions, 12.8 kV total.','Each bridge joins its ac pins, so two paths share the arc current.','VF = 8 x 0.72 V = 5.8 V at 1 A, 8 x 0.85 V = 6.8 V at 3 A.','R39-R62: 30 MR per junction. 940 V / 3 = 313 V each at 7.5 kV.',
 '# Resistor pulse limits','R29-R38: 7.5 kV / 10 kR = 0.75 A, tau = 10 kR x 0.42 nF = 4 us.','R39-R86 exceed 200 V only while striking.','Supervisor limits each strike burst to 1 s in 5 s.',
 '# Output sense','R63-R86 = 240 MR into 68 kR. 7.5 kV reads 2.12 V.','The divider and string discharge the ladder in 0.3 s.',
 '# Shunt','50 mR x 3 A = 150 mV, 0.45 W in a 2 W part.'])
# ------------------------------------------------------------------ 6 control
s=new('ct','Current control','Control.kicad_sch',(594,320),'Peak-current-mode control and arc current loop',('TI UC3846, SLUS352C; TI INA180, SBOS741.','Every pulse has a hardware current limit. The supervisor only supplies a setpoint.'),idx=6)
s.box(5,5,66,31,'Primary current sense')
s.hl('CT_A',(9,18));s.hl('CT_B',(9,26));s.p('D38',22,18);s.p('D39',34,18)
s.w((9,18),'D38.3',c='sense');s.w((9,26),(29,26),(29,18),'D39.3',c='sense');s.w('D38.2','v',(22,13),c='sense');s.w('D39.2','v',(34,13),c='sense');s.w((22,13),(52,13),c='sense')
s.down('D38.1');s.down('D39.1');s.p('R89',42,18);s.p('R90',49,18)
for q,x in(('R89',42),('R90',49)): s.w(q+'.1','v',(x,13),c='sense');s.down(q+'.2')
s.p('R91',55,13,90);s.w((52,13),'R91.1',c='sense');s.w('R91.2',(72,13),(72,34),c='sense');s.p('C53',61,18);s.w('C53.1','v',(61,13),c='sense');s.down('C53.2');s.lab('CS_P',(64,13));s.p('TP7',69,13)
s.box(68,5,150,80,'UC3846 current-mode controller')
s.p('U3',95,47);y0=34
s.w((72,34),'U3.4',c='sense');s.w('U3.3',(86,36),c='gnd');s.down((86,36),'SGND')
s.w('U3.15',(126,34),c='rail');s.w('U3.13',(104,35),(104,34),c='rail');s.up((108,34),'+12V',1);s.p('C56',118,38);s.p('C57',126,38)
for q,x in(('C56',118),('C57',126)): s.w(q+'.1','v',(x,34),c='rail');s.down(q+'.2')
s.p('TP8',84,45);
s.w('U3.2',(110,38),(110,44),(140,44),c='rail') if False else s.w('U3.2',(108,38),c='rail')
s.lab('VREF',(103,38));s.p('C55',108,41);s.w('C55.1',(108,38),c='rail');s.down('C55.2')
for pin,row,rs,rp,nm,tp in((11,11,'R105','R107','PWM_A','TP5'),(14,14,'R106','R108','PWM_B','TP6')):
    y=y0+row;s.p(rs,118 if row==8 else 118,y,90);s.w(f'U3.{pin}',rs+'.1',c='ctl');s.w(rs+'.2',(146,y),c='ctl');s.hl(nm,(146,y),'r','output')
s.p('R107',128,50) if False else None
s.p('R107',134,54,0);s.w('R107.1','v',(134,45),c='ctl');s.down('R107.2');s.p('R108',140,54);s.w('R108.1','v',(140,48),c='ctl');s.down('R108.2');s.p('TP5',124,45);s.p('TP6',129,48)
s.w('U3.8',(114,52),c='sig');s.p('C54',109,57);s.w('C54.1','v',(109,52));s.down('C54.2');s.p('Q5',119,61);s.w((114,52),(114,61),'Q5.1')
s.lab('VREF',(119.5,57));s.w('Q5.3','v',(119.5,57),c='rail');s.p('R93',119.5,66);s.w('Q5.2','R93.1');s.w('R93.2','v',(119.5,70),(126,70),c='sense');s.lab('CS_P',(126,70),just='right bottom')
s.p('R92',104,61);s.w('U3.9',(104,56),'R92.1');s.down('R92.2');s.nc('U3.10');s.w('U3.12',(101,60),c='gnd') if False else s.down('U3.12','SGND',8)
s.box(5,33,66,80,'Setpoint, compensation and pulse limit')
s.hl('ISET_PWM',(11,39));s.p('R98',14,43);s.w((11,39),(18,39));s.w('R98.1','v',(14,39));s.down('R98.2');s.p('R96',19,39,90);s.w((18,39),'R96.1');s.w('R96.2',(31,39));s.p('C59',25,43);s.w('C59.1','v',(25,39));s.down('C59.2');s.p('R97',32,39,90);s.w((31,39),'R97.1');s.w('R97.2','U3.5');s.p('C60',39,43);s.w('C60.1','v',(39,39));s.down('C60.2');s.lab('ISET_F',(44,39));s.p('TP10',51,39)
s.w('U3.6',(60,42));s.p('R94',58,42,90);s.w((60,42),'R94.2');s.lab('IMON',(52,42));s.w((52,42),'R94.1',c='sense')
s.p('R95',68,51,90) if False else None
s.w((73,42),(73,58),(75,58));s.p('R95',76,58,90);s.p('C58',81,58,90);s.w('R95.2','C58.1');s.w('C58.2',(84,58),(84,45));s.w('U3.7',(84,45));
s.p('U4',32,62);s.lab('ISET_F',(18,61));s.w((18,61),'U4.1');s.up('U4.5','+5V',1);s.down('U4.2','SGND',1);s.p('C61',44,55);s.w((44,53),(44,54),c='rail');s.up((44,53),'+5V',0.5);s.down('C61.2')
s.w('U4.4',(48,62));s.p('R101',33,72,90);s.w('U4.3',(27,63),(27,72),'R101.2') if False else None
s.w('U4.3',(26,63),(26,72),(32,72));s.w('R101.2',(42,72),(42,62));s.p('R100',26,75.5);s.w('R100.1',(26,72));s.down('R100.2','SGND',0.5)
s.p('R102',49,62,90);s.w((48,62),'R102.1');s.w('R102.2',(70,62),(70,49),'U3.1');s.p('C62',56,67);s.w('C62.1','v',(56,62));s.down('C62.2');s.p('R99',62,67) if False else s.p('R99',62,57);s.w('R99.2',(62,62));s.lab('VREF',(60,54));s.w((60,54),(62,54),'R99.1',c='rail')
s.hl('RUN',(9,86));s.box(5,82,66,101,'Run interlock')
s.p('Q6',30,89);s.w((9,86),(20,86),(20,89),'Q6.1',c='ctl');s.p('R104',20,93);s.w('R104.1',(20,89),c='ctl');s.down('R104.2');s.down('Q6.2','SGND',1)
s.w('Q6.3','v',(30.5,85),(71,85),(71,52),'U3.16',c='ctl');s.p('R103',44,88) if False else s.p('R103',50,89);s.w('R103.1','v',(50,85),c='ctl');s.lab('VREF',(50,92));s.w('R103.2',(50,92),c='rail')
s.box(68,82,150,109,'Arc current amplifier')
s.hl('OUT_RTN',(74,90));s.p('R109',80,90,90);s.w((74,90),'R109.1',c='sense');s.p('R110',80,96,90);s.w('R110.1',(74,96),c='gnd');s.down((74,96),'SGND',1);s.p('U5',100,93)
s.w('R109.2',(94,90),(94,92),'U5.3',c='sense');s.w('R110.2',(94,96),(94,94),'U5.4',c='sense');s.p('C63',88,93);s.w('C63.1','v',(88,90),c='sense');s.w('C63.2','v',(88,96),c='sense')
s.up('U5.5','+3V3',1);s.down('U5.2','SGND',1);s.p('C64',112,88);s.w((112,86),'C64.1',c='rail');s.up((112,86),'+3V3',0.5);s.down('C64.2')
s.w('U5.1',(140,93),c='sense');s.hl('IMON',(140,93),'r','output');s.p('TP9',122,93);s.lab('IMON',(126,93))
s.box(152,5,229,109,'Current control calculations')
s.notes(154,9,['# Oscillator','fOSC = 2.2 / (R92 x C54) = 2.2 / (10 kR x 1 nF) = 220 kHz.','Each output runs at 110 kHz. Discharge time = 145 ns.',
 '# Primary current scale','ICT = IPRI / 100. R89 || R90 = 5 R.','VCS = IOUT x 5.5 / 100 x 5 R = 0.275 V per output ampere.','The UC3846 amplifies VCS by 3 before the PWM comparator.',
 '# Slope compensation','Q5 buffers the 1.6 V ramp on CT. R93 and R91 divide it to 0.29 V.','Required: half of the choke down slope, 0.23 V at 600 V out.',
 '# Pulse limit','VCL = 1.19 V + 1.04 x ISET. The limit follows the setpoint.','ISET = 1 A: peak choke current 1.6 A. ISET = 3 A: 4.1 A.','C62 with R99 || R102 gives a 0.8 ms soft start.',
 '# Average current loop','ISET = 1 V per ampere. IMON = 50 mR x 20 V/V = 1 V per ampere.','R94 x C58 = 20 us. Crossover = 0.40 / (2 pi x 20 us x 0.33) = 9 kHz.','R95 x C58 places the zero at 80 kHz.',
 '# Shutdown','VREF pulls SHDN high through R103 until RUN turns on Q6.','CL_SS source current = 4.1 V / 10 kR + 5.1 V / 33 kR = 0.56 mA.','Below 0.8 mA the UC3846 restarts when SHDN falls.',
 '# Simulated response','Short circuit from 1 A: 2.8 A choke peak, 1.0 A regulated.','285 V to 100 V arc step: 1.5 A peak, settled in 200 us.'])
# ------------------------------------------------------------------ 7 supervisor
s=new('su','Supervisor and link','Supervisor.kicad_sch','A2','Start sequence, telemetry and isolated RS-422',('Raspberry Pi Pico datasheet; Analog Devices ADM2582E, Rev. H.','The Pico sets current and starts the strike. Hardware limits stay independent.'),idx=7)
s.box(5,5,104,66,'Raspberry Pi Pico')
s.p('U6',56,36);top=36-12
PL=[(1,'TX'),(2,'RX'),(6,'SDA'),(7,'SCL'),(4,'RUN'),(5,'GATE_EN'),(9,'K_EN'),(10,'FAN_PWM'),(11,'ISET_PWM'),(12,'ESTOP_OK'),(14,'ENABLE'),(15,'LED_A'),(16,'LED_B'),(17,'LED_C')]
HL={'RUN':'output','ISET_PWM':'output'}
for n,nm in PL:
    x,y=s.pins['U6'][str(n)];y/=2.54
    if nm in HL: s.w(f'U6.{n}',(12,y),c='ctl');s.hl(nm,(12,y),'l','output')
    else: s.w(f'U6.{n}',(36,y),c='ctl');s.lab(nm,(36,y))
gy=[s.pins['U6'][k][1]/2.54 for k in('3','8','13','18')];
for k,y in zip(('3','8','13','18'),gy): s.w(f'U6.{k}',(46,y),c='gnd')
s.w((46,gy[0]),(46,gy[-1]),c='gnd');s.down((46,gy[-1]),'SGND',1)
gy=[s.pins['U6'][k][1]/2.54 for k in('23','28','38')]
for k,y in zip(('23','28','38'),gy): s.w(f'U6.{k}',(66,y),c='gnd')
s.w((66,gy[0]),(66,gy[-1]),c='gnd');s.down((66,gy[-1]),'SGND',1)
for k in('40','37','35','30','19','20','21','22','24','25','26','27','29'): s.nc('U6.'+k)
y=s.pins['U6']['39'][1]/2.54;s.w('U6.39',(88,y),c='rail');s.lab('VSYS',(68,y));s.p('D40',89,y,90);s.w((88,y),'D40.1',c='rail');s.w('D40.2',(96,y),c='rail');s.up((96,y),'+5V',1);s.p('C65',80,y+3.5);s.w('C65.1','v',(80,y),c='rail');s.down('C65.2');s.flag((74,y))
y=s.pins['U6']['36'][1]/2.54;s.w('U6.36',(72,y),(72,y+6) if False else (70,y),c='rail');s.lab('+3V3_OUT',(64,y)) if False else None
s.w((70,y),(70,y+12.5) if False else (70,y),c='rail');s.up((70,y),'+3V3',0.5) if False else None
s.w((70,y),(77,y),(77,y+9),(96,y+9),c='rail');s.up((90,y+9),'+3V3',1);s.p('C66',96,y+12);s.w('C66.1',(96,y+9),c='rail');s.down('C66.2');s.p('TP3',84,y+9)
for k,nm in((31,'IMON'),(32,'VX_SENSE'),(34,'HV_SENSE')):
    y=s.pins['U6'][str(k)][1]/2.54;s.w(f'U6.{k}',(69,y),c='sense');s.hl(nm,(69,y),'r','input')
y=s.pins['U6']['33'][1]/2.54;s.w('U6.33',(66,y),c='gnd');s.down((66,y),'SGND',1)
def fet(q,rg,x,y,g):
    s.p(q,x,y);s.lab(g,(x-14,y));s.w((x-14,y),q+'.1',c='ctl');s.p(rg,x-6,y+3.5);s.w(rg+'.1','v',(x-6,y),c='ctl');s.down(rg+'.2');s.down(q+'.2','SGND',1)
s.box(5,68,56,96,'Gate disable');fet('Q7','R112',28,84,'GATE_EN');s.w('Q7.3','v',(28.5,79),(48,79),c='ctl');s.hl('GATE_DIS',(48,79),'r','output');s.p('R111',38,76);s.w('R111.2',(38,79),c='ctl');s.up('R111.1','+5V',0.5)
s.box(58,68,104,96,'Strike relay driver');fet('Q8','R113',82,84,'K_EN');s.w('Q8.3','v',(82.5,79),(98,79),c='ctl');s.hl('K_DRV',(98,79),'r','output');s.p('D41',90,76);s.w('D41.2',(90,79),c='ctl');s.up('D41.1','+12V_SAFE',0.5)
s.box(5,98,56,126,'Fan driver');fet('Q9','R114',28,114,'FAN_PWM');s.w('Q9.3','v',(28.5,109),(48,109),c='ctl');s.hl('FAN_N',(48,109),'r','output');s.p('D42',38,106);s.w('D42.2',(38,109),c='ctl');s.up('D42.1','+12V',0.5)
s.box(58,98,104,126,'E-stop and enable inputs')
s.up((66,104),'+12V_SAFE',0.5);s.flag((72,104));s.w((66,104),(72,104),c='rail');s.p('R115',66,107);s.w('R115.1',(66,104),c='rail');s.p('R116',66,113);s.w('R115.2','R116.1',c='ctl');s.down('R116.2');s.w((66,110),(74,110),c='ctl');s.lab('ESTOP_OK',(74,110),just='right bottom')
s.hl('EN_IN',(80,116),'l');s.p('R118',85,116,90);s.w((80,116),'R118.1',c='ctl');s.w('R118.2',(99,116),c='ctl');s.lab('ENABLE',(99,116),just='right bottom');s.p('R119',89,119.5);s.p('C67',93,119.5)
for q,x in(('R119',89),('C67',93)): s.w(q+'.1','v',(x,116),c='ctl');s.down(q+'.2')
s.p('R117',85,107,90);s.w('R117.1',(80,107),c='rail');s.up((80,107),'+3V3',1);s.w('R117.2',(98,107),c='ctl');s.hl('EN_SRC',(98,107),'r','output')
s.box(5,128,56,158,'Status LEDs')
for i,l in enumerate('ABC'):
    x=14+13*i;s.p(f'R{120+i}',x+1,140);s.lab('LED_'+l,(x-5,135));s.w((x-5,135),(x+1,135),f'R{120+i}.1',c='ctl');s.p(f'D{43+i}',x+1,146,180);s.w(f'R{120+i}.2',f'D{43+i}.2');s.down(f'D{43+i}.1')
s.note(9,152,'A: ready     B: arc on     C: fault')
s.box(58,128,104,158,'Heat-spreader temperature')
s.p('U8',84,143);s.p('R123',66,137);s.p('R124',72,137)
s.w('U8.1',(62,141),c='ctl');s.w('U8.2',(62,142),c='ctl');s.lab('SDA',(62,141));s.lab('SCL',(62,142),just='left top');s.w('R123.2','v',(66,141),c='ctl');s.w('R124.2','v',(72,142),c='ctl');s.w('R123.1','v',(66,134),(72,134),c='rail');s.w('R124.1','v',(72,134),c='rail');s.up((69,134),'+3V3',0.5);s.nc('U8.3')
s.w('U8.8',(95,141),c='rail');s.up((92,141),'+3V3',1);s.p('C68',95,145);s.w('C68.1',(95,141),c='rail');s.down('C68.2')
for k in('7','6','5','4'): s.w('U8.'+k,(90,s.pins['U8'][k][1]/2.54),c='gnd')
s.w((90,s.pins['U8']['7'][1]/2.54),(90,s.pins['U8']['4'][1]/2.54),c='gnd');s.down((90,s.pins['U8']['4'][1]/2.54),'SGND',1)
s.box(106,5,174,66,'Isolated RS-422, full duplex')
s.p('U7',142,34);Y=lambda k:s.pins['U7'][k][1]/2.54
s.w('U7.2',(111,Y('2')),c='rail');s.w('U7.8',(134,Y('8')),(134,Y('2')),c='rail');s.up((126,Y('2')),'+5V',2);s.p('C69',111,Y('2')+4);s.p('C70',119,Y('2')+4)
for q,x in(('C69',111),('C70',119)): s.w(q+'.1','v',(x,Y('2')),c='rail');s.down(q+'.2')
s.w('U7.4',(130,Y('4')),(130,41),(126,41),c='ctl');s.p('R126',125,41,90);s.w('R126.1',(118,41),c='ctl') if False else None
s.w((126,41),'R126.2',c='ctl');s.w('R126.1',(112,41),c='ctl');s.lab('RX',(110,41));s.w((112,41),(110,41),c='ctl');s.p('R127',117,44);s.w('R127.1','v',(117,41),c='ctl');s.down('R127.2')
s.w('U7.6',(133,Y('6')),(133,Y('6')-0),c='ctl');s.w((133,Y('6')),(132,Y('6')),c='rail');s.w((132,Y('6')),(132,Y('2')),c='rail')
s.w('U7.5',(135,Y('5')),(135,Y('10')),c='gnd');
for k in('1','3','9','10'): s.w('U7.'+k,(135,Y(k)),c='gnd')
s.down((135,Y('10')),'SGND',1)
s.p('Q10',124,56);s.lab('TX',(112,56));s.w((112,56),'Q10.1',c='ctl');s.down('Q10.2','SGND',1);s.w('Q10.3','v',(124.5,50),(128,50),c='ctl');s.w((128,50),(131,50),(131,Y('7')),'U7.7',c='ctl');s.p('R125',124.5,48);s.w('R125.2',(124.5,50),c='ctl');s.up('R125.1','+5V',0.5)
s.w('U7.12',(171,Y('12')),c='rail');s.w('U7.19',(150,Y('19')),(150,Y('12')),c='rail');s.up((154,Y('12')),'+5V_ISO',2)
for q,x in(('C71',157),('C72',164),('C73',171)): s.p(q,x,Y('12')-4) if False else s.p(q,x,Y('12')+3.5);s.w(q+'.1','v',(x,Y('12')),c='rail');s.down(q+'.2','GND_ISO',0.5)
for k,nm,sh in(('13','RS_Y','output'),('15','RS_Z','output'),('18','RS_A','input'),('17','RS_B','input')):
    row={'13':40,'15':43,'18':46,'17':49}[k];dx={'13':156,'15':155,'18':154,'17':153}[k]
    s.w('U7.'+k,(dx,Y(k)),(dx,row),(166,row),c='ctl');s.hl(nm,(166,row),'r',sh)
s.p('R128',160,47.5) if False else None
s.p('R128',160,54);s.w('R128.1','v',(160,49),c='ctl');s.w('R128.2','v',(160,57),(157,57),(157,46),c='ctl')
for k in('11','14','16','20'): s.w('U7.'+k,(149.5,Y(k)),c='gnd')
s.w((149.5,Y('11')),(149.5,Y('20')),c='gnd');s.down((149.5,Y('20')),'GND_ISO',2)
s.w((149.5,Y('20')),(149.5,60),(166,60),c='gnd') if False else None
s.box(106,68,174,158,'Start sequence')
s.notes(109,73,['1   Boot. RUN, GATE_EN and K_EN stay low. The UC3846 and drivers are off.','2   Wait for E-stop closed and ENABLE or a host start command.','3   Set ISET to 1.5 A or more. Raise GATE_EN, then RUN.','4   Close K1. The ladder charges and strikes about every 3 ms.','5   VX below 450 V and IMON above 0.3 A for 5 ms: arc established.','6   Open K1. Ramp ISET to the request. Report telemetry at 20 Hz.',
 '7   IMON below 0.1 A for 2 ms: arc lost. Return to step 4.','8   No arc within 1 s: stop for 4 s, then retry five times.','','# Fault stops','E-stop open, heat spreader above 85 C, VX above 1650 V while running,','IMON above 3.6 A for 1 ms, or 1 s without a watchdog refresh.','','# Host link','115200 baud, 8N1. ASCII commands: SET, START, STOP, STAT, CLR.','U7 inverts nothing. Q10 inverts TX; firmware sets UART.INV_TX.'],dy=2.5)
s.box(176,5,229,120,'Supervisor calculations')
s.notes(178,9,['# 3.3 V supply','U5 0.3 mA, U8 0.3 mA, sense pullups 1.4 mA.','The Pico regulator supplies up to 300 mA.','# 5 V supply','Pico 40 mA, U7 90 mA into a 120 R line, U4 0.2 mA.','PS3 supplies 500 mA.',
 '# RX divider','5 V x 10 / (10 + 4.7) = 3.40 V, inside the 3.63 V pin limit.','# E-stop sense','12 V x 10 / 43 = 2.79 V.','# ISET','PWM at 61 kHz, 11 bits: 3.3 V / 2048 = 1.6 mA per step.','R96, C59, R97, C60: two 1 ms poles, ripple below 1 mA.','R98 holds ISET at zero while the Pico resets.',
 '# ADC scale','IMON: 0.81 mA per count.','VX: 0.40 V per count.','HV output: 2.8 V per count.','# Watchdog','A Pico reset floats RUN and GATE_EN. R104 and R112 pull both low.'])
# ------------------------------------------------------------------ 1 root
s=new('root','Root','PlasmaBridge_R5.kicad_sch','A3','PlasmaBridge R5',('120 V dc to a 7.5 kV spark and a 0.5 to 3 A arc, 600 V compliance, isolated.','All physical connectors are on this page. Every functional block has its own sheet.'),idx=1,root=True)
s.sheet(S['in'],40,10,30,14,[('IN_P','l',4,'input'),('PGND','l',8,'passive')])
s.sheet(S['br'],40,32,30,16,[('PWM_A','l',4,'input'),('PWM_B','l',6,'input'),('GATE_DIS','l',10,'input'),('XF_P1','r',4,'output'),('LX2','r',6,'output'),('CT_A','r',11,'output'),('CT_B','r',13,'output')])
s.sheet(S['rx'],84,32,30,16,[('XF_P1','l',4,'input'),('LX2','l',6,'input'),('SEC_A','r',3,'output'),('SEC_B','r',5,'output'),('VX','r',8,'output'),('OUT_RTN','r',11,'passive'),('VX_SENSE','r',14,'output')])
s.sheet(S['st'],122,32,24,20,[('SEC_A','l',3,'input'),('SEC_B','l',5,'input'),('VX','l',8,'input'),('K_DRV','l',17,'input'),('HV_OUT','r',4,'output'),('OUT_RTN','r',11,'bidirectional'),('HV_SENSE','l',19,'output')])
s.sheet(S['ct'],40,62,30,22,[('ISET_PWM','l',15,'input'),('RUN','l',18,'input'),('PWM_A','l',4,'output'),('PWM_B','l',6,'output'),('CT_A','r',4,'input'),('CT_B','r',6,'input'),('OUT_RTN','r',10,'input'),('IMON','r',15,'output')])
s.sheet(S['su'],84,62,30,40,[('ISET_PWM','l',33,'output'),('RUN','l',36,'output'),('IMON','l',15,'input'),('GATE_DIS','l',19,'output'),('VX_SENSE','r',4,'input'),('HV_SENSE','r',8,'input'),('K_DRV','r',6,'output'),('FAN_N','r',13,'output'),('EN_SRC','r',19,'output'),('EN_IN','r',21,'input'),('RS_Y','r',27,'output'),('RS_Z','r',29,'output'),('RS_A','r',31,'input'),('RS_B','r',33,'input')])
i,b,x,t,c,u='Input and bias','Full bridge','Transformer and rectifier','Strike and output','Current control','Supervisor and link'
s.p('J1',22,15);s.w('J1.1',i+'.IN_P',c='hv');s.w('J1.2',(33,15),(33,18),i+'.PGND',c='gnd')
s.w(b+'.XF_P1',x+'.XF_P1',c='hv');s.w(b+'.LX2',x+'.LX2',c='hv')
s.w(b+'.CT_A',(76,43),(76,66),c+'.CT_A',c='sense');s.w(b+'.CT_B',(74,45),(74,68),c+'.CT_B',c='sense')
s.w(b+'.PWM_A',(35,36),(35,66),c+'.PWM_A',c='ctl');s.w(b+'.PWM_B',(37,38),(37,68),c+'.PWM_B',c='ctl')
s.w(x+'.SEC_A',t+'.SEC_A',c='hv');s.w(x+'.SEC_B',t+'.SEC_B',c='hv');s.w(x+'.VX',t+'.VX',c='hv')
s.w(x+'.VX_SENSE',(117,46),(117,66),u+'.VX_SENSE',c='sense')
s.w(t+'.K_DRV',(119,49),(119,68),u+'.K_DRV',c='ctl');s.w(t+'.HV_SENSE',(120.5,51),(120.5,70),u+'.HV_SENSE',c='sense')
s.w(x+'.OUT_RTN',(116,43),(116,57),(150,57),(150,43),t+'.OUT_RTN',c='gnd');s.w((116,57),(78,57),(78,72),c+'.OUT_RTN',c='gnd')
s.w(c+'.IMON',u+'.IMON',c='sense');s.w(u+'.GATE_DIS',(80,81),(80,54),(33,54),(33,42),b+'.GATE_DIS',c='ctl')
s.w(u+'.ISET_PWM',(33,95),(33,77),c+'.ISET_PWM',c='ctl');s.w(u+'.RUN',(31,98),(31,80),c+'.RUN',c='ctl')
s.p('J2',156,36,refat=(0,-3.8),valat=(0,99)) if False else None
s.p('J2',156,36,refat=(1.2,-5.0),valat=(1.2,-3.0));s.w(t+'.HV_OUT','J2.1',c='hv');s.p('J3',156,43,refat=(1.2,-5.0),valat=(1.2,-3.0));s.w((150,43),'J3.1',c='gnd')
s.p('J6',146,75,mir='y');s.w(u+'.FAN_N','J6.2',c='ctl');s.w('J6.1',(138,74),c='rail');s.up((138,74),'+12V',1)
s.p('J4',146,67,mir='y');s.w('J4.1',(138,66),c='rail');s.up((138,66),'+12V',1);s.w('J4.2',(132,67),c='rail');s.up((132,67),'+12V_SAFE',1)
s.p('J5',146,82,mir='y');s.w(u+'.EN_SRC','J5.1',c='ctl');s.w(u+'.EN_IN',(120,83),(120,82),'J5.2',c='ctl')
s.p('J7',146,92,mir='y');s.w(u+'.RS_Y','J7.1',c='ctl');s.w(u+'.RS_Z',(120,91),(120,90),'J7.2',c='ctl');s.w(u+'.RS_A',(122,93),(122,91),'J7.3',c='ctl');s.w(u+'.RS_B',(124,95),(124,92),'J7.4',c='ctl')
s.w('J7.5',(138,93),c='gnd');s.w('J7.6',(138,94),c='gnd');s.w((138,93),(138,94),c='gnd');s.down((138,94),'GND_ISO',1);s.flag((138,93))
for k in range(6): s.p(f'H{k+1}',12+7*k,110)
s.p('TP4',58,110);s.down('TP4.1','SGND',0.5);s.w('TP4.1',(64,110),c='gnd');s.flag((64,110))
s.note(8,62,'J1  120 V dc input');s.note(8,64.4,'J2  spark and arc output, 7.5 kV peak');s.note(8,66.8,'J3  output return');s.note(8,69.2,'J4  E-stop loop');s.note(8,71.6,'J5  enable contact');s.note(8,74,'J6  12 V fan');s.note(8,76.4,'J7  RS-422 host link')
root=S['root'];paths={root.file:'/'+root.uuid}
for k,v in S.items():
    if v is not root: paths[v.file]=f'/{root.uuid}/{v.symuuid}'
if __name__=='__main__':
    symlib.write_lib(f'{OUT}/PB_R5.kicad_sym')
    placed=[r for v in S.values() for r in v.placed]
    import collections
    dup=[r for r,n in collections.Counter(placed).items() if n>1];miss=set(parts.P)-set(placed)
    print('duplicates',dup,'missing',sorted(miss))
    for v in S.values(): v.write(OUT,paths)
    open(f'{OUT}/sym-lib-table','w').write('(sym_lib_table (version 7)\n  (lib (name "PB_R5")(type "KiCad")(uri "${KIPRJMOD}/PB_R5.kicad_sym")(options "")(descr "PlasmaBridge R5 symbols"))\n)\n')
    open(f'{OUT}/fp-lib-table','w').write('(fp_lib_table (version 7)\n  (lib (name "PB_R5")(type "KiCad")(uri "${KIPRJMOD}/PB_R5.pretty")(options "")(descr "PlasmaBridge R5 land patterns"))\n)\n')
