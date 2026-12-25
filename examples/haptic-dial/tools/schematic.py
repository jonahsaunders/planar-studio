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
    for i,(n,kind,x,y,a) in enumerate(pins,1):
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
    ids_=''.join(f'(pin "{i+1}" {ident()})' for i in range(len(pins)))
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
    heading(18,20,'01    /    Encoder supply     •     5 V from the ESC')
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
    note(135,60,'J1   1   +5 V      2   GND      3   PB8 / H3      4   PB7 / H2',1.4)
    heading(18,73,'02    /    On-axis angle measurement     •     I²C  0x36')
    place('U1','Dial:AS5600',90,101,90,87)
    place('C3','Device:C_Small',55,103,60,102)
    power('+3V3',67,90);wire((67,90),(67,95),(67,99),(76,99));dot(67,95)
    wire((55,101),(55,95),(67,95),(76,95));power('GND',55,105)
    wire((76,107),(71,107),(71,114));power('GND',71,114);power('GND',90,115)
    for name,y in [('SCL',95),('SDA',99)]:wire((104,y),(112,y));label(name,112,y)
    for y in [103,107]:doc.append(f'(no_connect (at {xy(104,y)}) {ident()})')
    for i,t in enumerate(['Use the B-G431B-ESC1 J8 pull-ups to 3.3 V.',
      'Keep the four-wire harness short. Start at 100 kHz.',
      'U1 pins 1 and 2 share the regulated 3.3 V rail.',
      'PGO floats. No OTP programming is required.',
      'Centre a diametric magnet above U1. Check status',
      'through a full revolution before enabling torque.']):note(135,91+5*i,t)
def motor():
    heading(18,22,'01    /    Copper continuity     •     12 coils in three series branches')
    for i,x in enumerate([50,104,158]):
        place(f'TP{i+1}','Connector:TestPoint',x,52,x,43)
        wire((x,52),(x,65))
    wire((50,65),(104,65),(158,65));dot(104,65);label('WINDING',68,65)
    note(18,78,'The PCB traces form the motor itself. All three terminals share a DC path through the windings. Do not add a copper pour or a direct link.')
    heading(18,93,'02    /    Electrical paths     •     four coils per phase, five turns on each of six layers')
    for i,(ph,coils) in enumerate([('A','01     04     07     10'),('B','02     05     08     11'),('C','03     06     09     12')]):
        note(22,105+i*8,f'J7   {ph}      →      TP{i+1}      →      {coils}      →      internal star',1.8)
    note(126,105,'Fit the ESC on H5–H8. Wire TP1–3 to J7 separately.')
    note(126,113,'The centre of the star has no external terminal.')
    note(126,121,'Check all three pairs for approximately 32 Ω at 20 °C.')
    note(18,134,'The single KiCad net describes DC connectivity. Use the winding graph check to detect bypassed turns and verify phase order.')
for project,components in boards.items():
    libs={};ids=count();numbers=count(1);doc=[]
    (sensor if project=='Encoder' else motor)()
    src=f'''(kicad_sch (version 20251024) (generator "eeschema") (uuid "{uid(project)}") (paper "A4")
    (title_block (title "Haptic Dial  /  {project}") (rev "{"A2" if project=="Stator" else "A"}") (company "Planar Studio  •  Engineering example"))
    (lib_symbols {' '.join(libs.values())})
    {chr(10).join(doc)}
    (sheet_instances (path "/" (page "1"))))'''
    Path(f'{project.lower()}/{project}.kicad_sch').write_text(src+'\n')
Path('encoder/Dial.kicad_sym').write_text('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor")\n'+'\n'.join(custom.values())+')\n')
Path('encoder/sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Dial") (type "KiCad") (uri "${KIPRJMOD}/Dial.kicad_sym") (options "") (descr "Encoder ICs")))\n')
