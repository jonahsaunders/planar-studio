from uuid import uuid5,NAMESPACE_URL
def uid(name):return str(uuid5(NAMESPACE_URL,'planar-studio/haptic-dial-planar/'+name))
boards={'Stator':{'TP'+str(i+1):('PHASE_'+s,'Dial:Phase',['/WINDING'],'') for i,s in enumerate('ABC')}}

# Controller placement in KiCad coordinates relative to the spindle. CCW degrees.
pos={};pinmap={};models={}
def component(ref,value,fp,code,x,y,a,names,nets,model,numbers=None):
    names=names.split();nets=nets.split()
    assert len(names)==len(nets),ref
    numbers=numbers or list(map(str,range(1,len(nets)+1)))
    pinmap[ref]=dict(zip(numbers,names))
    boards['Stator'][ref]=(value,fp,['/'+n if n!='-' else '' for n in nets],code)
    pos[ref]=(x,y,a)
    if model:models[ref]=model
sot='Package_TO_SOT_SMD:SOT-23-'
component('U1','STM32G431CBT6','Package_QFP:LQFP-48_7x7mm_P0.5mm','C529355',-14,54.5,0,
 'VBAT PC13 PC14 PC15 PF0 PF1 PG10/NRST PA0 PA1 PA2 PA3 PA4 '
 'PA5 PA6 PA7 PB0 PB1 PB2 VSSA VREF+ VDDA PB10 VSS VDD '
 'PB11 PB12 PB13 PB14 PB15 PA8 PA9 PA10 PA11 PA12 VSS VDD '
 'PA13 PA14 PA15 PB3 PB4 PB5 PB6 PB7 PB8/BOOT0 PB9 VSS VDD',
 'V33 - - - - - NRST ENC0P ENC0N TX RX ENC1P '
 'ENC1N - - - - - GND V33 V33 - GND V33 '
 'FAULT RUN - - - PWM_U PWM_V PWM_W - - GND V33 '
 'SWDIO SWCLK - - - - - - BOOT0 - GND V33','STM32G431')
component('U2','STSPIN233','Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.75x1.75mm','C2653468',0,51.5,180,
 'INU ENU OUTU SENSEU VS GND OUTV SENSEV SENSEW OUTW INW ENW EN/FAULT STBY/RST INV ENV EP',
 'PWM_U V33 PH_U GND VM GND PH_V GND GND PH_W PWM_W V33 FAULT RUN PWM_V V33 GND','STSPIN233')
component('U3','CH340N','Package_SO:SOIC-8_3.9x4.9mm_P1.27mm','C2977777',21.27,49,90,
 'UD+ UD- GND RTS VCC TXD RXD V3','DP DM GND - V33 RX TX V33','CH340N')
component('U4','TPS22918DBVR',sot+'6','C131941',32,53,0,
 'VIN GND ON CT QOD VOUT','FUSED GND FUSED CT VM VM','SOT236')
component('U5','AP2112K-3.3TRG1',sot+'5','C51118',-30,54.5,0,
 'VIN GND EN NC VOUT','VM GND VM - V33','SOT235')
component('D1','USBLC6-2SC6',sot+'6','C7519',20,55.25,90,
 'IO1 GND IO2 IO2 VBUS IO1','DP GND DM DM VBUS DP','SOT236')
component('F1','ASMD1206-050','Fuse:Fuse_1206_3216Metric','C135338',29.4625,60,0,'1 2','VBUS FUSED','PTC1206')
component('J1','TYPE-C-31-M-12','Dial:USB_C_Receptacle_HRO_TYPE-C-31-M-12','C165948',20,64,0,
 'GND VBUS CC1 DP DM SBU1 VBUS GND GND VBUS CC2 DP DM SBU2 VBUS GND SHIELD',
 'GND VBUS CC1 DP DM - VBUS GND GND VBUS CC2 DP DM - VBUS GND GND','USB_C',
 [s+str(i) for s in 'AB' for i in (1,4,5,6,7,8,9,12)]+['SH'])
header='Connector_PinHeader_2.54mm:PinHeader_1x0'
component('J3','SWD',header+'5_P2.54mm_Vertical','',-43,50,0,
 'VTREF SWDIO SWCLK NRST GND','V33 SWDIO SWCLK NRST GND',None)
