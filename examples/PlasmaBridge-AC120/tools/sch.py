#!/usr/bin/env python3
"""Draw the AC120 schematic (KiCad 10 format). Run build_sch.sh to draw, export the netlist, compare it with parts.py and run ERC."""
import os
from sheet import Sheet
import symlib,parts
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
S={}
def new(k,*a,idx=0,**kw): s=Sheet(*a,**kw);s.idx=idx;S[k]=s;return s
def yy(s,r,k): return s.pins[r][str(k)][1]/2.54
def xx(s,r,k): return s.pins[r][str(k)][0]/2.54
# ------------------------------------------------------------------ 2 AC input and bias
s=new('in','AC input and bias','Input.kicad_sch','A3','120 V ac input, bulk storage and bias supplies',('GBJ2510; MF72 5D20; Hi-Link HLK-5M12; UTC 78L05.','Everything left of PS2 is live to the mains. PGND is not earth.'),idx=2)
s.box(5,5,66,45,'AC input')
s.hl('L_IN',(9,14));s.p('F1',15,14,90);s.w((9,14),'F1.1',c='ac');s.hl('N_IN',(9,33));s.w((9,33),(70,33),c='ac')
s.w('F1.2',(59,14),c='ac');s.p('RT1',60,14,90,refat=(0,-4.2),valat=(0,4.0))
s.p('RV1',22,23.5);s.p('C1',33,23.5)
for q,x in(('RV1',22),('C1',33)): s.w(q+'.1','v',(x,14),c='ac');s.w(q+'.2','v',(x,33),c='ac')
s.p('R1',42,20);s.p('R2',42,27);s.w('R1.1','v',(42,14),c='ac');s.w('R1.2','R2.1',c='ac');s.w('R2.2','v',(42,33),c='ac')
s.p('C2',51,19);s.p('C3',51,28);s.w('C2.1','v',(51,14),c='ac');s.w('C2.2','C3.1',c='gnd');s.w('C3.2','v',(51,33),c='ac');s.w((51,23.5),(57,23.5),c='gnd');s.down((57,23.5),'PE',1)
s.note(8,37,'R1, R2 discharge C1 in 0.1 s after unplugging.');s.note(8,39.4,'C2, C3 leak 0.1 mA each to earth at 120 V. PE must be connected.')
s.box(68,5,124,45,'Rectifier and bulk storage')
s.p('BR1',79,23);s.w('RT1.2','h',(79,14),'BR1.3',c='ac');s.w((70,33),(79,33),'BR1.2',c='ac')
s.w('BR1.1',(72,23),(72,39),(116,39),c='gnd');s.w('BR1.4',(116,23),c='hv');s.up((87,23),'+170V',2,c='hv');s.flag((84.5,23));s.down((87,39),'PGND',1);s.flag((76,39))
for q,x in(('C4',90),('C5',99),('C6',108)): s.p(q,x,30);s.w(q+'.1','v',(x,23),c='hv');s.w(q+'.2','v',(x,39),c='gnd')
s.p('R3',116,27);s.p('D1',116,34,180);s.w('R3.1',(116,23),c='hv');s.w('R3.2','D1.2',c='hv');s.w('D1.1',(116,39),c='gnd')
s.note(92,42,'D1 lit: the bus is live.')
def psu(r,x,y,rail,gnd,cs,tp=()):
    s.p(r,x,y);a,b=yy(s,r,1),yy(s,r,2);s.w(r+'.1',(x-13,a),c='hv');s.up((x-13,a),'+170V',2,c='hv');s.w(r+'.2',(x-8,b),c='gnd');s.down((x-8,b),'PGND',2)
    s.w(r+'.4',(x+28,a),c='rail');s.w(r+'.3',(x+8,b),c='gnd');s.down((x+8,b),gnd,2);s.up((x+11,a),rail,2)
    for q,dx in cs: s.p(q,x+dx,a+4);s.w(q+'.1','v',(x+dx,a),c='rail');s.down(q+'.2',gnd)
