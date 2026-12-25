"""Create the pin-level schematics. Symbol positions use a 1.27 mm grid."""
from parts import *
from pathlib import Path
from itertools import count
import json
q=lambda x:json.dumps(x,ensure_ascii=False)
def xy(x,y):return f'{x*1.27:.3f} {y*1.27:.3f}'
def ident():return '(uuid "'+uid(project+'/item/'+str(next(ids)))+'")'
def ef(s=1.27,align=''):return f'(effects (font (size {s} {s})) {align})'
def prop(k,v,x,y,hide=False):return f'(property {q(k)} {q(v)} (at {xy(x,y)} 0) {"(hide yes)" if hide else ""} {ef()})'
def ic(name,width,height,pins):
    s=f'(symbol "{name}" (pin_names (offset 0.8)) (in_bom yes) (on_board yes) '
    s+=prop('Reference','U',0,-height-4)+prop('Value',name,0,-height-2)
    s+=f'(symbol "{name}_0_1" (rectangle (start {xy(-width,height)}) (end {xy(width,-height)}) (stroke (width 0.254) (type default)) (fill (type background))))'
    s+=f'(symbol "{name}_1_1"'
    for i,(n,kind,x,y,a) in zip(pinmap.get(name,range(1,len(pins)+1)),pins):
        s+=f'(pin {kind} line (at {xy(x,y)} {a}) (length 5.08) (name "{n}" {ef()}) (number "{i}" {ef()}))'
    return s+'))'
custom={
'AS5600':ic('AS5600',10,10,[('VDD5V','power_in',-14,6,0),('VDD3V3','power_in',-14,2,0),
('OUT','output',14,-2,180),('GND','power_in',0,-14,90),('PGO','input',14,-6,180),
('SDA','bidirectional',14,2,180),('SCL','input',14,6,180),('DIR','input',-14,-6,0)]),
'XC6206':ic('XC6206',7,4,[('VSS','power_in',0,-8,90),('VOUT','power_out',11,0,180),('VIN','power_in',-11,0,0)])}
def sym(lib_id):
    lib,n=lib_id.split(':')
    if lib=='Dial':src=custom[n]
    else:src='(symbol "'+n+'"'+(Path('/usr/share/kicad/symbols')/(lib+'.kicad_sym')).read_text().split('\n\t(symbol "'+n+'"',1)[1].split('\n\t)',1)[0]+')'
    return src.replace('(symbol "'+n+'"','(symbol "'+lib_id+'"',1)
def place(ref,lib,x,y,rx,ry):
    libs.setdefault(lib,sym(lib))
    virtual=ref.startswith('#')
    val,fp,pins,lcsc=(lib.split(':')[1],'',[1],'') if virtual else components[ref]
    fields=prop('Reference',ref,rx,ry,virtual)+prop('Value',val,rx,ry+2)+prop('Footprint',fp,x,y,True)
    if lcsc:fields+=prop('LCSC',lcsc,x,y,True)
    ids_=''.join(f'(pin "{i}" {ident()})' for i in (pinmap[ref] if project=="Stator" and ref in pinmap else range(1,len(pins)+1)))
    doc.append(f'''(symbol (lib_id "{lib}") (at {xy(x,y)} 0) (unit 1) (in_bom yes) (on_board yes)
      (uuid "{uid(project+ref)}") {fields} {ids_}
      (instances (project "{project}" (path "/{uid(project)}" (reference "{ref}") (unit 1)))))''')
def wire(*pts):
    for a,b in zip(pts,pts[1:]):doc.append(f'(wire (pts (xy {xy(*a)}) (xy {xy(*b)})) (stroke (width 0) (type default)) {ident()})')
def label(name,x,y):doc.append(f'(label "{name}" (at {xy(x,y)} 0) {ef(1.27,"(justify left bottom)")} {ident()})')
def dot(x,y):doc.append(f'(junction (at {xy(x,y)}) (diameter 0) (color 0 0 0 0) {ident()})')
def power(name,x,y):
    ref=('#FLG' if name=='PWR_FLAG' else '#PWR')+str(next(numbers)).zfill(3)
    place(ref,'power:'+name,x,y,x,y+(2 if name=='GND' else -6))
