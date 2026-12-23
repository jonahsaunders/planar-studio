"""PlasmaBridge R5: parts and intended connectivity. The schematic is checked against this file."""
# key: (symbol, value, footprint, LCSC, MPN, maker note)
FP='PB_R5:'
K={
'R0603':lambda v,c,m:('R',v,'R_0603_1608Metric',c,m),
}
def R(v,c,m,fp='R_0603_1608Metric'): return ('R',v,fp,c,m)
def C(v,c,m,fp): return ('C',v,fp,c,m)
T={ # part types
'R4R7':R('4.7 R','C23164','0603WAF470KT5E'),'R2R2':R('2.2 R','C22939','0603WAF220KT5E'),'R10':R('10 R','C22859','0603WAF100JT5E'),
'R120':R('120 R','C22787','0603WAF1200T5E'),'R1k':R('1 kR','C21190','0603WAF1001T5E'),'R3k6':R('3.6 kR','C22980','0603WAF3601T5E'),'R4k7':R('4.7 kR','C23162','0603WAF4701T5E'),
'R10k':R('10 kR','C25804','0603WAF1002T5E'),'R33k':R('33 kR','C4216','0603WAF3302T5E'),'R22k':R('22 kR','C31850','0603WAF2202T5E'),'R27':R('27 R','C25190','0603WAF270JT5E'),'R5k1':R('5.1 kR','C23186','0603WAF5101T5E'),'R100k':R('100 kR','C25803','0603WAF1003T5E'),'R68k':R('68 kR','C23231','0603WAF6802T5E'),
'R100kHV':R('100 kR / 2 W','C723723','RC2512JK-7W100KL','R_2512_6332Metric'),'R510':R('510 R / 2 W','C2912629','HoCR2512-2W-510R-5%','R_2512_6332Metric'),
'R1kHV':R('1 kR / 1 W','C310400','RC-12K102JT','R_2512_6332Metric'),'R10M':R('10 MR','C326960','RV1206FR-0710ML','R_1206_3216Metric'),
'RSH':R('50 mR / 2 W','C160588','RLP25FEER050','R_2512_6332Metric'),
'C100p':C('100 pF C0G','C14858','CL10C101JB8NNNC','C_0603_1608Metric'),'C1n':C('1 nF C0G','C77026','GRM1885C1H102JA01D','C_0603_1608Metric'),'C2n':C('2 nF','C1601','0603B202K500NT','C_0603_1608Metric'),
'C10n':C('10 nF','C57112','0603B103K500NT','C_0603_1608Metric'),'C100n':C('100 nF / 50 V','C14663','CC0603KRX7R9BB104','C_0603_1608Metric'),'C1u':C('1 uF / 50 V','C28323','CL21B105KBFNNNE','C_0805_2012Metric'),
'C10u':C('10 uF / 50 V','C13585','CL31A106KBHNNNE','C_1206_3216Metric'),'C22n':C('22 nF / 250 V','C282849','TCC1206X7R223K251FT','C_1206_3216Metric'),
'C4n7':C('4.7 nF / 2 kV','C427530','202S41W472KV4E','C_1210_3225Metric'),'C10nHV':C('10 nF / 2 kV','C106145','C1812X103K202T','C_1812_4532Metric'),'C33p':C('33 pF C0G','C1663','CL10C330JB8NNNC','C_0603_1608Metric'),
'C1uF':C('1 uF / 250 V film','C506830','MPE105J2E15NN22800','C_Rect_L18.0mm_W8.0mm_P15.00mm_FKS3_FKP3'),'C100u':('CP','100 uF / 200 V','CP_Radial_D12.5mm_P5.00mm','C410337','EKXJ201ELL101MK25S'),
'SIC':('D','HC3D05120E','TO-252-2_TabPin1','C22449567','HC3D05120E'),'UF':('D','STTH112A','D_SMA','C131297','STTH112A'),'BOOT':('D','ES1J','D_SMA','C412438','ES1J'),
'S5M':('D','S5MC','D_SMC','C123929','S5MC'),'SS14':('D','SS14','D_SMA','C511349','SS14-E3/5AT'),'D4148':('D','1N4148W','D_SOD-123','C81598','1N4148W'),
'BAV99':('BAV99','BAV99','SOT-23','C7420336','BAV99'),'LED':('LED','Red','LED_0603_1608Metric','C2286','KT-0603R'),
'FET':('NMOS8','BSC320N20NS3G','Infineon_PG-TDSON-8_6.15x5.15mm','C501501','BSC320N20NS3G'),'NFET':('NMOS3','AO3400A','SOT-23','C20917','AO3400A'),'NPN':('NPN','MMBT3904','SOT-23','C20526','MMBT3904'),
'UF5':('D','STTH512B','TO-252-2_NC_A_TabK','C2969785','STTH512B-TR'),'L':('L','220 uH / 5.5 A','L_Toroid_Vertical_L22.3mm_W11.5mm_P10.2mm','C22358492','XR068125TS221MVL8'),
'FUSE':('FUSE','7 A / 0451007.MRL','Fuse_Littelfuse-NANO2-451_453','C99548','0451007.MRL'),'NTC':('NTC','5 R / 6 A','NTC_Disc_D16.0mm_W6.0mm_P7.5mm','C2839620','5D-15'),
'PS1':('PS1','URB1D12LD-20WR3','DCDC_50.8x25.4mm_LD','C19724293','URB1D12LD-20WR3'),'PS2':('PS2','B1212S-1WR3','DCDC_SIP4_11.6x6.0mm','C3031174','B1212S-1WR3'),'PS3':('PS3','K7805-500R3','DCDC_SIP3_11.6x8.5mm','C19188491','K7805-500R3'),
'UCC':('UCC21520','UCC21520DWR','SOIC-16W_7.5x10.3mm_P1.27mm','C601651','UCC21520DWR'),'UC3846':('UC3846','UC3846DWTR','SOIC-16W_7.5x10.3mm_P1.27mm','C31633','UC3846DWTR'),
'INA':('INA180','INA180A1','SOT-23-5','C2058156','INA180A1QDBVRQ1'),'LMV':('LMV321','LMV321','SOT-23-5','C7972','LMV321IDBVR'),'LM75':('LM75','LM75BD','SOIC-8_3.9x4.9mm_P1.27mm','C725792','LM75BD(UMW)'),
'ADM':('ADM2582E','ADM2582E','SOIC-20W_7.5x12.8mm_P1.27mm','C39494','ADM2582EBRWZ-REEL7'),'RP2040':('RP2040','RP2040','QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm','C2040','RP2040'),'FLASH':('W25Q16','W25Q16JVSSIQ','SOIC-8_5.3x5.3mm_P1.27mm','C131025','W25Q16JVSSIQ'),
'XTAL':('XTAL4','12 MHz / 20 pF','Crystal_SMD_3225-4Pin_3.2x2.5mm','C9002','X322512MSB4SI'),'USBC':('USBC','USB-C 2.0','USB_C_Receptacle_HRO_TYPE-C-31-M-12','C165948','TYPE-C-31-M-12'),'ESD':('USBLC6','USBLC6-2SC6','SOT-23-6','C7519','USBLC6-2SC6'),
'LDO':('LDO5','TLV75733P','SOT-23-5','C485517','TLV75733PDBVR'),'SW':('SW','TS-1187A','SW_Push_1P1T_XKB_TS-1187A','C318884','TS-1187A-B-A-B'),
'CT':('CT','1:100 / 20 A','Transformer_CurrentSense_8.4x7.2mm','C2917171','FC-SCT5.0-1:100-20A'),'RLY':('RELAY2A','HF115F-012-2HS4','Relay_DPST_Hongfa_HF115F-2H','C250653','HF115F-012-2HS4'),
'XFMR':('XFMR','6 : 32 planar','T1_PlanarStudio_E43_6T_32T','','PCB winding + TDK B66291G/B66291K N87 or N97'),
'JPWR':('CONN2','120 V in','TerminalBlock_P5.08mm_1x02','C474952','KF128-5.08-2P-AA'),'J2':('CONN2','XH-2','JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical','C158012','B2B-XH-A(LF)(SN)'),'J6':('CONN6','XH-6','JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical','C144397','B6B-XH-A(LF)(SN)'),
'LUG':('LUG','M4 ring lug','Lug_M4','',''),'TP':('TP','TP','TestPoint_Pad_D1.5mm','',''),'HOLE':('HOLE','M3','MountingHole_3.2mm_M3','',''),
}
P={}      # ref -> type
NET={}    # net -> [ref.pin]
def add(ref,t,**pins):
    assert ref not in P,ref
    P[ref]=t
    for p,n in pins.items():
        if n: NET.setdefault(n,[]).append(f"{ref}.{p[1:]}")
