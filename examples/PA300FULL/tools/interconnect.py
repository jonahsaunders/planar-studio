"""Generate the KiCad A2 equipment-level drawing. No PCBA or assembly quantities."""
from pathlib import Path
import csv,json,uuid,subprocess,tempfile,xml.etree.ElementTree as ET
A=Path(__file__).resolve().parents[1]/'A2'
name='PA300FULL_System'
def write(file,data):
    (A/file).write_text(data+'\n',encoding='utf8',newline='\n')
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,name+'/'+s))
def mm(n):return f'{1.27*n:.4f}'
def pt(x,y):return f'{mm(x)} {mm(y)}'
def fx(s=1.25,just=''):return f'(effects(font(size {s} {s}))'+(f'(justify {just})' if just else '')+')'
def field(k,v,x,y,hide=False):
    return f'(property "{k}" "{v}" (at {pt(x,y)} 0)'+('(hide yes)' if hide else '')+fx(1.45)+')'
def contract():
    out={}
    # These separate functional paths have the same electrical net inside M or G.
    aliases=dict(BUS_RET='P0',MON_RETURN='P0',HEALTH_FEED='P5',STOP_FEED='P5',ARM_FEED='P5',COMMON='USB_GND')
    with (A/'interfaces.csv').open(encoding='utf8') as src:
        for row in csv.DictReader(src):
            sig=row['Signal']
            for item in row['CAD endpoints'].split():
                port,net=item.split('=')
                if port[2]=='J':out[port]=(net,row['Domain']+'_'+aliases.get(sig,sig))
    return out

# Each left bank represents actual pins. Each right bank describes an external interface or observation.
groups=[
('M1','M   /   DC + requests','Equipment bay','01   Primary power and permit',
 ['J1.1','J2.1','J4.1','J4.2','J4.3','J4.4'],
 ['Protected PS1 output','Source return','PS2 logic','Control return','From G.J8','PS3 driver supply'],
 ['120 V AC stays in the equipment bay. M accepts protected DC only.',
  'PS1, precharge, isolation, interrupt and reverse-energy limits need review.',
  'The signal return and source return meet on M. Keep their conductors distinct.']),
('G2','G   /   Health + driver','External contacts','02   Interlocks and pilot coil',
 ['J18.'+str(i) for i in range(1,7)]+['J20.'+str(i) for i in range(1,5)]+['J21.1','J21.2','J21.3'],
 ['Current A','Current B','Cooling A','Cooling B','Protection A','Protection B','Stop relay A','Stop relay B','Arm switch A','Arm switch B','K1 coil low','PS4 and coil high','PS4 return'],
 ['A and B denote the two terminals of each contact. K1 is a pilot relay only.',
  'The load disconnect, discharge and contact feedback remain unimplemented.']),
('M3','M   /   Data + sensing','Isolated low side','03   Controller and telemetry',
 ['J3.'+s for s in 'A1 A12 B1 B12 SH A4 A9 B4 B9 A5 B5 A6 B6 A7 B7'.split()]+['J8.1','J8.2','J8.3'],
 ['USB '+s for s in 'A1 A12 B1 B12 SH A4 A9 B4 B9 A5 B5 A6 B6 A7 B7'.split()]+['Isolated current','Meter common','Isolated voltage'],
 ['M.J3 A8 and B8 are unused. M.J7 is unpopulated. No sensor scaling is approved.']),
('G4','G   /   Control lands','Cabinet / test','04   Permit and observation',
 ['J12.1','J13.1','J8.1','J9.1','J10.1','J11.1','J14.1','J15.1','J16.1','J17.1'],
 ['PS2 logic','PS2 return','To M.J4 pin 3','Signal return','Observe source','Monitor return','Observe stop','Observe U15','Observe arm','Monitor return'],
 ['G.J10, J11 and J14 through J17 are observation lands. Do not drive.',
  'U15 replaces the G.J19 cable. Its emitter feeds EXT_OK inside G.',
  'No signal here confirms that the power contacts have opened.']),
('G5','G   /   Sense + pilot','Bank and chamber','05   Output domain',
 ['J1.1','J2.1','J3.1','J4.1','J5.1','J6.1','J7.1'],
 ['Pickup A from M.J5','Pickup B from M.J5','M.J6 sense return','PS5 isolated logic','PS5 return','Cable contact A','Cable contact B'],
 ['Remote pilot conductors stay in the output domain, separate from J22.',
  'Loss of the shared bank return can mask both divider channels.']),
('G6','G   /   Reactor status','Supply and contacts','06   Isolated reactor status',
 ['J22.'+str(i) for i in range(1,9)],
 ['PS6 isolated logic','PS6 return','Temperature A','Temperature B','Flow A','Flow B','Module A','Module B'],
 ['Only dry contacts leave the cabinet on this interface. Keep PS6 local.',
  'The module contact must include independent process permission.',
  'A positive indication cannot confirm ignition or prove that an arc exists.']),
('M7','M   /   Output bank','Sense boundary','07   Open load boundary',
 ['J5.1','J6.1'],['G.J1 and G.J2','G.J3 and G.J5'],
 ['The DC bank has no approved electrode connection. No ignition pulse at J5 or J6.',
  'A separate reactor, protected handover, energy control and isolation remain open.'])]