def note(x,y,t,s=1.55):doc.append(f'(text {q(t)} (at {xy(x,y)} 0) {ef(s,"(justify left bottom)")} {ident()})')
def heading(x,y,title):
    note(x,y,title,2.15)
    doc.append(f'(polyline (pts (xy {xy(x,y+2)}) (xy {xy(216,y+2)})) (stroke (width 0.3) (type default)) (fill (type none)) {ident()})')
def sensor():
    heading(18,20,'01    /    Encoder supply     •     5 V from the stator')
    place('U2','Dial:XC6206',70,42,70,34)
    place('C1','Device:C_Small',47,50,52,49);place('C2','Device:C_Small',94,50,99,49)
    wire((47,37),(47,42),(47,48));wire((47,42),(59,42));dot(47,42)
    power('+5V',47,37);power('GND',47,52)
    wire((81,42),(94,42),(94,48));wire((94,42),(94,37));dot(94,42)
    power('+3V3',94,37);power('GND',94,52);power('GND',70,50)
    place('J1','Connector_Generic:Conn_01x04',178,44,178,37)
    wire((174,42),(157,42),(157,36));power('+5V',157,36)
    wire((174,44),(142,44),(142,52));power('GND',142,52)
    wire((157,42),(149,42));power('PWR_FLAG',149,42);dot(157,42)
    wire((142,44),(136,44));power('PWR_FLAG',136,44);dot(142,44)
    for name,y in [('SCL',46),('SDA',48)]:wire((174,y),(159,y));label(name,159,y)
    note(135,60,'J1   1   +5 V      2   GND      3   PA15      4   PB7',1.4)
    heading(18,73,'02    /    On-axis angle measurement     •     I²C  0x36')
    place('U1','Dial:AS5600',90,101,90,87)
    place('C3','Device:C_Small',55,103,60,102)
    power('+3V3',67,90);wire((67,90),(67,95),(67,99),(76,99));dot(67,95)
    wire((55,101),(55,95),(67,95),(76,95));power('GND',55,105)
    wire((76,107),(71,107),(71,114));power('GND',71,114);power('GND',90,115)
    for name,y in [('SCL',95),('SDA',99)]:wire((104,y),(112,y));label(name,112,y)
    for y in [103,107]:doc.append(f'(no_connect (at {xy(104,y)}) {ident()})')
    for i,t in enumerate(['Pull-ups to 3.3 V are on the stator.',
      'Keep the four-wire harness short. Start at 100 kHz.',
      'U1 pins 1 and 2 share the regulated 3.3 V rail.',
      'PGO floats. No OTP programming is required.',
      'Centre a diametric magnet above U1. Check status',
      'through a full revolution before enabling torque.']):note(135,91+5*i,t)
def contact(net,x,y,direction):
    if net:
        tx=x+direction*(4 if direction==1 else 10)
        wire((x,y),(tx,y));label(net[1:],tx,y)
    else:doc.append(f'(no_connect (at {xy(x,y)}) {ident()})')
def device(ref,x,y,width=10):
    names=pinmap[ref];nets=components[ref][2]
    rows=(len(names)+1)//2
    pins=[]
    for i,(n,net) in enumerate(zip(names.values(),nets)):
        side=-1 if i<rows else 1
        u=side*(width+4);v=(rows-1-2*(i%rows))
        kind='passive'
        if ref.startswith('U'):
            if n in ('VIN','VDD','VDDA','VSSA','GND','VCC','VBAT','VREF+','VSS','VS','EP'):kind='power_in'
            elif n=='VOUT':kind='power_out'
            elif ref=='U2' and n.startswith('OUT'):kind='output'
            elif ref=='U2' and n.startswith(('IN','STBY','EN')) and n!='EN/FAULT':kind='input'
            elif n.startswith(('PA','PB','PC','PF','PG','UD')):kind='bidirectional'
            elif n=='TXD':kind='output'
            elif n=='RXD':kind='input'
        pins.append((n,kind,u,v,0 if side<0 else 180))
        contact(net,x+u,y-v,side)
    custom[ref]=ic(ref,width,rows+1,pins)
    place(ref,'Dial:'+ref,x,y,x,y-rows-6)
