"""PlasmaBridge AC120: parts and intended connectivity. The schematic and the Gerbers are checked against this file.
Type tuple: symbol, value, land pattern, LCSC code, manufacturer part, assembly ('J' JLCPCB, 'H' solder by hand)."""
def R(v,c,m,fp='R_0603_1608Metric'): return ('R',v,fp,c,m,'J')
def C(v,c,m,fp='C_0603_1608Metric'): return ('C',v,fp,c,m,'J')
R12='R_1206_3216Metric';R25='R_2512_6332Metric'
T={
'R4R7':R('4.7 R','C23164','0603WAF470KT5E'),'R2R2':R('2.2 R','C22939','0603WAF220KT5E'),'R10':R('10 R','C22859','0603WAF100JT5E'),'R47':R('47 R','C23182','0603WAF470JT5E'),
'R560':R('560 R','C23204','0603WAF5600T5E'),'R1k':R('1 kR','C21190','0603WAF1001T5E'),'R2k':R('2 kR','C22975','0603WAF2001T5E'),'R2k2':R('2.2 kR','C4190','0603WAF2201T5E'),'R3k6':R('3.6 kR','C22980','0603WAF3601T5E'),
'R4k7':R('4.7 kR','C23162','0603WAF4701T5E'),'R10k':R('10 kR','C25804','0603WAF1002T5E'),'R22k':R('22 kR','C31850','0603WAF2202T5E'),'R33k':R('33 kR','C4216','0603WAF3302T5E'),'R47k':R('47 kR','C25819','0603WAF4702T5E'),
'R100kP':R('100 kR / 2 W','C723723','RC2512JK-7W100KL',R25),'R510':R('510 R / 2 W','C2912629','HoCR2512-2W-510R-5%',R25),'RSH':R('20 mR / 2 W','C500720','GX2512-2W-20mR-1%',R25),
'C2n2':C('2.2 nF C0G','C28260','CL21C222JBFNNNE','C_0805_2012Metric'),'C100p':C('100 pF C0G','C14858','CL10C101JB8NNNC'),'C1n':C('1 nF','C1588','CL10B102KB8NNNC'),'C2n':C('2.2 nF','C1604','0603B222K500NT'),'C10n':C('10 nF','C57112','0603B103K500NT'),'C100n':C('100 nF / 50 V','C14663','CC0603KRX7R9BB104'),
'C1u':C('1 uF / 50 V','C28323','CL21B105KBFNNNE','C_0805_2012Metric'),'C10u':C('10 uF / 50 V','C13585','CL31A106KBHNNNE','C_1206_3216Metric'),'C22n':C('22 nF / 250 V','C282849','TCC1206X7R223K251FT','C_1206_3216Metric'),
'C100pH':C('100 pF / 2 kV','C7393967','TCC1206COG101J202FT','C_1206_3216Metric'),'C1nH':C('1 nF / 2 kV','C9196','1206B102K202NT','C_1206_3216Metric'),
'SIC':('D','HC3D05120E','TO-252-2_TabPin1','C22449567','HC3D05120E','J'),'UF':('D','US1M','D_SMA','C412437','US1M','J'),'D4148':('D','1N4148W','D_SOD-123','C81598','1N4148W','J'),'LED':('LED','Red','LED_0603_1608Metric','C2286','KT-0603R','J'),
'FET':('NMOS','FDB33N25TM','TO-263-2_G1_D2_S3','C241752','FDB33N25TM','J'),
'UCC':('UCC21520','UCC21520DWR','SOIC-16W_7.5x10.3mm_P1.27mm','C601651','UCC21520DWR','J'),'UC3846':('UC3846','UC3846DWTR','SOIC-16W_7.5x10.3mm_P1.27mm','C31633','UC3846DWTR','J'),
'INA':('INA180','INA180A1','SOT-23-5','C2058156','INA180A1QDBVRQ1','J'),'OPA':('LM358','LM358','SOIC-8_3.9x4.9mm_P1.27mm','C7950','LM358DR2G','J'),'REG':('REG3','78L05','SOT-89-3','C71136','78L05G-AB3-R','J'),
'TL431':('TL431','CJ431 0.5 %','SOT-23','C3113','CJ431','J'),'OPTO':('OPTO','LTV-817S-C','SMDIP-4_W9.53mm','C109227','LTV-817S-TA1-C','J'),
'CT':('CT','1:100 / 20 A','Transformer_CurrentSense_8.4x7.2mm','C2917171','FC-SCT5.0-1:100-20A','J'),
# through-hole parts, soldered by hand after assembly
'FUSE':('FUSE','T10A 250 V','Fuseholder_5x20_P22.5mm','C41371862','BLX-A-B holder + 5x20 T10AH250V fuse','H'),'NTC':('NTC','5 R / 7 A','NTC_Disc_D21.5mm_W6.1mm_P10.0mm','C122780','MF72 5D20','H'),
'MOV':('MOV','150 Vac / 14D241K','RV_Disc_D15.5mm_W5mm_P7.5mm','C137821','14D241K','H'),'CX':('C','470 nF X2','C_Rect_L18.0mm_W8.0mm_P15.00mm_FKS3_FKP3','C22371566','MKP62-275V/474KP15','H'),
'CY':('C','2.2 nF Y1','C_Disc_Y1_P10.00mm','C2766214','KJTF222M2GF0250A075E','H'),'BR':('BRIDGE','GBJ2510','Diode_Bridge_32.0x5.6x17.0mm_P10.0mm_P7.5mm','C698440','GBJ2510','H'),
'CB':('CP','470 uF / 250 V','CP_Radial_D25.0mm_P10.00mm_SnapIn','C3723915','250MXG470MEFCSN25X30','H'),'CO':('CP','100 uF / 200 V','CP_Radial_D12.5mm_P5.00mm','C410337','EKXJ201ELL101MK25S','H'),
'CF':('C','1 uF / 250 V','C_Rect_L18.0mm_W8.0mm_P15.00mm_FKS3_FKP3','C506830','MPE105J2E15NN22800','H'),'L':('L','220 uH / 5.5 A','L_Toroid_Vertical_L22.3mm_W11.5mm_P10.2mm','C22358492','XR068125TS221MVL8','H'),
'HLK':('HLK','HLK-5M12','Converter_ACDC_Hi-Link_HLK-5Mxx','C209908','HLK-5M12','H'),'POT':('POT','10 kR','Potentiometer_Bourns_3296W_Vertical','C118954','3296W-1-103','H'),
'J3P':('CONN3','KF7.62-3P','Barrier_KF7.62_1x03_P7.62mm','C707825','KF7.62-3P','H'),'XH2':('CONN2','XH-2','JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical','C158012','B2B-XH-A(LF)(SN)','H'),
'XFMR':('XFMR','6 : 8 planar','T1_PlanarStudio_E43_6T_8T','','PCB winding + TDK B66291G/B66291K N87','H'),
'TP':('TP','TP','TestPoint_Pad_D1.5mm','','',''),'HOLE':('HOLE','M3','MountingHole_3.2mm_M3','','',''),
}
P={};NET={}
def add(ref,t,**pins):
    assert ref not in P,ref
    P[ref]=t
    for p,n in pins.items():
        if n: NET.setdefault(n,[]).append(f"{ref}.{p[1:]}")