s.box(5,47,60,72,'12 V for the primary side');psu('PS1',24,59,'+12V_P','PGND',(('C7',16),('C8',24)));s.p('TP1',52,58)
s.box(62,47,124,72,'12 V for the secondary side');psu('PS2',81,59,'+12V','SGND',(('C9',16),('C10',24)));s.p('TP6',109,58)
s.p('C11',117,64);s.w('C11.1',(117,61.5),(114,61.5),c='gnd');s.down((114,61.5),'PGND',1);s.down('C11.2','SGND')
s.box(5,74,60,99,'5 V for the control amplifiers')
s.p('U6',31,86);a,b=yy(s,'U6',3),yy(s,'U6',2);s.w('U6.3',(14,a),c='rail');s.up((21,a),'+12V_SAFE',2);s.p('C12',14,a+4);s.w('C12.1',(14,a),c='rail');s.down('C12.2');s.w('U6.2',(25,b),c='gnd');s.down((25,b),'SGND',3)
s.w('U6.1',(44,a),c='rail');s.p('C13',44,a+4);s.w('C13.1','v',(44,a),c='rail');s.down('C13.2');s.up((40,a),'+5V',2)
s.box(62,74,124,99,'Mains barrier')
s.notes(64.5,78,['T1, PS2, U4, U5 and C11 are the only parts that cross it.','PS2 is rated 3 kVac input to output. C11 is a Y1 part.','U4 and U5: 5 kVrms, 7.5 mm between the pad rows.','T1: 1.07 mm of core material between the windings,','5.1 mm or more between their copper on every layer.','Everywhere else on the board: 6.4 mm or more. See review/barrier.txt.'])
s.box(126,5,160,99,'Input calculations')
s.notes(128,9,['# Bus','108 to 132 Vac: 122 to 184 V dc with ripple.','C4-C6 = 1410 uF. 250 V parts at 184 V: 74 percent.','Ripple at 3 A out: 11 V. At 5 A: 18 V.',
 '# Line current','No power factor correction.','3 A out: 5.6 A rms. 5 A out: 8.9 A rms.','F1 = 10 A slow, high breaking capacity.',
 '# Inrush','RT1 = 5 R cold: 187 V / 5 R = 37 A peak.','Allow a minute to cool before switching on again.','RT1 settles near 0.09 R at 7 A: 4 W.',
 '# Rectifier','3 A out: 2 x 0.9 V x 2.5 A = 4.5 W.','5 A out: 2 x 0.95 V x 4.3 A = 8 W. Bolt BR1 to metal.',
 '# Stored energy','0.5 x 1410 uF x (184 V)^2 = 24 J.','PS1, PS2 and R3 pull the bus down after switch-off.','Wait for D1 to go out, then measure.',
 '# Bias load','+12V_P: UC3846 25 mA, gates 20 mA, of 450 mA.','+12V: fan 200 mA, control 25 mA, of 450 mA.'])
# ------------------------------------------------------------------ 3 bridge
s=new('br','Full bridge','Bridge.kicad_sch',(594,300),'106 kHz full bridge and gate drive',('TI UCC21520, SLUSCJ9; onsemi FDB33N25.','One UCC21520 per leg. The UC3846 alternates diagonals A and B.'),idx=3)
s.box(5,5,130,52,'Leg 1');s.box(5,54,130,101,'Leg 2')
for (yb,u,qh,ql,lx,c0,r0,d,a,b,n) in((16,'U1','Q1','Q2','LX1',20,4,'D2','PWM_A','PWM_B',1),(65,'U2','Q3','Q4','LX2',23,10,'D3','PWM_B','PWM_A',2)):
    s.p(u,40,yb+11)
    for pin,row,nm in((1,0,a),(2,2,b)):
        s.w(f'{u}.{pin}',(14,yb+row),c='ctl')
        if n==1: s.hl(nm,(14,yb+row));s.lab(nm,(20,yb+row))
        else: s.lab(nm,(14,yb+row))
    s.w(u+'.5',(33,yb+4),c='gnd');s.down((33,yb+4),'PGND',1)
    s.p(f'R{r0}',28,yb+9);s.w(u+'.6','h',f'R{r0}.1');s.down(f'R{r0}.2','PGND')
    s.w(u+'.3',(13,yb+13),c='rail');s.w(u+'.8',(34,yb+14),(34,yb+13),c='rail');s.up((13,yb+13),'+12V_P',1)
    s.p(f'C{c0}',20,yb+16);s.w(f'C{c0}.1','v',(20,yb+13),c='rail');s.down(f'C{c0}.2','PGND')
    s.w(u+'.4',(33,yb+18),c='gnd');s.down((33,yb+18),'PGND',2);s.nc(u+'.7',u+'.12',u+'.13')
    s.p(f'R{r0+2}',74,yb,90);s.w(u+'.15',f'R{r0+2}.1');s.p(qh,100,yb);s.w(f'R{r0+2}.2',qh+'.1');s.p(f'R{r0+3}',90,yb+4);s.w(f'R{r0+3}.1','v',(90,yb));s.w(f'R{r0+3}.2','v',(90,yb+8),c='hv')
    s.w(u+'.14',(100.5,yb+8),c='hv');s.w(u+'.16',(66,yb+4),c='rail')
    s.p(f'C{c0+2}',56,yb+6);s.w(f'C{c0+2}.1','v',(56,yb+4),c='rail');s.w(f'C{c0+2}.2','v',(56,yb+8),c='hv')
    s.p(d,68,yb+4,90);s.p(f'R{r0+1}',76,yb+4,90);s.w((66,yb+4),d+'.1',c='rail');s.w(d+'.2',f'R{r0+1}.1',c='rail');s.w(f'R{r0+1}.2',(83,yb+4),c='rail');s.up((83,yb+4),'+12V_P',1)
    s.up(qh+'.2','+170V',2,c='hv');s.w(qh+'.3',(100.5,yb+8),c='hv')
    s.p(ql,100,yb+19);s.w((100.5,yb+8),ql+'.2',c='hv');s.w((100.5,yb+10),(118,yb+10),c='hv');s.lab(lx,(118,yb+10),just='right bottom')
    s.p(f'R{r0+4}',74,yb+19,90);s.w(u+'.10',f'R{r0+4}.1');s.w(f'R{r0+4}.2',ql+'.1');s.p(f'R{r0+5}',90,yb+22);s.w(f'R{r0+5}.1','v',(90,yb+19));s.down(f'R{r0+5}.2','PGND');s.down(ql+'.3','PGND',2)
    s.w(u+'.11',(68,yb+13),c='rail');s.up((68,yb+13),'+12V_P',1);s.p(f'C{c0+1}',56,yb+14.5);s.w(f'C{c0+1}.1','v',(56,yb+13),c='rail');s.down(f'C{c0+1}.2','PGND',0.5)
    s.w(u+'.9',(48,yb+22),c='gnd');s.down((48,yb+22),'PGND',2)