for i,(x,y,a,value,nets) in enumerate([
 (-3.5,45,-90,'0','WINDING PH_W'),(3.5,45,-90,'0','WINDING PH_U'),(0,45,-90,'0','WINDING PH_V'),
 (15.5,56.2,180,'5k1','CC1 GND'),(24.5,56.2,0,'5k1','CC2 GND'),
 (-15.25,47.85,90,'10k','BOOT0 GND'),(-20.65,53.25,180,'10k','NRST V33'),
 (0,0,0,None,None),(0,0,0,None,None),
 (-3.25,55.65,-90,'18k','FAULT V33'),(.25,55.65,-90,'10k','RUN GND')],1):
    if i in (8,9):continue
    component('R'+str(i),value,'Resistor_SMD:R_0603_1608Metric',
        {'0':'C21189','10k':'C25804','4k7':'C23162','5k1':'C23186','18k':'C25810'}[value],
        x,y,a,'1 2',nets,'R0603')
for i,(x,y,a,value,n) in enumerate([
 (-16.75,47.85,90,'100nF','V33'),(-7.35,51.75,0,'100nF','V33'),(-11.25,61.15,-90,'100nF','V33'),
 (-13.25,61.15,-90,'100nF','V33'),(-14.9,61.15,-90,'1uF','V33'),(-16.55,61.15,-90,'4.7uF','V33'),
 (-20.65,54.75,180,'100nF','NRST'),(-1.5,55.65,-90,'10nF','FAULT'),
 (1.525,48.55,0,'4.7uF','VM'),(5.8,48.55,0,'22uF','VM'),
 (18.59,44.5,180,'100nF','V33'),(23.95,44.5,0,'100nF','V33'),
 (29.1,51.275,90,'1uF','FUSED'),(34.9,54.725,-90,'1nF','CT'),(34.9,51.275,90,'1uF','VM'),
 (-32.9,52.775,90,'1uF','VM'),(-27.1,52.775,90,'1uF','V33'),
 (-20.65,51.75,180,'100nF','V33')],1):
    big=value=='22uF'
    component('C'+str(i),value,'Capacitor_SMD:C_'+('0805_2012Metric' if big else '0603_1608Metric'),
        {'100nF':'C14663','1uF':'C15849','4.7uF':'C19666','1nF':'C1588','10nF':'C57112','22uF':'C45783'}[value],
        x,y,a,'1 2',n+' GND','MLCC0805' if big else 'MLCC0603')

# Move the entire motor controller away from the rotating target.
from dimensions import SHIFT
for ref,(x,y,a) in list(pos.items()):pos[ref]=(x,y+SHIFT,a)
# U6 has two assembly options with identical PW pin assignments and footprint.
U6_ALTERNATE = ('LDC5071EPWRQ1', 'C35825739')
# Each coil forms a continuous copper path between its two pins on one DC net.
component('U6','LDC5072EPWRQ1','Package_SO:TSSOP-16_4.4x5mm_P0.65mm','C32577368',-25,58,-90,
 'LCIN LCOUT TM0 IN0P IN1P IN0N IN1N AGC_EN TOUT OUT1N OUT1P OUT0N OUT0P VREG GND VCC',
 'EXC EXC TM0 RX0 RX1 RX0 RX1 AGC TOUT ENC1N ENC1P ENC0N ENC0P V33 GND V33','LDC5072')
for ref,x,y,a,net in [
 ('R8',-29.55,57.5,180,'TM0'),('R9',-29.55,55.15,180,'AGC'),('R12',-29.55,60.85,180,'TOUT'),
 ('R13',-27.5,67.5,-90,'ENC1N'),('R14',-26,67.5,-90,'ENC1P'),
 ('R15',-24.5,67.5,-90,'ENC0N'),('R16',-23,67.5,-90,'ENC0P')]:
    component(ref,'10k','Resistor_SMD:R_0603_1608Metric','C25804',x,y,a,'1 2',net+' GND','R0603')
for i,(x,y,a,net,value,code) in enumerate([
 (-20.3,54.9,0,'EXC','330pF','C605209'),(-20.3,53.2,0,'EXC','330pF','C605209'),
 (-20,60,0,'V33','100nF','C14663'),(-20,61.6,0,'V33','1uF','C15849'),
 *[(x,64.25,-90,n,'10nF','C57112') for x,n in zip([-27.5,-26,-24.5,-23],['ENC1N','ENC1P','ENC0N','ENC0P'])]],19):
    component('C'+str(i),value,'Capacitor_SMD:C_0603_1608Metric',code,x,y,a,'1 2',net+' GND','MLCC0603')