def two(ref,t,a,b): add(ref,t,p1=a,p2=b)      # passives: 1,2 ; diodes: 1=K 2=A
def dio(ref,t,a,k): add(ref,t,p1=k,p2=a)
def chain(refs,t,a,b,pre):
    n=[a]+[f'{pre}{i}' for i in range(1,len(refs))]+[b]
    for r,x,y in zip(refs,n,n[1:]): two(r,t,x,y)
def rr(p,a,b): return [f'{p}{i}' for i in range(a,b+1)]
S='SGND';G='PGND'
# --- input and bias
add('J1','JPWR',p1='IN_P',p2=G);two('F1','FUSE','IN_P','VFUSE');dio('D1','S5M',G,'VFUSE');two('RT1','NTC','VFUSE','+120V')
two('C1','C100u','+120V',G);two('C2','C100u','+120V',G)
add('PS1','PS1',p1='+120V',p2=G,p3=None,p4=None,p5=S,p6='+12V');two('C3','C10u','+12V',S);two('C4','C10u','+12V',S)
add('PS2','PS2',p1=S,p2='+12V',p3=G,p4='+12V_DRV');two('C5','C10u','+12V',S);two('C6','C10u','+12V_DRV',G)
add('PS3','PS3',p1='+12V',p2=S,p3='+5V');two('C7','C10u','+12V',S);two('C8','C10u','+5V',S);two('C9','C4n7',G,S)
# --- bridge
two('C10','C1uF','+120V',G);two('C11','C1uF','+120V',G)
for i in range(12,16): two(f'C{i}','C22n','+120V',G)
def leg(u,qh,ql,a,b,lx,n,c0,r0,d):
    add(u,'UCC',p1=a,p2=b,p3='+12V_SAFE',p4=S,p5='GATE_DIS',p6=f'DT{n}',p7=None,p8='+12V_SAFE',p9=G,p10=f'OL{n}',p11='+12V_DRV',p12=None,p13=None,p14=lx,p15=f'OH{n}',p16=f'BST{n}')
    two(f'C{c0}','C1u','+12V_SAFE',S);two(f'C{c0+1}','C100n','+12V_SAFE',S);two(f'R{r0}','R10k',f'DT{n}',S)
    two(f'C{c0+2}','C1u','+12V_DRV',G);two(f'C{c0+3}','C100n','+12V_DRV',G);two(f'C{c0+4}','C1u',f'BST{n}',lx);two(f'C{c0+5}','C100n',f'BST{n}',lx)
    two(f'R{r0+1}','R2R2',f'BR{n}','+12V_DRV');dio(d,'BOOT',f'BR{n}',f'BST{n}')
    two(f'R{r0+2}','R4R7',f'OH{n}',f'GH{n}');two(f'R{r0+3}','R10k',f'GH{n}',lx);two(f'R{r0+4}','R4R7',f'OL{n}',f'GL{n}');two(f'R{r0+5}','R10k',f'GL{n}',G)
    add(qh,'FET',p1=lx,p2=lx,p3=lx,p4=f'GH{n}',p5='+120V');add(ql,'FET',p1=G,p2=G,p3=G,p4=f'GL{n}',p5=lx)