s.box(132,5,178,52,'Bridge bypass')
s.w((136,18),(171,18),c='hv');s.up((141,18),'+170V',2,c='hv')
for i,c in enumerate(['C14','C15','C16','C17','C18','C19']): s.p(c,136+7*i,24,refat=(2.0,-1.0,'left'),valat=(2.0,1.0,'left'));s.w(c+'.1','v',(136+7*i,18),c='hv');s.w(c+'.2','v',(136+7*i,31),c='gnd')
s.w((136,31),(171,31),c='gnd');s.down((153,31),'PGND',1)
s.notes(135,37,['C16, C17 sit across Q1/Q2. C18, C19 sit across Q3/Q4.','C14, C15 supply the 213 kHz pulse: 10 A peak at 5 A out.'])
s.box(132,54,178,101,'Primary current and transformer drive')
s.p('T2',152,70);s.w('T2.8','v',(150,64),(138,64),c='hv');s.lab('LX1',(138,64));s.w('T2.7','v',(150,76),(168,76),c='hv');s.hl('XF_P1',(168,76),'r','output')
s.w('T2.1',(168,69),c='sense');s.hl('CT_A',(168,69),'r','output');s.w('T2.3',(168,71),c='sense');s.hl('CT_B',(168,71),'r','output');s.nc('T2.2')
s.w((138,84),(168,84),c='hv');s.lab('LX2',(138,84));s.hl('LX2',(168,84),'r','output')
s.notes(135,89,['T2 reads both half cycles and resets itself.','Both of its windings are on the primary side.'])
s.box(180,5,228,86,'Bridge calculations')
s.notes(182,9,['# Operating point, from sim/','fSW = 106 kHz per diagonal, 213 kHz ripple.','3 A out: D = 0.60, IPRI = 3.5 A rms, 7 A peak.','5 A out: D = 0.63, IPRI = 5.6 A rms, 10 A peak.',
 '# MOSFET loss, each','RDS(on) = 94 mR at 25 C, about 190 mR hot.','3 A out: 1.2 W conduction, about 2 W switching.','5 A out: 3 W conduction, about 3 W switching.',
 '# Voltage stress','VDS = 184 V bus of 250 V: 74 percent.','C16-C19 hold the ringing down. Keep them at the devices.',
 '# Bootstrap','Q = 37 nC gate + 1.8 mA x 9 us bias = 53 nC.','dV = 53 nC / 1 uF = 53 mV per cycle.',
 '# Dead time','UC3846 discharge interval sets 350 ns.','R4, R10 = 22 kR: UCC21520 enforces 220 ns.',
 '# Single-fault behavior','A shorted MOSFET opens F1.','T1 passes no dc to the output.'])
# ------------------------------------------------------------------ 4 transformer, rectifier, output
s=new('rx','Transformer and output','Output.kicad_sch',(470,297),'Planar transformer, rectifier, choke and output',('TDK B66291 ELP 43/10/28 with I 43/4/28; HXY HC3D05120E.','6 : 8 turns printed in a 4-layer board, designed in Planar Studio.'),idx=4)
s.box(5,5,64,56,'Planar transformer and rectifier')
s.p('L1',97,13,90);s.p('R23',117,47,270,refat=(0,-4.3),valat=(0,4.0));s.p('T1',24,30);s.hl('XF_P1',(9,28));s.w((9,28),'T1.1',c='hv');s.hl('LX2',(9,32));s.w((9,32),'T1.2',c='hv')
for x,t,b,y,n in((43,'D4','D6',28,3),(54,'D5','D7',32,4)):
    s.p(t,x,19);s.p(b,x,41);s.w(t+'.1','v',(x,13),c='hv');s.w(t+'.2','v',(x,y),c='hv');s.w((x,y),'v',b+'.1',c='hv');s.w(b+'.2','v',(x,47),c='hv');s.w(f'T1.{n}',(x,y),c='hv')
