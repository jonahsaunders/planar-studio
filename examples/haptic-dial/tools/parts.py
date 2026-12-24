from uuid import uuid5,NAMESPACE_URL
def uid(name):return str(uuid5(NAMESPACE_URL,'planar-studio/haptic-dial/'+name))
def capacitor(value,code,pins):
    return (value,'Capacitor_SMD:C_0603_1608Metric',pins,code)
boards={'Stator':{'TP'+str(i+1):('PHASE_'+s,'Dial:Phase',['/WINDING'],'') for i,s in enumerate('ABC')},
'Encoder':{
'U1':('AS5600-ASOM','Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',['+3V3','+3V3','unconnected-(U1-OUT-Pad3)','GND','unconnected-(U1-PGO-Pad5)','/SDA','/SCL','GND'],'C79815'),
'U2':('XC6206P332MR-G','Package_TO_SOT_SMD:SOT-23',['GND','+3V3','+5V'],'C5446'),
'C1':capacitor('1uF','C15849',['+5V','GND']),
'C2':capacitor('1uF','C15849',['+3V3','GND']),
'C3':capacitor('100nF','C14663',['+3V3','GND']),
'J1':('ESC_J8','Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',['+5V','GND','/SCL','/SDA'],'')}}