leg('U1','Q1','Q2','PWM_A','PWM_B','LX1',1,16,1,'D2');leg('U2','Q3','Q4','PWM_B','PWM_A','LX2',2,22,7,'D3')
add('T2','CT',p8='LX1',p7='XF_P1',p1='CT_A',p3='CT_B',p2=None,p4=None,p5=None,p6=None)
# --- transformer, rectifier, chokes
add('T1','XFMR',p1='XF_P1',p2='LX2',p3='SEC_A',p4='SEC_B')
dio('D4','SIC','SEC_A','M1');dio('D5','SIC','M1','RECT_P');dio('D6','SIC','SEC_B','M2');dio('D7','SIC','M2','RECT_P')
dio('D8','SIC','RECT_N','M3');dio('D9','SIC','M3','SEC_A');dio('D10','SIC','RECT_N','M4');dio('D11','SIC','M4','SEC_B')
dio('D12','UF','RECT_P','M5');dio('D13','UF','M5','VCLAMP')
two('C28','C4n7','VCLAMP','CLM');two('C29','C4n7','CLM','RECT_N')      # two in series: 715 V each
chain(rr('R',13,17),'R100kHV','VCLAMP','VX','VC')
chain(rr('L',1,3),'L','RECT_P','VX','LP');chain(rr('L',4,6),'L','RECT_N',S,'LN')
two('C32','C10nHV','VX','XR0')
chain(rr('R',18,20),'R510','XR0','OUT_RTN','XR');two('C33','C4n7','VX','CXM');two('C34','C4n7','CXM','OUT_RTN')
chain(rr('R',21,25),'R100kHV','VX','VX_SENSE','VB');two('R26','R1k','VX_SENSE',S);two('C36','C10n','VX_SENSE',S)
# --- strike ladder, output string
add('K1','RLY',p11='SEC_B',p14='KA',p21='SEC_A',p24='KB',pA1='+12V_SAFE',pA2='K_DRV')
two('C37','C10nHV','KA','LI');two('R27','R510','LI','U0')
two('C39','C10nHV','KB','KR');two('R28','R510','KR','OUT_RTN')
d=14;c=41;prev='OUT_RTN'
for i in range(6):
    top=f'S{i+1}'
    dio(f'D{d}','UF',prev,f'LA{i}');dio(f'D{d+1}','UF',f'LA{i}',f'U{i}');dio(f'D{d+2}','UF',f'U{i}',f'LB{i}');dio(f'D{d+3}','UF',f'LB{i}',top);d+=4
    two(f'C{c}','C10nHV',prev,top);c+=1
    if i<5: two(f'C{c}','C10nHV',f'U{i}',f'U{i+1}');c+=1
    prev=top