s.lab('SEC_A',(30,28));s.lab('SEC_B',(30,32))
s.w((43,13),'L1.1',c='hv');s.lab('RECT_P',(57,13));s.w((43,47),'R23.2',c='hv');s.lab('RECT_N',(57,47))
s.box(66,5,109,56,'Snubber, clamp and choke')
s.p('C26',70,20);s.w('C26.1','v',(70,13),c='hv');s.p('R16',70,32);s.p('R17',78,32);s.w('C26.2','R16.1',c='hv');s.w((70,28),(78,28),'R17.1',c='hv');s.w('R16.2','v',(70,47),c='hv');s.w('R17.2','v',(78,47),c='hv')
s.p('D8',87,18,180);s.w('D8.2','v',(87,13),c='hv');s.p('C27',87,35);s.w('D8.1','v','C27.1',c='hv');s.w('C27.2','v',(87,47),c='hv')
for q,x in(('C47',95),('C48',103)): s.p(q,x,35);s.w(q+'.1','v',(x,31),c='hv');s.w(q+'.2','v',(x,47),c='hv')
s.w((87,31),(103,31),c='hv');s.p('R18',95,26,90);s.p('R57',102,26,90,refat=(0,2.8),valat=(0,4.6));s.w((87,26),'R18.1',c='hv');s.w('R18.2','R57.1',c='hv');s.lab('VCLAMP',(88,26))
s.w('R57.2',(106,26),(106,13),c='hv')
s.w('L1.2',(162,13),c='hv')
s.box(111,5,176,56,'Output')
s.w('R23.1',(162,47),c='gnd');s.w((117,52),(114,52),(114,47),c='sense');s.hl('RECT_N',(117,52),'r','output')
for q,x in(('C28',124),('C29',133),('C30',142)): s.p(q,x,30);s.w(q+'.1','v',(x,13),c='hv');s.w(q+'.2','v',(x,47),c='gnd')
s.p('R19',151,24);s.p('R20',159,24);s.w('R19.1','v',(151,13),c='hv');s.w('R20.1','v',(159,13),c='hv');s.w('R19.2','v',(151,31),c='hv');s.w('R20.2','v',(159,31),(151,31),c='hv')
s.p('D9',151,38,180);s.w((151,31),'D9.2',c='hv');s.w('D9.1',(151,47),c='gnd')
s.up((147,13),'+120V_OUT',2,c='hv');s.flag((114,13));s.down((147,47),'SGND',1);s.flag((121,47));s.hl('+120V_OUT',(162,13),'r','output');s.hl('SGND',(162,47),'r','passive')
s.note(155,38,'D9 lit: the output');s.note(155,40.2,'is live. R19, R20');s.note(155,42.4,'empty C28, C29.')
s.box(5,58,88,99,'Transformer calculations');s.box(90,58,176,99,'Rectifier and output calculations')
s.notes(8,62,['# Core','TDK ELP 43/10/28 + I 43/4/28, N87. AE = 225 mm2.','One 0.05 mm polyimide film on each mating face. LM = 77 uH.',
 '# Winding, from magnetics/T1.planar.json','Primary 6 turns: 3 on F.Cu, 3 on In1. Secondary 8 turns: 4 on In2, 4 on B.Cu.','The 1.07 mm core of a standard 1.6 mm board separates them.','LLEAK = 0.96 uH. 4.7 W copper at 3 A, 13.1 W at 5 A.',
 '# Flux','VO + VF = 122 V. B = 122 x 0.75 / (4 x 106 kHz x 6 x 225 mm2)','= 160 mT peak. Core loss about 3 W. Saturation 390 mT at 100 C.','Worst case, full duty at 184 V: 263 mT.',
 ]);s.notes(93,62,['# Voltage available','VSEC = 1.333 x 122 V = 163 V at 108 Vac. Duty 0.75.',
 '# Rectifier stress','245 V flat, 435 V peak ringing at 132 Vac, on 1200 V diodes.','One pulse reaches 632 V when 5 A is unloaded at once.','R18 + R57: 141 V and 0.1 W each at 132 Vac.',
 '# Choke','L1 = 220 uH at zero bias, about 160 uH at 5 A.','dI = VO (1 - D) / (L x 213 kHz) = 1.4 A pp.',
 '# Output','C28, C29: 200 uF. Ripple 0.6 V pp, mostly 120 Hz.','R19, R20 = 50 kR: 0.3 W. 120 V to 30 V in 14 s.',
 '# Shunt','R23 = 20 mR: 0.1 V and 0.5 W at 5 A. It reads the choke current.'])
# ------------------------------------------------------------------ 5 primary control
s=new('pc','Primary control','Control.kicad_sch','A3','Peak-current-mode controller and isolated feedback',('TI UC3846, SLUS352C; Lite-On LTV-817S.','Every pulse has a hardware current limit. No light from U4 means no power.'),idx=5)
s.box(5,5,57,45,'Primary current sense')
s.hl('CT_A',(9,19));s.hl('CT_B',(9,23))
for x,t,b,y in((18,'D10','D12',19),(26,'D11','D13',23)):
    s.p(t,x,15);s.p(b,x,28);s.w(t+'.2','v',(x,y),c='sense');s.w((x,y),'v',b+'.1',c='sense');s.w((9,y),(x,y),c='sense');s.w(t+'.1','v',(x,11),c='sense');s.down(b+'.2','PGND')
