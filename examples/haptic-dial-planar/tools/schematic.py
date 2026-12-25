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
custom={}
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
    if ref=='U6':
        fields+=prop('Alternate MPN',U6_ALTERNATE[0],x,y,True)
        fields+=prop('Alternate LCSC',U6_ALTERNATE[1],x,y,True)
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
            elif ref in ('U2','U6') and n.startswith('OUT'):kind='output'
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
    device('U6',100,67);device('J3',151,65)
    for i,phase in enumerate('WUV',1):
        x=127+14*i
        passive('R'+str(i),x,36)
        place('TP'+str(i),'Connector:TestPoint',x,23,x,18)
        wire((x,23),(x,31))
    note(122,48,'A / W       B / U       C / V',1.5)
    note(179,64,'R1–3 isolate the bridge for resistance tests. All winding ends')
    note(179,69,'share one DC net via the star. Check the copper paths separately.')
    note(179,74,'EXC, RX0 and RX1 are three distinct printed inductors.')
    note(179,79,'Each has DC continuity. Do not shortcut either end.')
    note(179,84,'J3 pin 1 senses the 3.3 V rail. U6 runs in 3.3 V mode.')
    note(13,89,'04   /   Fused 5 V input, controlled rise and 3.3 V regulation',2)
    device('U4',49,109);device('U5',111,109);passive('F1',164,109)
    for x,n in [(208,'VBUS'),(238,'FUSED'),(268,'GND')]:
        power('PWR_FLAG',x,106);wire((x,106),(x,112));label(n,x,112)
    for j,(title,refs) in enumerate([
        ('05   /   Bias, reset and protection','R4 R5 R6 R7 R10 R11 C7 C8'),
        ('06   /   VDD, VDDA, VBAT and motor decoupling','C1 C2 C3 C4 C5 C6 C18 C9 C10'),
        ('07   /   USB serial, slew control and LDO capacitors','C11 C12 C13 C14 C15 C16 C17')]):
        y=130+j*27
        note(13,y,title,1.9)
        for i,ref in enumerate(refs.split()):passive(ref,22+i*23,y+12)
    note(13,205,'08   /   Inductive sensing   •   3.3 V reference, automatic gain',1.9)
    for i,ref in enumerate('R8 R9 R12 C19 C20 C21 C22'.split()):passive(ref,22+i*23,216)
    note(224,138,'09   /   Analog feedback',1.9)
    for i in range(4):
        passive('C'+str(23+i),228+22*i,149)
        passive('R'+str(13+i),228+22*i,163)
    note(224,175,'U2 stays in standby while PB12 is low.')
    note(224,178,'PB11 monitors its open-drain fault pin.')
    note(224,183,'SENSE pins return to ground. Voltage mode.')
    note(179,89,'U6 alternate   /   '+'   ·   '.join(U6_ALTERNATE))
for project,components in boards.items():
    libs={};ids=count();numbers=count(1);doc=[]
    motor()
    src=f'''(kicad_sch (version 20251024) (generator "eeschema") (uuid "{uid(project)}") (paper "{"A3" if project=="Stator" else "A4"}")
    (title_block (title "Haptic Dial  /  {project}") (rev "C") (company "Planar Studio  •  Engineering example"))
    (lib_symbols {' '.join(libs.values())})
    {chr(10).join(doc)}
    (sheet_instances (path "/" (page "1"))))'''
    Path(f'{project.lower()}/{project}.kicad_sch').write_text(src+'\n')
Path('stator/Dial.kicad_sym').write_text('(kicad_symbol_lib (version 20251024) (generator "kicad_symbol_editor")\n'+'\n'.join(custom[n] for n in custom if n in pinmap)+')\n')
Path('stator/sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Dial") (type "KiCad") (uri "${KIPRJMOD}/Dial.kicad_sym") (options "") (descr "Stator controller")))\n')