positions=[(12,32,77),(168,32,77),(12,113,102),(168,113,102),(12,219,60),(168,219,60),(12,283,40)]
def generate():
    pins=contract()
    objs=[];libs=[];root=uid('root')
    def add(s):objs.append(s.replace('UID',uid('object'+str(len(objs)))))
    def text(x,y,line,size=1.55):
        add(f'(text "{line}"(exclude_from_sim no)(at {pt(x,y)} 0){fx(size,"left")}(uuid "UID"))')
    def box(x,y,w,h):
        add(f'(rectangle(start {pt(x,y)})(end {pt(x+w,y+h)})(stroke(width 0.3)(type default)(color 37 105 128 1))(fill(type none))(uuid "UID"))')
    text(12,15,'PA300FULL     /     System interconnect',3.3)
    text(168,15,'A2     /     ENGINEERING HOLD     /     DO NOT POWER',2.42)
    text(12,23,'M   Main A1        G   Guard + monitor A2        X   Interface descriptions only        P   Primary        S   Output        D   Digital        H   Reactor status',1.78)
    text(12,27,'Matching net labels join across panels. Each row identifies one board pin. External blocks show interface functions only. This sheet does not define a wiring assembly.',1.52)
    def symbol(ref,title,labels,nums,x,cy,d):
        h=2*len(nums)+1
        shape=f'(rectangle(start {pt(-27,h)})(end {pt(27,-h)})(stroke(width 0.28)(type default))(fill(type background)))'
        ends='';instance=''
        for i,(no,label) in enumerate(zip(nums,labels)):
            yy=2*(len(nums)-1)-4*i
            ends+=f'(pin passive line(at {pt(d*31,yy)} {180 if d==1 else 0})(length 5.08)(name "{label}"{fx(1.35)})(number "{no}"{fx()}))'
            instance+=f'(pin "{no}"(uuid "{uid(ref+no)}"))'
        k='System:'+ref
        libs.append(f'''(symbol "{k}"(pin_numbers(hide yes))(pin_names(offset 1.25))(exclude_from_sim yes)(in_bom no)(on_board no)
          {field('Reference',ref[0],0,h+4)}{field('Value',ref,0,-h-4)}
          (symbol "{ref}_0_1"{shape})(symbol "{ref}_1_1"{ends}))''')
        add(f'''(symbol(lib_id "{k}")(at {pt(x,cy)} 0)(unit 1)(exclude_from_sim yes)(in_bom no)(on_board no)(dnp no)(uuid "{uid('unit'+ref)}")
          {field('Reference',ref,x,cy-h-4,True)}{field('Value',title,x,cy-h-2)}
          {field('Footprint','',x,cy,True)}{instance}
          (instances(project "{name}"(path "/{root}"(reference "{ref}")(unit 1)))))''')
    for (x,y,h),(ref,a,b,title,nums,contacts,notes) in zip(positions,groups):
        box(x,y,150,h);text(x+4,y+5,title,2.07)
        info=[pins[ref[0]+'.'+no] for no in nums]
        y0=y+15;cy=y0+2*(len(nums)-1)
        symbol(ref,a,[no+'    '+v[0] for no,v in zip(nums,info)],nums,x+32,cy,1)
        symbol('X'+ref[1],b,contacts,[str(j+1) for j in range(len(contacts))],x+118,cy,-1)
        for i,(_,label) in enumerate(info):
            yy=y0+4*i
            add(f'(wire(pts(xy {pt(x+63,yy)})(xy {pt(x+87,yy)}))(stroke(width 0.2)(type default))(uuid "UID"))')
            add(f'(label "{label}"(at {pt(x+64,yy)} 0){fx(1.24,"left bottom")}(uuid "UID"))')
        for j,line in enumerate(notes):text(x+4,y0+4*(len(nums)-1)+8+j*4,line,1.36)
    text(171,289,'Scope    /    64 connector pins',2.05)
    text(171,295,'Both PCBs have separate CAD and parts lists. No board is represented by X.',1.36)
    text(171,300,'All interfaces remain under engineering review. No equipment is released.',1.36)
    defs='\n'.join(libs)
    write('System.kicad_sym','(kicad_symbol_lib(version 20231120)(generator "kicad_symbol_editor")\n'+defs.replace('(symbol "System:','(symbol "')+'\n)')
    write('sym-lib-table','(sym_lib_table (version 7) (lib (name "System")(type "KiCad")(uri "$'+'{KIPRJMOD}/System.kicad_sym")(options "")(descr "Cabinet interface banks")))')
    write(name+'.kicad_pro',json.dumps({'meta':{'filename':name+'.kicad_pro','version':3}},indent=2))
    write('.backplane.json',json.dumps(dict(project=name+'.kicad_pro')))
    write(name+'.kicad_sch',f'''(kicad_sch(version 20260306)(generator "eeschema")(uuid "{root}")(paper "User" 420 437)
    (title_block(title "PA300FULL   /   System interfaces")(date "2026-12-16")(rev "A2")(company "HOLD   /   Not for fabrication"))
    (lib_symbols {defs})
    '''+'\n'.join(objs)+'\n(sheet_instances(path "/"(page "1"))))')

