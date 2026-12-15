"""Physical net and placement definition for the PA300 interlock experiment."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT/'hardware'

parts = {}
S3 = 'Package_TO_SOT_SMD:SOT-23'
S5 = 'Package_TO_SOT_SMD:SOT-23-5'
D14 = 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'
def add(ref,value,fp,pins,x,y,angle=0,mpn='',names=''):
    assert ref not in parts
    ns=pins.split()
    pin_names=names.split() or [str(i+1) for i in range(len(ns))]
    assert len(pin_names)==len(ns),ref
    parts[ref] = dict(value=value,fp=fp,nets=ns,labels=pin_names,x=x,y=y,angle=angle,mpn=mpn or value)

def res(i,value,pins,x,y,a=0,package='0805'):
    fp = {'0805':'R_0805_2012Metric','1206':'R_1206_3216Metric'}[package]
    mpn = {'43k':'TNPW120643K0BEEA','2k':'TNPW08052K00BEEA','680':'RC0805FR-07680RL',
           '100':'CRCW0805100RFKEAHP','10k':'RC0805FR-0710KL','330':'RC1206FR-07330RL',
           '4R7':'RC0805FR-074R7L'}[value]
    add('R'+str(i),value,'Resistor_SMD:'+fp,pins,x,y,a,mpn)

def cap(i,pins,x,y,a=0,value='100n'):
    mpn={'100n':'C0805C104K5RACTU','1u':'GRM21BR71C105KA01L','22p':'C0805C220J5GACTU'}[value]
    add('C'+str(i),value,'Capacitor_SMD:C_0805_2012Metric',pins,x,y,a,mpn)

def wire(i,net,x,y):
    add('J'+str(i),net,'Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.1mm',net,x,y,mpn='Harness land')

# Two independent sense taps. Each string drops about 54 V per resistor.
for i,(side,y) in enumerate([('A',23),('B',64)]):
    wire(i+1,'HV_'+side,7,y)
    line=['HV_'+side]+[side+str(n) for n in range(1,6)]+['SENSE_'+side]
    for j in range(6):
        res(1+i*7+j,'43k',' '.join(line[j:j+2]),13+j*7,y,package='1206')
    res(7+i*7,'2k','SENSE_'+side+' S_RET',51.6,y+2,-90)
    cap(1+i,'SENSE_'+side+' S_RET',54,y+2,-90,'22p')
    add('U'+str(1+i),'TLV3201AIDBVR',S5,f'UNDER_{side} S_RET REF_{side} SENSE_{side} S_5V',
        59,y+.95,180,names='OUT GND IN+ IN- VCC')
    cap(3+i,'S_5V S_RET',57,y+4)
    add('U'+str(3+i),'REF3125AIDBZR',S3,f'S_5V REF_{side} S_RET',61,y-6,names='IN OUT GND')
    cap(5+i,'S_5V S_RET',61,y-9)
    cap(7+i,'REF_'+side+' S_RET',65,y-5,-90,'1u')
    res(15+i,'10k','UNDER_'+side+' S_RET',65,y+1,90)

# Isolated secondary supply and cable continuity pair.
wire(3,'S_RET',55,44)
wire(4,'S_5V',63,37)
wire(5,'S_RET',63,44)
cap(9,'S_5V S_RET',67,37,0,'1u')
res(17,'330','S_5V S_RET',56,37,0,'1206')
add('U5','TPS3809I50DBVR',S3,'S_RET S_GOOD S_5V',74,35,names='GND RESET_N VDD')
cap(10,'S_5V S_RET',77.5,35,-90)
wire(6,'PILOT_SEND',67,77)
wire(7,'PILOT_IN',74,77)
res(18,'100','S_5V PILOT_SEND',68,72)
res(19,'680','PILOT_IN S_RET',74,71)
cap(11,'PILOT_IN S_RET',77.5,68,90,'22p')
add('U6','SN74LVC1G17DBVR',S5,'- PILOT_IN S_RET LOOP_OK S_5V',74,62,names='NC A GND Y VCC')
cap(12,'S_5V S_RET',75,58)
add('U7','ISO7840FDWWR','Guard:ISO7840_DWW16',
    'S_5V S_RET UNDER_A UNDER_B S_GOOD LOOP_OK - S_RET P_RET P_5V P_LOOP P_GOOD P_B P_A P_RET P_5V',
    94,45,names='VCC1 GND1 INA INB INC IND NC GND1 GND2 EN2 OUTD OUTC OUTB OUTA GND2 VCC2')
cap(13,'S_5V S_RET',82,41,-90)
cap(14,'P_5V P_RET',106,41,-90)

# Primary-side logic. Both outputs are logic requests, never power switches.
for i,name in enumerate(['P_A','P_B','P_GOOD','P_LOOP']):
    res(20+i,'10k',name+' P_RET',109,43+i*3)
add('U8','SN74HC21DR',D14,'P_A P_B - P_GOOD P_LOOP SENSE_OK P_RET READY SENSE_OK P_RAIL - EXT_OK STOP_OK P_5V',
    117,45,names='1A 1B NC 1C 1D 1Y GND 2Y 2A 2B NC 2C 2D VCC')
cap(15,'P_5V P_RET',120,38)
add('U9','SN74AHC74DR',D14,'READY P_5V ARM P_5V EN_LATCH - P_RET - SRC_LATCH P_5V ARM P_5V READY P_5V',
    137,45,names='CLR1_N D1 CLK1 PRE1_N Q1 Q1_N GND Q2_N Q2 PRE2_N CLK2 D2 CLR2_N VCC')
cap(16,'P_5V P_RET',140,38)
for i,(y,latch,out) in enumerate([(28,'EN_LATCH','PERMIT'),(61,'SRC_LATCH','SOURCE_OK')]):
    add('U'+str(10+i),'SN74LVC1G08DBVR',S5,f'{latch} READY P_RET BUF{i} P_5V',
        151,y,names='A B GND Y VCC')
    cap(17+i,'P_5V P_RET',152,y-4)
    res(24+i,'4R7',f'BUF{i} {out}',156,y)
    res(26+i,'10k',out+' P_RET',161,y+1,90)
    wire(8+2*i,out,170,y)
    wire(9+2*i,'P_RET',170,y+6)
add('U12','TPS3809I50DBVR',S3,'P_RET P_RAIL P_5V',120,26,names='GND RESET_N VDD')
cap(19,'P_5V P_RET',124,26,90)
add('U13','SN74LVC1G17DBVR',S5,'- ARM_IN P_RET ARM P_5V',137,63,names='NC A GND Y VCC')
cap(20,'P_5V P_RET',138,59)
wire(12,'P_5V',109,13)
wire(13,'P_RET',116,13)
cap(21,'P_5V P_RET',114,19,0,'1u')
for i,(x,name) in enumerate([(124,'STOP_OK'),(132,'EXT_OK'),(140,'ARM_IN')]):
    wire(14+i,name,x,77)
    res(28+i,'10k',name+' P_RET',x,71)
wire(17,'P_RET',148,77)
res(31,'10k','READY P_RET',129,50)
res(32,'10k','S_GOOD S_RET',78,48)
res(33,'10k','LOOP_OK S_RET',78,53)
