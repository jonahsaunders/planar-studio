"""Generate the complete inhibited R4G from the immutable R4 project and reviewed local routes."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import uuid

from parts import ROOT,require

DEST=ROOT/'R4G'
OLD='PlasmaBridge_R4'
NAME=OLD+'G'
ROUTES=Path(__file__).with_name('guard-routes.json')
NEW_NETS=('READY_B','SENSE_B_OK','QUAL_A','QUAL_B')
# Reference, source part, footprint center in board coordinates, schematic origin, pad nets.
NEW={
 'U118':('U108',(206,174.5),(123,1412),'P_A P_B - P_GOOD P_LOOP SENSE_B_OK PRI_GND READY_B SENSE_B_OK P_RAIL - EXT_OK STOP_OK VHOT'),
 'U119':('U110',(179,204),(320,1398),'EN_LATCH READY PRI_GND QUAL_A VHOT'),
 'U120':('U110',(178.5,173),(320,1444),'SRC_LATCH READY_B PRI_GND QUAL_B VHOT'),
 'C125':('C115',(203.5,180.8),(188,1390),'VHOT PRI_GND'),
 'C126':('C115',(178,208),(388,1398),'VHOT PRI_GND'),
 'C127':('C115',(178,177),(388,1444),'VHOT PRI_GND'),
 'R147':('R131',(195,177),(188,1432),'READY_B PRI_GND'),
 'R148':('R131',(174.5,202),(533,1398),'QUAL_A PRI_GND'),
 'R149':('R131',(175,211.5),(602,1398),'QUAL_B PRI_GND'),
 'R150':('R131',(174.5,169),(533,1444),'QUAL_B PRI_GND'),
 'R151':('R131',(174.75,179.75),(602,1444),'QUAL_A PRI_GND')}
CHANGED={'U109':{'13':'READY_B'},'U110':{'1':'QUAL_A','2':'QUAL_B'},'U111':{'1':'QUAL_B','2':'QUAL_A'}}


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'PlasmaBridge/R4G/'+str(key)))


def fresh(s,ref):
    return re.sub(r'\(uuid "([^"]+)"\)',lambda m:'(uuid "'+uid(ref+m[1])+'")',s)


def one(s,a,b):
    require(s.count(a)==1,'Expected once '+a)
    return s.replace(a,b)


# R4G proposals only. New precision divider lines require direct quotes.
SUBS={
    'R205':dict(Value='1k',MPN='0805W8F1001T5E',LCSC='C17513'),
    'R326':dict(Value='68k',MPN='RT0805BRD0768KL',LCSC='',Manufacturer='YAGEO'),
    'R327':dict(Value='14k7',MPN='RT0805BRD0714K7L',LCSC='',Manufacturer='YAGEO'),
    'R367':dict(Value='22k',MPN='RT0805BRD0722KL',LCSC='C865312',Manufacturer='YAGEO'),
    'D1':dict(LCSC=''),'D2':dict(LCSC='')}


def updates(s):
    for ref,fields in SUBS.items():
        pos=s.index(f'(property "Reference" "{ref}"')
        end=min(s.find(t,pos) for t in ('(pin "','(pad "','(path "', '(instances') if s.find(t,pos)>0)
        obj=s[pos:end]
        for name,value in fields.items():
            obj,n=re.subn(r'\(property "'+name+r'" "[^"]*"', f'(property "{name}" "{value}"',obj)
            require(n==1,ref+' '+name)
        s=s[:pos]+obj+s[end:]
    return s.replace('5V1','5V2').replace('5.1 V','5.2 V')


def revised(s):
    s=s.replace(OLD,NAME).replace('(rev "R4")','(rev "R4G")')
    return re.sub(r'\((?:gr_)?text "(?:PlasmaBridge[^"\n]*|R4(?: [^"\n]*)?)"',lambda m:re.sub(r'\bR4\b','R4G',m[0]),s)


def schematic(s):
    s=one(updates(revised(s)),'(paper "User" 1010 1350)','(paper "User" 1010 1500)')
    s=one(s,'(title "PlasmaBridge R4  /','(title "PlasmaBridge R4G  /')
    for x,y,net in [(824.23,198.12,'READY_B'),(890.27,185.42,'QUAL_B'),(890.27,220.98,'QUAL_A')]:
        tag=f'(label "READY"\n\t\t(at {x} {y} '
        s=one(s,tag,tag.replace('READY',net))
    # Keep the original Q labels at the latch outputs and separate the final AND inputs.
    for a,b in [('864.87 180.34','895.35 180.34'),('864.87 200.66','876.3 200.66'),
                ('876.3 200.66','876.3 215.9'),('876.3 215.9','895.35 215.9')]:
        pos=s.index(f'(xy {a}) (xy {b})')
        i=s.rindex('\n(wire\n',0,pos)
        j=s.index('\n\t)',pos)+3
        require(s[i:j].count('(wire')==1,'Wire scope')
        s=s[:i]+s[j:]
    extra=[]
    def note(x,y,text,size=2):
        extra.append(f'(text "{text}"(exclude_from_sim no)(at {x} {y} 0)(effects(font(size {size} {size}))(justify left))(uuid "{uid(text)}"))')
    def attach(key,x,y,net,direction):
        if net=='-':
            extra.append(f'(no_connect (at {x} {y})(uuid "{uid(key)}"))')
            return
        dx,dy=direction
        a,b=round(x+dx*5.08,5),round(y+dy*5.08,5)
        angle=180 if dx<0 else 0
        justify='right' if angle else 'left'
        extra.append(f'(wire(pts(xy {x} {y})(xy {a} {b}))(stroke(width 0.2)(type default))(uuid "{uid(key+"w")}"))')
        extra.append(f'(label "{net}"(at {a} {b} {angle})(effects(font(size 1.27 1.27))(justify {justify} bottom))(uuid "{uid(key+"l")}"))')
    attach('U110.1',895.35,180.34,'QUAL_A',(-1,0))
    attach('U111.1',895.35,215.9,'QUAL_B',(-1,0))
    note(42,1354,'R4G    /    Dual guard qualification    /    ENGINEERING HOLD',3.4)
    note(42,1365,'Second input tree  /  U109.13 uses READY_B')
    note(268,1365,'Local latch qualification')
    note(482,1365,'Final AND input bias  /  U110 and U111')
    note(703,1390,'U110.4 and U111.4 each require QUAL_A and QUAL_B.',2.4)
    note(703,1404,'U108 and U118 share inputs, logic supply and return.')
    note(703,1416,'U109 has two asynchronous clears in one package.')
    note(703,1428,'No independent physical disconnect or reset monitor.')
    note(703,1440,'Retain all seven DNP positions. No power or programming.')
    lib=(ROOT/'Guard.kicad_sym').read_text()
    for ref,(src,xy,(x,y),names) in NEW.items():
        x,y=(round(round(a/1.27)*1.27,2) for a in (x,y))
        pos=s.index(f'(property "Reference" "{src}"')
        i=s.rindex('\n(symbol\n',0,pos)
        j=s.index('\n\t)',pos)+3
        obj=s[i:j]
        kind=re.search(r'lib_id "Guard:([^"]+)"',obj)[1]
        ox,oy=[float(a) for a in re.search(r'\(at ([\d.]+) ([\d.]+) 0\)',obj).groups()]
        def translate(m):
            return f'(at {float(m[1])-ox+x:.5f} {float(m[2])-oy+y:.5f} '
        obj=re.sub(r'\(at ([\d.]+) ([\d.]+) ',translate,obj)
        obj=fresh(obj.replace('"'+src+'"','"'+ref+'"'),ref)
        extra.append(obj)
        line=next(line for line in lib.splitlines() if line.startswith('(symbol "'+kind+'"'))
        pins=re.findall(r'\(pin [^()]+\(\s*at ([^)]+)\).*?\(name "[^"]+".*?\(number "(\d+)"',line)
        require(len(pins)==len(names.split()),'Pin count '+ref)
        for coords,pin in pins:
            px,py,a=map(float,coords.split())
            attach(ref+'.'+pin,round(x+px,5),round(y-py,5),names.split()[int(pin)-1],
                   {0:(-1,0),180:(1,0),270:(0,-1),90:(0,1)}[a])
    s=s[:s.rindex(')')]+'\n'.join(extra)+'\n)\n'
    return re.sub(r'(?m)^[ \t]+$', '', s)


def update_pads(block,changes,ref):
    chunks=block.split('\n\t\t(pad "')
    hits=set()
    for i,pad in enumerate(chunks[1:],1):
        pin=pad.split('"')[0]
        if pin in changes:
            name=changes[pin]
            net='unconnected-('+ref+'-NC-Pad'+pin+')' if name=='-' else '/'+name
            chunks[i],n=re.subn(r'\(net "[^"]+"\)',f'(net "{net}")',pad)
            require(n==1,'Pad scope '+ref)
            hits.add(pin)
    require(changes.keys()==hits,'Pad set '+ref)
    return '\n\t\t(pad "'.join(chunks)


def board(s,routes):
    s=updates(revised(s))
    chunks=s.split('\n\t(footprint "')
    fps={re.search(r'\(property "Reference" "([^"]+)"',v)[1]:i for i,v in enumerate(chunks[1:],1)}
    extra=[]
    for ref,(src,(x,y),_,nets) in NEW.items():
        obj=chunks[fps[src]]
        obj=obj[:obj.index('\n\t)')+3]
        obj=re.sub(r'\(at [\d.]+ [\d.]+ 180\)',f'(at {x} {y} 180)',obj,count=1)
        if ref=='C125':
            obj=one(obj,'(at 0 -2.5208 0)','(at -5.5 0 0)')
        if ref=='R149':
            obj=one(obj,'(at 0 2.4908 0)','(at 0 -1.8 0)')
        obj=fresh(obj.replace('"'+src+'"','"'+ref+'"'),ref)
        obj=re.sub(r'\(path "(/[^/]+/)([^"]+)"\)',lambda m:'(path "'+m[1]+uid(ref+m[2])+'")',obj)
        obj=update_pads(obj,{str(i):n for i,n in enumerate(nets.split(),1)},ref)
        extra.append(obj)
    for ref,changes in CHANGED.items():
        chunks[fps[ref]]=update_pads(chunks[fps[ref]],changes,ref)
    s='\n\t(footprint "'.join(chunks[:1]+extra+chunks[1:])
    s=s.replace('$'+'{KIPRJMOD}/','$'+'{KIPRJMOD}/../')
    # Remove only the three obsolete fanouts, including their two old vias.
    count=0
    def remove(m):
        nonlocal count
        if re.search(r'\(net "/(READY|EN_LATCH|SRC_LATCH)"\)',m[0]):
            count+=1
            return ''
        return m[0]
    s=re.sub(r'\n\t\((?:segment|via)\n.*?\n\t\)',remove,s,flags=re.S)
    require(count==36,'Obsolete copper count '+str(count))
    items=[]
    for number,(net,layer,coords) in enumerate(routes):
        token=uid(('track',net,layer,coords))
        if layer=='via':
            x,y=coords
            items.append(f'(via(at {x} {y})(size 0.85)(drill 0.4)(layers "F.Cu" "B.Cu")(net "/{net}")(uuid "{token}"))')
        else:
            x,y,u,v=coords
            width=.32 if net in ('VHOT','PRI_GND') else .24
            items.append(f'(segment(start {x} {y})(end {u} {v})(width {width})(layer "{layer}.Cu")(net "/{net}")(uuid "{token}"))')
    return s.replace('\n\t(segment','\n\t'+'\n\t'.join(items)+'\n\t(segment',1)


def rules(s):
    def expand(m):
        prefix=m[1]
        return '('+' || '.join(prefix+" == '/"+name+"'" for name in ('VHOT',*NEW_NETS))+')'
    s,n=re.subn(r"([AB]\.NetName) == '/VHOT'",expand,s)
    require(n>=10,'Guard clearance rules')
    return s


def project(folder,routes):
    folder.mkdir(exist_ok=True)
    def write(ext,fn):
        (folder/(NAME+ext)).write_text(fn((ROOT/(OLD+ext)).read_text()))
    write('.kicad_sch',schematic)
    write('.kicad_pcb',lambda s:board(s,routes))
    write('.kicad_pro',revised)
    write('.kicad_dru',rules)
    for file in ('fp-lib-table','sym-lib-table'):
        (folder/file).write_text((ROOT/file).read_text().replace('$'+'{KIPRJMOD}/','$'+'{KIPRJMOD}/../'))
    cfg=json.loads((ROOT/'.backplane.json').read_text().replace(OLD,NAME))
    cfg.update(drc='review/drc.json',erc='review/erc.json')
    (folder/'.backplane.json').write_text(json.dumps(cfg,indent=2)+'\n')


def regenerate(folder):
    project(folder,json.loads(ROUTES.read_text()))
    pcb=folder/(NAME+'.kicad_pcb')
    subprocess.run(['kicad-cli','pcb','drc',pcb,'--refill-zones','--save-board','--severity-all',
                    '--schematic-parity','--exit-code-violations','-o',folder/'regeneration.txt'],check=True)
    return [folder/(NAME+'.kicad_'+ext) for ext in ('pcb','sch','pro','dru')]+[
        folder/p for p in ('fp-lib-table','sym-lib-table','.backplane.json')]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory(dir=ROOT) as d:
        generated=regenerate(Path(d))
        if args.write:
            DEST.mkdir(exist_ok=True)
        for p in generated:
            dest=DEST/p.name
            if args.write:
                dest.write_bytes(p.read_bytes())
            else:
                require(p.read_bytes()==dest.read_bytes(),'Regeneration differs for '+p.name)
    print('R4G project checked. Engineering hold.')