def two(ref,t,a,b): add(ref,t,p1=a,p2=b)
def dio(ref,t,a,k): add(ref,t,p1=k,p2=a)
def chain(refs,t,a,b,pre):
    n=[a]+[f'{pre}{i}' for i in range(1,len(refs))]+[b]
    for r,x,y in zip(refs,n,n[1:]): two(r,t,x,y)
def rr(p,a,b): return [f'{p}{i}' for i in range(a,b+1)]
S='SGND';G='PGND';V='+170V';VO='+120V_OUT'
# --- AC input, rectifier, bias
add('J1','J3P',p1='L_IN',p2='PE',p3='N_IN');two('F1','FUSE','L_IN','L_F');two('RV1','MOV','L_F','N_IN');two('C1','CX','L_F','N_IN');chain(['R1','R2'],'R100kP','L_F','N_IN','XD')
two('C2','CY','L_F','PE');two('C3','CY','PE','N_IN');two('RT1','NTC','L_F','L_R');add('BR1','BR',p4=V,p3='L_R',p2='N_IN',p1=G)
for i in(4,5,6): two(f'C{i}','CB',V,G)
two('R3','R100kP',V,'BUS_LED');dio('D1','LED','BUS_LED',G)
add('PS1','HLK',p1=V,p2=G,p3=G,p4='+12V_P');two('C7','C10u','+12V_P',G);two('C8','C100n','+12V_P',G)
add('PS2','HLK',p1=V,p2=G,p3=S,p4='+12V');two('C9','C10u','+12V',S);two('C10','C100n','+12V',S);two('C11','CY',G,S)
add('U6','REG',p1='+5V',p2=S,p3='+12V_SAFE');two('C12','C1u','+12V_SAFE',S);two('C13','C1u','+5V',S)
# --- bridge
two('C14','CF',V,G);two('C15','CF',V,G)
for i in range(16,20): two(f'C{i}','C22n',V,G)
def leg(u,qh,ql,a,b,lx,n,c0,r0,d):
    add(u,'UCC',p1=a,p2=b,p3='+12V_P',p4=G,p5=G,p6=f'DT{n}',p7=None,p8='+12V_P',p9=G,p10=f'OL{n}',p11='+12V_P',p12=None,p13=None,p14=lx,p15=f'OH{n}',p16=f'BST{n}')
    two(f'C{c0}','C1u','+12V_P',G);two(f'C{c0+1}','C1u','+12V_P',G);two(f'C{c0+2}','C1u',f'BST{n}',lx);two(f'R{r0}','R22k',f'DT{n}',G)
    two(f'R{r0+1}','R2R2',f'BR{n}','+12V_P');dio(d,'UF',f'BR{n}',f'BST{n}')
    two(f'R{r0+2}','R4R7',f'OH{n}',f'GH{n}');two(f'R{r0+3}','R10k',f'GH{n}',lx);two(f'R{r0+4}','R4R7',f'OL{n}',f'GL{n}');two(f'R{r0+5}','R10k',f'GL{n}',G)
    add(qh,'FET',p1=f'GH{n}',p2=V,p3=lx);add(ql,'FET',p1=f'GL{n}',p2=lx,p3=G)