s.w((18,11),(41,11),c='sense')
for q,x in(('R24',32),('R25',37.5)): s.p(q,x,15);s.w(q+'.1','v',(x,11),c='sense');s.down(q+'.2','PGND')
s.p('R26',42,11,90);s.w('R26.2',(65,11),(65,19),c='sense');s.p('C31',45,15,refat=(1.6,-1.0,'left'),valat=(1.6,1.0,'left'));s.w('C31.1','v',(45,11),c='sense');s.down('C31.2','PGND');s.p('C32',51,15,refat=(1.6,-1.0,'left'),valat=(1.6,1.0,'left'));s.w('C32.1','v',(51,11),c='sense');s.down('C32.2','PGND')
s.lab('CS_P',(59.5,11));s.p('TP4',63.5,11)
s.box(59,5,118,64,'UC3846 current-mode controller')
s.p('U3',84,32);y0=yy(s,'U3',4)
s.w((65,19),'U3.4',c='sense');s.w('U3.3',(75,y0+2),c='gnd');s.down((75,y0+2),'PGND',1)
s.w('U3.5',(70,y0+5),c='rail');s.lab('VREF',(70,y0+5));s.w('U3.6',(75,y0+8),c='gnd');s.down((75,y0+8),'PGND',1);s.w('U3.7',(69,y0+11));s.p('TP11',69,y0+11)
s.w('U3.1',(64,y0+15),c='ctl');s.hl('V_CTL',(64,y0+15)) if False else s.lab('V_CTL',(64,y0+15));s.w('U3.16',(64,y0+18),c='ctl');s.lab('SHDN',(64,y0+18))
s.w('U3.15',(110.5,y0),c='rail');s.w('U3.13',(93,y0+1),(93,y0),c='rail');s.up((97,y0),'+12V_P',1)
for q,x in(('C35',104),('C36',110.5)): s.p(q,x,y0+4);s.w(q+'.1','v',(x,y0),c='rail');s.down(q+'.2','PGND')
s.w('U3.2',(96,y0+4),c='rail');s.lab('VREF',(92,y0+4));s.p('C34',96,y0+7);s.w('C34.1','v',(96,y0+4),c='rail');s.down('C34.2','PGND');s.p('TP3',96,y0+4) if False else None
for pin,rs,rp,nm,x in((11,'R28','R30','PWM_A',104),(14,'R29','R31','PWM_B',110)):
    y=yy(s,'U3',pin);s.p(rs,98.5,y,90);s.w(f'U3.{pin}',rs+'.1',c='ctl');s.w(rs+'.2',(112,y),c='ctl');s.hl(nm,(112,y),'r','output');s.p(rp,x,y0+20);s.w(rp+'.1','v',(x,y),c='ctl');s.down(rp+'.2','PGND')
s.w('U3.8',(94,y0+18));s.p('C33',94,y0+22);s.w('C33.1','v',(94,y0+18));s.down('C33.2','PGND')
s.p('R27',91,y0+27);s.w('U3.9','h',(91,y0+22),'R27.1');s.down('R27.2','PGND');s.nc('U3.10');s.w('U3.12',(90,y0+25),c='gnd') if False else None
s.down('U3.12','PGND',8)
s.box(5,47,53,98,'Isolated feedback')
s.hl('FB_A',(9,59));s.p('U4',26,60);s.w((9,59),'U4.1',c='ctl');s.w('U4.2',(20,61),c='gnd');s.down((20,61),'SGND',1)
s.p('R32',34,54);s.w('R32.2','v',(34,59),'U4.4',c='ctl');s.lab('VREF',(34,51));s.w((34,51),'R32.1',c='rail')
s.w('U4.3',(48,61),c='ctl');s.lab('V_CTL',(48,61),just='right bottom');s.p('R33',36,65);s.w('R33.1','v',(36,61),c='ctl');s.down('R33.2','PGND');s.p('C37',42,65);s.w('C37.1','v',(42,61),c='ctl');s.down('C37.2','PGND');s.p('TP5',40,61)
s.hl('OV_A',(9,79));s.hl('OV_K',(9,81));s.p('U5',26,80);s.w((9,79),'U5.1',c='ctl');s.w((9,81),'U5.2',c='ctl')
s.w('U5.4',(34,79),(34,75),c='rail');s.lab('VREF',(34,75),just='left bottom');s.w('U5.3',(48,81),c='ctl');s.lab('SHDN',(48,81),just='right bottom')
for q,x in(('R34',36),('C38',42)): s.p(q,x,85);s.w(q+'.1','v',(x,81),c='ctl');s.down(q+'.2','PGND')
s.note(8,91.5,'U4 carries the power demand. U5 stops the converter when the');s.note(8,93.7,'overvoltage detector fires.')
s.box(55,66,118,98,'Reference test point');s.lab('VREF',(62,76));s.w((62,76),(70,76),c='rail');s.p('TP3',70,76);s.w((80,76),(86,76),c='gnd');s.p('TP2',80,76);s.down((86,76),'PGND',1)
s.notes(58,83,['TP1 to TP5 and TP11 are referred to PGND, which is live to the mains.','Use an isolated supply or a differential probe, never a grounded scope clip.'])
s.box(120,5,159,98,'Control calculations')
s.notes(122,9,['# Oscillator','fOSC = 2.2 / (R27 x C33) = 213 kHz.','Each output runs at 106 kHz.','C33 is C0G, so the frequency does not drift.',
 '# Primary current scale','ICT = IPRI / 100. R24 || R25 = 5 R.','VCS = 50 mV per ampere, times 2.75 in the UC3846.',
 '# Slope compensation','The magnetizing current adds 2.1 A/us to the','sensed ramp. Half the choke down slope is 0.5 A/us.','No separate ramp is needed.',
 '# Pulse limit','IPRI peak = (V_CTL - 0.5 V) / (2.75 x 50 mR).','R32, R33 stop V_CTL at 2.45 V: 14 A typical,','12.7 A with the weakest UC3846.',
 '# Demand path','5 A out at 108 Vac: 10.2 A peak, V_CTL = 1.9 V.','U4 collector current 1.9 mA of 2.45 mA.',
 '# Overvoltage stop','U5 lifts SHDN past 0.35 V in about 10 us.','V_CTL is then driven through 1 kR from 5.1 V.','Above 3 mA the UC3846 stays off until the','mains is removed. Below 0.8 mA it restarts.'])