def passive(ref,x,y):
    lib={'R':'R_Small','C':'C_Small','F':'Fuse_Small'}[ref[0]]
    if ref=='F1':place(ref,'Device:'+lib,x,y,x,y-6)
    else:place(ref,'Device:'+lib,x,y,x+6,y-1)
    for i,net in enumerate(components[ref][2]):
        a=2*i-1
        if ref=='F1':contact(net,x+2*a,y,a)
        else:
            wire((x,y+2*a),(x,y+5*a),(x-4,y+5*a));label(net[1:],x-4,y+5*a)
def motor():
    note(13,14,'01   /   STM32G431    •    HSI16',2)
    note(76,14,'02   /   Bridge and six-layer star',2)
    note(178,14,'03   /   USB-C and serial link',2)
    device('U1',40,49,12);device('U2',101,34)
    device('J1',201,34);device('D1',260,27);device('U3',260,50)
    device('J2',100,65);device('J3',151,65)
    for i,phase in enumerate('WUV',1):
        x=127+14*i
        passive('R'+str(i),x,36)
        place('TP'+str(i),'Connector:TestPoint',x,23,x,18)
        wire((x,23),(x,31))
    note(122,48,'A / W       B / U       C / V',1.5)
    note(179,64,'R1–3 isolate the bridge for resistance tests. All winding ends')
    note(179,69,'share one DC net via the star. Check the copper paths separately.')
    note(179,74,'J2 to encoder J1 straight through. J3 pin 1 is a sense output.')
    note(13,89,'04   /   Fused 5 V input, controlled rise and 3.3 V regulation',2)
    device('U4',49,109);device('U5',111,109);passive('F1',164,109)
    for x,n in [(208,'VBUS'),(238,'FUSED'),(268,'GND')]:
        power('PWR_FLAG',x,106);wire((x,106),(x,112));label(n,x,112)
    for j,(title,refs) in enumerate([
        ('05   /   Bias, reset and protection','R4 R5 R6 R7 R8 R9 R10 R11 C7 C8'),
        ('06   /   VDD, VDDA, VBAT and motor decoupling','C1 C2 C3 C4 C5 C6 C18 C9 C10'),
        ('07   /   USB serial, slew control and LDO capacitors','C11 C12 C13 C14 C15 C16 C17')]):
        y=130+j*27
        note(13,y,title,1.9)
        for i,ref in enumerate(refs.split()):passive(ref,22+i*23,y+12)
    note(224,173,'U2 stays in standby while PB12 is low.')
    note(224,178,'PB11 monitors its open-drain fault pin.')
    note(224,183,'SENSE pins return to ground. Voltage mode.')
for project,components in boards.items():
    libs={};ids=count();numbers=count(1);doc=[]
    (sensor if project=='Encoder' else motor)()
    src=f'''(kicad_sch (version 20251024) (generator "eeschema") (uuid "{uid(project)}") (paper "{"A3" if project=="Stator" else "A4"}")
    (title_block (title "Haptic Dial  /  {project}") (rev "{"B2" if project=="Stator" else "A"}") (company "Planar Studio  •  Engineering example"))
    (lib_symbols {' '.join(libs.values())})
    {chr(10).join(doc)}
    (sheet_instances (path "/" (page "1"))))'''
    Path(f'{project.lower()}/{project}.kicad_sch').write_text(src+'\n')
Path('encoder/Dial.kicad_sym').write_text('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor")\n'+'\n'.join(custom[n] for n in ['AS5600','XC6206'])+')\n')
Path('encoder/sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Dial") (type "KiCad") (uri "${KIPRJMOD}/Dial.kicad_sym") (options "") (descr "Encoder ICs")))\n')

Path('stator/Dial.kicad_sym').write_text('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor")\n'+'\n'.join(custom[n] for n in custom if n in pinmap)+')\n')
Path('stator/sym-lib-table').write_text(Path('encoder/sym-lib-table').read_text().replace('Encoder ICs','Stator controller'))