chain(rr('R',29,38),'R1kHV','S6','HV_OUT','RO')      # C41..C51, D14..D37
nodes=['VX']+[f'Y{i}' for i in range(1,8)]+['HV_OUT']      # eight ultrafast diodes in series, 30 MR across each
for i in range(8):
    dio(f'D{46+i}','UF5',nodes[i],nodes[i+1]);chain(rr('R',39+3*i,41+3*i),'R10M',nodes[i],nodes[i+1],f'B{i+1}_')
chain(rr('R',63,86),'R10M','HV_OUT','HV_SENSE','HD');two('R87','R68k','HV_SENSE',S);two('C52','C10n','HV_SENSE',S)
two('R88','RSH','OUT_RTN',S);add('J2','LUG',p1='HV_OUT');add('J3','LUG',p1='OUT_RTN')
# --- current control
add('D38','BAV99',p1=S,p2='CS_RAW',p3='CT_A');add('D39','BAV99',p1=S,p2='CS_RAW',p3='CT_B')
two('R89','R10','CS_RAW',S);two('R90','R10','CS_RAW',S);two('R91','R1k','CS_RAW','CS_P');two('C53','C100p','CS_P',S);two('C74','C100p','CS_P',S)
add('U3','UC3846',p1='CL_SS',p2='VREF',p3=S,p4='CS_P',p5='ISET_F',p6='FB_N',p7='COMP',p8='CT_OSC',p9='RT_OSC',p10=None,p11='AOUT',p12=S,p13='+12V',p14='BOUT',p15='+12V',p16='SHDN')
two('C54','C1n','CT_OSC',S);two('R92','R10k','RT_OSC',S);two('C55','C1u','VREF',S);two('C56','C1u','+12V',S);two('C57','C100n','+12V',S)
add('Q5','NPN',p1='CT_OSC',p2='RAMP',p3='VREF');two('R93','R4k7','RAMP','CS_P')
two('R94','R10k','IMON','FB_N');two('R95','R1k','FB_N','FB_C');two('C58','C2n','FB_C','COMP')
two('R96','R10k','ISET_PWM','ISET_1');two('C59','C100n','ISET_1',S);two('R97','R10k','ISET_1','ISET_F');two('C60','C100n','ISET_F',S)
two('R98','R100k','ISET_PWM',S);two('R99','R22k','VREF','CL_SS');add('U4','LMV',p1='ISET_F',p2=S,p3='LIM_N',p4='LIM_O',p5='+5V');two('R100','R10k','LIM_N',S);two('R101','R3k6','LIM_N','LIM_O');two('C61','C100n','+5V',S)
two('R102','R10k','LIM_O','CL_SS');two('C62','C100n','CL_SS',S)
two('R103','R10k','SHDN','VREF');add('Q6','NFET',p1='RUN',p2=S,p3='SHDN');two('R104','R10k','RUN',S)
two('R105','R10','AOUT','PWM_A');two('R106','R10','BOUT','PWM_B');two('R107','R10k','PWM_A',S);two('R108','R10k','PWM_B',S)
two('R109','R10','OUT_RTN','SH_P');two('R110','R10',S,'SH_N');two('C63','C10n','SH_P','SH_N');add('U5','INA',p1='IMON',p2=S,p3='SH_P',p4='SH_N',p5='+3V3');two('C64','C100n','+3V3',S)
# --- supervisor
gp={2:'TX',3:'RX',7:'LED_A',8:'LED_B',9:'LED_C',11:'SDA',12:'SCL',15:'K_EN',29:'RUN',30:'GATE_EN',31:'ESTOP_OK',32:'ISET_PWM',35:'FAN_PWM',36:'USB_ON',37:'ENABLE',38:'IMON',39:'VX_SENSE',40:'HV_SENSE',
 19:S,20:'XIN',21:'XOUT',23:'+1V1',50:'+1V1',45:'+1V1',24:'SWCLK',25:'SWDIO',26:'RST_N',43:'ADC_AVDD',44:'+3V3',48:'+3V3',46:'USB_DM',47:'USB_DP',51:'SD3',52:'SCLK',53:'SD0',54:'SD2',55:'SD1',56:'SS_N',57:S}