# ------------------------------------------------------------------ 6 secondary control
s=new('sc','Voltage and current control','Secondary.kicad_sch',(594,300),'Adjustable voltage, adjustable current and overvoltage trip',('TI INA180, SBOS741; onsemi LM358; JSCJ CJ431.','The lower demand wins. The trip has its own divider, reference and optocoupler.'),idx=6)
s.box(5,5,66,52,'Reference and setpoints')
s.up((12,11),'+12V_SAFE',1);s.p('R35',12,14);s.w((12,11),'R35.1',c='rail');s.w('R35.2','v',(12,20),c='rail');s.w((12,20),(50,20),c='rail');s.lab('REF2V5',(20,20))
s.p('U7',12,26);s.w('U7.2','v',(12,20),c='rail');s.w('U7.1',(9,26),(9,22),(12,22),c='rail');s.down('U7.3','SGND',1)
s.p('R36',28,24);s.w('R36.1','v',(28,20),c='rail');s.p('RV2',28,30,refat=(2.0,1.0,'left'),mir='y') if False else s.p('RV2',28,30,0,'y',refat=(-2.2,-1.0,'left'),valat=(-2.2,1.0,'left'));s.w('R36.2','RV2.3');s.p('R37',28,36);s.w('RV2.1','R37.1');s.down('R37.2')
s.w('RV2.2',(42,30),c='sense');s.lab('VSET',(42,30),just='right bottom');s.p('C39',34,34);s.w('C39.1','v',(34,30),c='sense');s.down('C39.2');s.p('D14',37.5,25.5);s.w('D14.2','v',(37.5,30),c='sense');s.up('D14.1','+12V_SAFE',1)
s.p('R44',50,24);s.w('R44.1',(50,20),c='rail');s.p('RV3',50,30,0,'y',refat=(-2.2,-1.0,'left'),valat=(-2.2,1.0,'left'));s.w('R44.2','RV3.3');s.w('RV3.1','v',(50,34),c='gnd');s.down((50,34),'SGND',1)
s.w('RV3.2',(63,30),c='sense');s.lab('ISET',(63,30),just='right bottom');s.p('C41',57,34);s.w('C41.1','v',(57,30),c='sense');s.down('C41.2')
s.note(8,43,'RV2: 22 to 120 V. RV3: 0 to 5.2 A. Clockwise raises both.');s.note(8,45.4,'C39 ramps the output up in about 0.1 s. D14 empties it when the E-stop opens.')
s.box(68,5,130,52,'Voltage loop')
s.up((72,11),'+120V_OUT',1,c='hv')
for i in range(3): s.p(f'R{38+i}',72,14+4*i)
s.w((72,11),'R38.1',c='hv');s.w('R38.2','R39.1',c='sense');s.w('R39.2','R40.1',c='sense');s.p('R41',72,31);s.w('R40.2','v','R41.1',c='sense');s.down('R41.2')
s.p('R42',79,27,90);s.w((72,27),'R42.1',c='sense');s.lab('VFB',(73,27))
s.p('U9',97,28);s.w((90,29),'U9.2',c='sense');s.w('R42.2',(90,27),(90,29),c='sense');s.w('U9.3',(93,24),c='sense');s.lab('VSET',(87,24)) if False else None
s.w((93,24),(86,24),c='sense');s.lab('VSET',(86,24));s.w((93,24),(93,27),c='sense') if False else None
s.p('R43',94,38,90);s.p('C40',101,38,90);s.w((90,29),(90,38),'R43.1',c='sense');s.w('R43.2','C40.1',c='sense');s.w('C40.2',(105,38),(105,28),c='sense');s.w('U9.1',(112,28),c='ctl')
s.p('D15',118,28,90);s.w((112,28),'D15.1',c='ctl');s.w('D15.2',(126,28),c='ctl');s.lab('DRV',(126,28),just='right bottom');s.lab('CV_O',(107,28))
s.note(76,46,'VFB = VOUT / 50.5. Crossover about 1 kHz.')
s.box(68,54,130,101,'Current loop')
s.hl('RECT_N',(75,71));s.p('R46',79,71,90);s.w((75,71),'R46.1',c='sense');s.p('R45',79,65,90);s.w('R45.1',(75,65),c='gnd');s.down((75,65),'SGND',1)
s.p('U8',93,68);s.w('R45.2',(88,65),(88,67),'U8.3',c='sense');s.w('R46.2',(88,71),(88,69),'U8.4',c='sense');s.p('C42',83,68);s.w('C42.1','v',(83,65),c='sense');s.w('C42.2','v',(83,71),c='sense')
s.up('U8.5','+5V',1);s.down('U8.2','SGND',1);s.p('C43',100,62);s.w((100,60),'C43.1',c='rail');s.up((100,60),'+5V',0.5);s.down('C43.2')
s.w('U8.1',(101,68),c='sense');s.lab('IMON',(97.5,68));s.p('TP8',101,68)
s.p('R47',80,88,90);s.lab('IMON',(73,88));s.w((73,88),'R47.1',c='sense')
s.p('U9',99,87,0,None,unit=2);s.w('R47.2','U9.6',c='sense');s.lab('ISET',(88,86));s.w((88,86),'U9.5',c='sense')
s.p('C44',99,94,90);s.w((86,88),(86,94),'C44.1',c='sense');s.w('C44.2',(106,94),(106,87),c='sense');s.w('U9.7',(112,87),c='ctl');s.p('D16',118,87,90);s.w((112,87),'D16.1',c='ctl');s.w('D16.2',(126,87),c='ctl');s.lab('DRV',(126,87),just='right bottom');s.lab('CC_O',(107,87))
s.note(103,58,'IMON = 0.4 V per ampere.')
s.box(5,54,66,101,'Demand to the primary side')
s.up((14,61),'+12V_SAFE',1);s.p('R48',14,64);s.w((14,61),'R48.1',c='rail');s.w('R48.2','v',(14,70),c='ctl');s.lab('DRV',(8,70));s.w((8,70),(20,70),c='ctl')
s.p('R49',21,70,90);s.p('D17',29,70,270,refat=(0,-3.4),valat=(0,3.4));s.p('D18',38,70,270,refat=(0,-3.4),valat=(0,3.4));s.w('R49.2','D17.2',c='ctl');s.w('D17.1','D18.2',c='ctl');s.w('D18.1',(60,70),c='ctl');s.hl('FB_A',(60,70),'r','output')
s.note(8,77,'R48 asks for full power. The two amplifiers can only pull DRV down,');s.note(8,79.2,'so the lower demand wins, and losing +12V_SAFE turns the power off.');s.note(8,81.4,'D17, D18 put the off point at 2.5 V, above the 1.2 V an LM358 can reach.')
s.p('U9',18,91,0,None,unit=3,refat=(5.0,-1.0,'left'),valat=(5.0,1.0,'left'));s.up('U9.8','+5V',1);s.down('U9.4','SGND',1);s.p('C45',32,91);s.up('C45.1','+5V',1);s.down('C45.2','SGND',1)
for q,x,n in(('TP9',50,'ISET'),('TP10',61,'VSET')): s.lab(n,(x-4,92));s.w((x-4,92),(x,92),c='sense');s.p(q,x,92)
s.box(132,5,178,72,'Overvoltage trip')
s.up((139,11),'+120V_OUT',1,c='hv')
for i in range(3): s.p(f'R{50+i}',139,14+4*i)
s.w((139,11),'R50.1',c='hv');s.w('R50.2','R51.1',c='sense');s.w('R51.2','R52.1',c='sense');s.p('R53',139,31);s.p('R54',139,36);s.w('R52.2','v','R53.1',c='sense');s.w('R53.2','R54.1',c='sense');s.down('R54.2')
s.p('U10',158,32);s.w((139,27),(147,27),(147,32),'U10.1',c='sense');s.lab('OV_REF',(140,27));s.p('C46',147,36);s.w('C46.1','v',(147,32),c='sense');s.down('C46.2');s.down('U10.3','SGND',1)
s.up((158,11),'+12V_SAFE',1);s.p('R55',158,14);s.w((158,11),'R55.1',c='rail');s.p('R56',158,22);s.w('R55.2','v','R56.1',c='ctl');s.w('R56.2','v','U10.2',c='ctl');s.w((158,18),(172,18),c='ctl');s.hl('OV_A',(172,18),'r','output');s.w((158,26),(172,26),c='ctl');s.hl('OV_K',(172,26),'r','output')
s.note(135,46,'Trips at 123.4 V. R56 takes the 1 mA the CJ431');s.note(135,48.2,'may draw before it trips, so U5 stays dark.');s.note(135,52,'Independent of the voltage loop except for its');s.note(135,54.2,'+12V_SAFE supply. Losing that supply stops the power anyway.')
s.box(180,5,228,86,'Secondary control calculations')
s.notes(182,9,['# Voltage setting','VFB = VOUT x 2 / 101. VSET = 0.43 to 2.38 V.','VOUT = 22 to 120 V. A 10 percent pot error moves the top by 0.3 V.','Resistors and U7 add up to 1.5 percent. Set it with a meter.',
 '# Current setting','ISET = 0 to 2.08 V: 0 to 5.2 A.','Read ISET at TP9 before connecting a load: 0.4 V per ampere.','INA180 and LM358 offsets: up to 30 mA.',
 '# Trip point','2.500 V x (99 + 2.047) / 2.047 = 123.4 V.','With 0.5 percent reference and 1 percent resistors: 120.8 to 126.0 V.','Measure it on every board. R54 trims it: 10 R moves it 0.6 V.',
 '# Voltage loop','R42 + 2 kR, R43 = 47 kR, C40 = 2.2 nF.','5 A to 60 mA load dump: no overshoot in simulation.','60 mA to 5 A step: 6 V dip.',
 '# Current loop','R47 x C44 = 0.47 ms. Crossover about 1.4 kHz.','A short draws 14 A peak from L1, then settles at the limit.',
 '# Demand','DRV open: (12 - 2.5) x 0.56 / 4.16 + 2.5 = 3.8 V.','U4 LED current 2.3 mA. Needs a transfer ratio above 0.85','for 5 A at 108 Vac. LTV-817C: 2 to 4 at 5 mA.'])