def check(export=False):
    sch=A/(name+'.kicad_sch')
    def cli(*args):subprocess.run(['kicad-cli','sch',*args,str(sch)],check=True,capture_output=True)
    with tempfile.TemporaryDirectory() as path:
        path=Path(path)
        cli('erc','--exit-code-violations','-o',str(A/'system-erc.rpt' if export else path/'erc.txt'))
        cli('export','netlist','--format','kicadxml','-o',str(path/'nets.xml'))
        found={};others={}
        for net in ET.parse(path/'nets.xml').findall('nets/net'):
            for node in net.findall('node'):
                ref=node.get('ref');no=node.get('pin');key=ref[0]+'.'+no
                if ref[0]=='X':others[(ref,no)]=net.get('name').lstrip('/')
                else:
                    if key in found:raise ValueError(key+' repeated')
                    found[key]=net.get('name').lstrip('/')
        want={k:v for k,(_,v) in contract().items()}
        if found!=want:raise ValueError(list(set(want.items())^set(found.items()))[:5])
        wantx={('X'+ref[1],str(j+1)):want[ref[0]+'.'+n] for ref,_,_,_,nums,_,_ in groups for j,n in enumerate(nums)}
        if others!=wantx:raise ValueError('interface function changed')
        if export:cli('export','pdf','-o',str(A/(name+'.pdf')))
        return len(found)
if __name__=='__main__':
    generate()
    print('System drawing pins',check(True))