for k in(1,10,22,33,42,49): gp[k]='+3V3'
add('U6','RP2040',**{f'p{k}':gp.get(k) for k in range(1,58)})
add('U11','FLASH',p1='SS_N',p2='SD1',p3='SD2',p4=S,p5='SD0',p6='SCLK',p7='SD3',p8='+3V3')
add('Y1','XTAL',p1='XIN',p2=S,p3='XTO',p4=S);two('R135','R1k','XTO','XOUT');two('C88','C33p','XIN',S);two('C89','C33p','XTO',S)
for i in range(75,81): two(f'C{i}','C100n','+3V3',S)            # one per IOVDD pin
two('C81','C100n','+1V1',S);two('C82','C100n','+1V1',S);two('C83','C1u','+1V1',S);two('C84','C1u','+3V3',S);two('C85','C100n','+3V3',S)
two('R137','R10','+3V3','ADC_AVDD');two('C86','C100n','ADC_AVDD',S);two('C87','C1u','ADC_AVDD',S);two('C91','C100n','+3V3',S)
two('R136','R10k','+3V3','SS_N');two('R134','R1k','SS_N','BOOT');two('SW1','SW','BOOT',S);two('R133','R10k','+3V3','RST_N');two('SW2','SW','RST_N',S);two('C90','C100n','RST_N',S)
usb={'A1':S,'A12':S,'B1':S,'B12':S,'A4':'VBUS','A9':'VBUS','B4':'VBUS','B9':'VBUS','A5':'CC1','B5':'CC2','A6':'UD_P','B6':'UD_P','A7':'UD_N','B7':'UD_N','A8':None,'B8':None,'SH':S}
add('J8','USBC',**{f'p{k}':v for k,v in usb.items()});two('R131','R5k1','CC1',S);two('R132','R5k1','CC2',S)
add('U10','ESD',p1='UD_P',p2=S,p3='UD_N',p4='UD_N',p5='VBUS',p6='UD_P');two('R129','R27','UD_P','USB_DP');two('R130','R27','UD_N','USB_DM')
two('R138','R10k','VBUS','USB_ON');two('R139','R10k','USB_ON',S);dio('D54','SS14','VBUS','VSYS');dio('D40','SS14','+5V','VSYS')
add('U9','LDO',p1='VSYS',p2=S,p3='VSYS',p4=None,p5='+3V3');two('C65','C10u','VSYS',S);two('C66','C10u','+3V3',S)
add('Q7','NFET',p1='GATE_EN',p2=S,p3='GATE_DIS');two('R111','R10k','+5V','GATE_DIS');two('R112','R10k','GATE_EN',S)
add('Q8','NFET',p1='K_EN',p2=S,p3='K_DRV');two('R113','R10k','K_EN',S);dio('D41','D4148','K_DRV','+12V_SAFE')
add('Q9','NFET',p1='FAN_PWM',p2=S,p3='FAN_N');two('R114','R10k','FAN_PWM',S);dio('D42','D4148','FAN_N','+12V');add('J6','J2',p1='+12V',p2='FAN_N')
add('J4','J2',p1='+12V',p2='+12V_SAFE');two('R115','R33k','+12V_SAFE','ESTOP_OK');two('R116','R10k','ESTOP_OK',S)
two('R117','R1k','+3V3','EN_SRC');add('J5','J2',p1='EN_SRC',p2='EN_IN');two('R118','R1k','EN_IN','ENABLE');two('R119','R10k','ENABLE',S);two('C67','C100n','ENABLE',S)
for i,l in enumerate('ABC'):
    two(f'R{120+i}','R1k',f'LED_{l}',f'LD{l}');dio(f'D{43+i}','LED',f'LD{l}',S)