leg('U1','Q1','Q2','PWM_A','PWM_B','LX1',1,20,4,'D2');leg('U2','Q3','Q4','PWM_B','PWM_A','LX2',2,23,10,'D3')
add('T2','CT',p8='LX1',p7='XF_P1',p1='CT_A',p3='CT_B',p2=None,p4=None,p5=None,p6=None)
# --- transformer, rectifier, output
add('T1','XFMR',p1='XF_P1',p2='LX2',p3='SEC_A',p4='SEC_B')
dio('D4','SIC','SEC_A','RECT_P');dio('D5','SIC','SEC_B','RECT_P');dio('D6','SIC','RECT_N','SEC_A');dio('D7','SIC','RECT_N','SEC_B')
two('C26','C100pH','RECT_P','SNUB');two('R16','R510','SNUB','RECT_N');two('R17','R510','SNUB','RECT_N')
dio('D8','UF','RECT_P','VCLAMP');[two(c,'C1nH','VCLAMP','RECT_N') for c in('C27','C47','C48')];two('R18','R100kP','VCLAMP','VCL_M');two('R57','R100kP','VCL_M',VO)
two('L1','L','RECT_P',VO);two('C28','CO',VO,S);two('C29','CO',VO,S);two('C30','CF',VO,S)
two('R19','R100kP',VO,'OUT_LED');two('R20','R100kP',VO,'OUT_LED');dio('D9','LED','OUT_LED',S)
two('R23','RSH',S,'RECT_N');add('J2','J3P',p1=VO,p2=None,p3=S)
# --- primary control
dio('D10','D4148','CT_A','CS_RAW');dio('D11','D4148','CT_B','CS_RAW');dio('D12','D4148',G,'CT_A');dio('D13','D4148',G,'CT_B')
two('R24','R10','CS_RAW',G);two('R25','R10','CS_RAW',G);two('R26','R1k','CS_RAW','CS_P');two('C31','C100p','CS_P',G);two('C32','C100p','CS_P',G)
add('U3','UC3846',p1='V_CTL',p2='VREF',p3=G,p4='CS_P',p5='VREF',p6=G,p7='COMP',p8='CT_OSC',p9='RT_OSC',p10=None,p11='AOUT',p12=G,p13='+12V_P',p14='BOUT',p15='+12V_P',p16='SHDN')
two('C33','C2n2','CT_OSC',G);two('R27','R4k7','RT_OSC',G);two('C34','C1u','VREF',G);two('C35','C1u','+12V_P',G);two('C36','C100n','+12V_P',G)
two('R28','R10','AOUT','PWM_A');two('R29','R10','BOUT','PWM_B');two('R30','R10k','PWM_A',G);two('R31','R10k','PWM_B',G)
add('U4','OPTO',p1='FB_A',p2=S,p3='V_CTL',p4='FB_C');two('R32','R1k','VREF','FB_C');two('R33','R1k','V_CTL',G);two('C37','C1n','V_CTL',G)
add('U5','OPTO',p1='OV_A',p2='OV_K',p3='SHDN',p4='VREF');two('R34','R1k','SHDN',G);two('C38','C10n','SHDN',G)
# --- secondary control
add('J3','XH2',p1='+12V',p2='+12V_SAFE');add('J4','XH2',p1='+12V',p2=S)
two('R35','R3k6','+12V_SAFE','REF2V5');add('U7','TL431',p1='REF2V5',p2='REF2V5',p3=S)
two('R36','R560','REF2V5','VSET_H');add('RV2','POT',p1='VSET_L',p2='VSET',p3='VSET_H');two('R37','R2k2','VSET_L',S);two('C39','C10u','VSET',S);dio('D14','D4148','VSET','+12V_SAFE')
chain(rr('R',38,40),'R33k',VO,'VFB','VA');two('R41','R2k','VFB',S);two('R42','R10k','VFB','CV_N');two('R43','R47k','CV_N','CV_Z');two('C40','C2n','CV_Z','CV_O')
two('R44','R2k','REF2V5','ISET_H');add('RV3','POT',p1=S,p2='ISET',p3='ISET_H');two('C41','C100n','ISET',S)
two('R45','R10',S,'SH_P');two('R46','R10','RECT_N','SH_N');two('C42','C10n','SH_P','SH_N');add('U8','INA',p1='IMON',p2=S,p3='SH_P',p4='SH_N',p5='+5V');two('C43','C100n','+5V',S)
two('R47','R4k7','IMON','CC_N');two('C44','C100n','CC_N','CC_O')
add('U9','OPA',p1='CV_O',p2='CV_N',p3='VSET',p4=S,p5='ISET',p6='CC_N',p7='CC_O',p8='+5V');two('C45','C100n','+5V',S)
dio('D15','D4148','DRV','CV_O');dio('D16','D4148','DRV','CC_O');two('R48','R3k6','+12V_SAFE','DRV');two('R49','R560','DRV','LED_1');dio('D17','D4148','LED_1','LED_2');dio('D18','D4148','LED_2','FB_A')
chain(rr('R',50,52),'R33k',VO,'OV_REF','OA');two('R53','R2k','OV_REF','OV_T');two('R54','R47','OV_T',S);two('C46','C1n','OV_REF',S);add('U10','TL431',p1='OV_REF',p2='OV_K',p3=S)      # CJ431 in SOT-23: 1 REF, 2 cathode, 3 anode. TI's TL431 has 1 and 2 the other way round
two('R55','R3k6','+12V_SAFE','OV_A');two('R56','R1k','OV_A','OV_K')
for i,n in enumerate(['+12V_P','PGND','VREF','CS_P','V_CTL','+12V','SGND','IMON','ISET','VSET','COMP'],1): add(f'TP{i}','TP',p1=n)
for i in range(1,5): add(f'H{i}','HOLE')
if __name__=='__main__':
    from collections import Counter
    c=Counter(P.values());print(len(P),'parts',len(NET),'nets');print({k:v for k,v in c.items()})
    j=[t for t in c if T[t][5]=='J'];print('JLCPCB lines',len(j),'parts',sum(c[t] for t in j),'| hand',sum(c[t] for t in c if T[t][5]=='H'))
    print('single-pin nets',[n for n,p in NET.items() if len(p)<2])