# ------------------------------------------------------------------ 1 root
s=new('root','Root','PlasmaBridge_AC120.kicad_sch','A3','PlasmaBridge AC120',('120 V ac to an isolated, adjustable 120 V dc for PlasmaBridge R5.','3 A continuous, 5 A peak. Connectors are on this page; every block has its own sheet.'),idx=1,root=True)
s.sheet(S['in'],36,12,30,16,[('L_IN','l',5,'input'),('N_IN','l',11,'input')])
s.sheet(S['br'],36,40,30,18,[('PWM_A','l',5,'input'),('PWM_B','l',8,'input'),('XF_P1','r',4,'output'),('LX2','r',7,'output'),('CT_A','r',12,'output'),('CT_B','r',15,'output')])
s.sheet(S['rx'],84,40,32,18,[('XF_P1','l',4,'input'),('LX2','l',7,'input'),('+120V_OUT','r',4,'output'),('SGND','r',9,'passive'),('RECT_N','r',15,'output')])
s.sheet(S['pc'],36,70,30,22,[('PWM_A','l',5,'output'),('PWM_B','l',8,'output'),('CT_A','r',4,'input'),('CT_B','r',7,'input'),('FB_A','r',12,'input'),('OV_A','r',16,'input'),('OV_K','r',19,'input')])
s.sheet(S['sc'],84,70,32,22,[('FB_A','l',12,'output'),('OV_A','l',16,'output'),('OV_K','l',19,'output'),('RECT_N','r',5,'input')])
i,b,x,p,c=(S[k].name for k in('in','br','rx','pc','sc'))
s.p('J1',18,20);s.w('J1.1',(25,yy(s,'J1',1)),(25,17),i+'.L_IN',c='ac');s.w('J1.3',(25,yy(s,'J1',3)),(25,23),i+'.N_IN',c='ac');s.w('J1.2',(29,yy(s,'J1',2)),c='gnd');s.down((29,yy(s,'J1',2)),'PE',1);s.flag((27,yy(s,'J1',2)))
s.w(b+'.XF_P1',x+'.XF_P1',c='hv');s.w(b+'.LX2',x+'.LX2',c='hv')
s.w(b+'.CT_A',(74,52),(74,74),p+'.CT_A',c='sense');s.w(b+'.CT_B',(71,55),(71,77),p+'.CT_B',c='sense')
s.w(b+'.PWM_A',(29,45),(29,75),p+'.PWM_A',c='ctl');s.w(b+'.PWM_B',(32,48),(32,78),p+'.PWM_B',c='ctl')
for n in('FB_A','OV_A','OV_K'): s.w(c+'.'+n,p+'.'+n,c='ctl')
s.w(x+'.RECT_N',(121,55),(121,75),c+'.RECT_N',c='sense')
s.p('J2',138,47,mir='y');a,bb=yy(s,'J2',1),yy(s,'J2',3);s.w(x+'.+120V_OUT',(126,44),(126,a),'J2.1',c='hv');s.w(x+'.SGND',(126,49),(126,bb),'J2.3',c='gnd');s.nc('J2.2')
s.p('J3',138,74,mir='y');s.w('J3.1',(130,yy(s,'J3',1)),c='rail');s.up((130,yy(s,'J3',1)),'+12V',1);s.w('J3.2',(125,yy(s,'J3',2)),c='rail');s.up((125,yy(s,'J3',2)),'+12V_SAFE',1);s.flag((127,yy(s,'J3',2)))
s.p('J4',138,86,mir='y');s.w('J4.1',(130,yy(s,'J4',1)),c='rail');s.up((130,yy(s,'J4',1)),'+12V',1);s.w('J4.2',(130,yy(s,'J4',2)),c='gnd');s.down((130,yy(s,'J4',2)),'SGND',1)
for k,t in enumerate(['J1   120 V ac: line, earth, neutral','J2   120 V dc: plus, no connection, return','J3   E-stop and thermal switch loop, closed to run','J4   12 V fan, runs whenever the mains is on']): s.note(84,14+2.6*k,t)
s.note(84,27,'Mains voltage is present on J1 and on everything left of the barrier.')
for k in range(4): s.p(f'H{k+1}',12+8*k,104)
s.p('TP7',52,104);s.w('TP7.1',(58,104),c='gnd');s.down((58,104),'SGND',1)
if __name__=='__main__':
    miss=set(parts.P)-{r for v in S.values() for r in v.placed};assert not miss,miss
    symlib.write_lib(OUT+'/AC120.kicad_sym')
    paths={S['root'].file:'/'+S['root'].uuid}
    for k,v in S.items():
        if k!='root': paths[v.file]='/'+S['root'].uuid+'/'+v.symuuid
    for v in S.values(): v.write(OUT,paths)
    open(OUT+'/sym-lib-table','w').write('(sym_lib_table\n  (version 7)\n  (lib (name "AC120")(type "KiCad")(uri "${KIPRJMOD}/AC120.kicad_sym")(options "")(descr "AC120 project symbols"))\n)\n')
    open(OUT+'/fp-lib-table','w').write('(fp_lib_table\n  (version 7)\n  (lib (name "AC120")(type "KiCad")(uri "${KIPRJMOD}/AC120.pretty")(options "")(descr "AC120 project land patterns"))\n)\n')