add('U8','LM75',p1='SDA',p2='SCL',p3=None,p4=S,p5=S,p6=S,p7=S,p8='+3V3');two('R123','R4k7','+3V3','SDA');two('R124','R4k7','+3V3','SCL');two('C68','C100n','+3V3',S)
add('U7','ADM',p1=S,p2='+5V',p3=S,p4='RXD_5V',p5=S,p6='+5V',p7='TXD_N',p8='+5V',p9=S,p10=S,p11='GND_ISO',p12='+5V_ISO',p13='RS_Y',p14='GND_ISO',p15='RS_Z',p16='GND_ISO',p17='RS_B',p18='RS_A',p19='+5V_ISO',p20='GND_ISO')
two('C69','C10u','+5V',S);two('C70','C100n','+5V',S);two('C71','C10u','+5V_ISO','GND_ISO');two('C72','C100n','+5V_ISO','GND_ISO');two('C73','C10n','+5V_ISO','GND_ISO')
add('Q10','NFET',p1='TX',p2=S,p3='TXD_N');two('R125','R1k','+5V','TXD_N');two('R126','R4k7','RX','RXD_5V');two('R127','R10k','RX',S);two('R128','R120','RS_B','RS_A')
add('J7','J6',p1='RS_Y',p2='RS_Z',p3='RS_A',p4='RS_B',p5='GND_ISO',p6='GND_ISO')
for i,n in enumerate(['+12V','+5V','+3V3','SGND','PWM_A','PWM_B','CS_P','COMP','IMON','ISET_F','SWCLK','SWDIO'],1): add(f'TP{i}','TP',p1=n)
for i in range(1,7): add(f'H{i}','HOLE')
if __name__=='__main__':
    from collections import Counter
    c=Counter(P.values());print(len(P),'parts',len(NET),'nets');print({k:v for k,v in c.items()})
    print('single-pin nets',[n for n,p in NET.items() if len(p)<2])
