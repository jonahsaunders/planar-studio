"""Build R4S as a separate full KiCad project from the checked R4G branch."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from parts import ROOT, require
from guard_board import one, fresh, uid, update_pads, NAME as OLD, DEST as PREV

NAME='PlasmaBridge_R4S'
DEST=ROOT/'R4S'
ISO=('2k2','RC0603FR-072K2L','C114662')
BIAS=('150k','RC0603FR-07150KL','C114660')
FILTER=('1n','GRM1885C1H102JA01D','C77026')
RES='CTRL:R_0603_1608Metric'
# Coordinates in mm on the drawing. Numbers include the cloned passive terminals.
ADD={
    'R152':('R39',(266.8,211.65),ISO,('SENSE_A','OV_A')),
    'R153':('R39',(266.8,170.65),ISO,('SENSE_B','OV_B')),
    'R154':('R35',(265.4,214.05),BIAS,('S_5V','OV_A')),
    'R155':('R35',(265.4,173.05),BIAS,('S_5V','OV_B'))}
MOVE={'C211':(263.75,214.05),'C212':(263.75,173.05)}
PINS={'C211':{'1':'OV_A'},'C212':{'1':'OV_B'},'U101':{'4':'OV_A'},'U102':{'4':'OV_B'}}


def values(s,data):
    for field,new in zip(('Value','MPN','LCSC'),data):
        s,n=re.subn(r'\(property "'+field+'" "[^"]*"',f'(property "{field}" "{new}"',s)
        require(n==1,field+' count')
    return s


def resistor(s,ref,src,point,fields):
    at=s.index(f'(property "Reference" "{src}"')
    i=s.rindex('\n(symbol\n',0,at)
    j=s.index('\n\t)',at)+3
    obj=s[i:j]
    x,y=map(float,re.search(r'\(at ([\d.]+) ([\d.]+) ',obj).groups())
    def translate(m):
        return f'(at {float(m[1])-x+point[0]:.5f} {float(m[2])-y+point[1]:.5f} '
    obj=re.sub(r'\(at ([\d.]+) ([\d.]+) ',translate,obj)
    obj=re.sub(r'\(property "Footprint" "[^"]*"',f'(property "Footprint" "{RES}"',obj)
    obj=values(obj,fields).replace('"'+src+'"','"'+ref+'"')
    return fresh(obj,ref)


def schematic(s):
    s=s.replace('two independent 325 V thresholds','two guarded inputs   /   325 V ceiling')
    extra=[]
    def wire(key,x,y,u,v):
        extra.append(f'(wire (pts(xy {x} {y})(xy {u} {v}))(stroke(width 0.18)(type default))(uuid "{uid(key)}"))')
    def label(key,text,x,y):
        extra.append(f'(label "{text}"(at {x} {y} 0)(effects(font(size 1.2 1.2))(justify left bottom))(uuid "{uid(key)}"))')
    for index,(ch,y,old_x,cap) in enumerate((('A',53.34,'680.72000','C211'),('B',99.06,'803.91000','C212'))):
        series,pull='R'+str(152+index),'R'+str(154+index)
        # A horizontal Guard:R uses pin 1 on the left as verified on R106.
        extra.append(resistor(s,series,'R106',(760.73,y),ISO))
        s=one(s,f'(xy 751.84 {y}) (xy 772.16 {y})',f'(xy 751.84 {y}) (xy 758.19 {y})')
        s=s.replace(f"751.84 {y})",f"748.03 {y})").replace(f"at 751.84 {y} 0)",f"at 748.03 {y} 0)")
        wire(series+'far',763.27,y,772.16,y)
        label(series+'tap','OV_'+ch,763.27,y)
        s=one(s,f'(label "SENSE_{ch}"(at {old_x}',f'(label "OV_{ch}"(at {old_x}')
        start=s.index(f'(property "Reference" "{cap}"')
        end=s.index('(pin "1"',start)
        s=s[:start]+values(s[start:end],FILTER)+s[end:]
        # Separate bias connection on the S domain, with no wire to primary logic.
        x=895.35+index*53.34
        extra.append(resistor(s,pull,'R107',(round(x,2),861.06),BIAS))
        for net,a,b in [('S_5V',858.52,853.44),('OV_'+ch,863.6,868.68)]:
            wire(pull+net+'w',round(x,2),a,round(x,2),b)
            label(pull+net+'l',net,round(x,2),b)
    extra.append(f'(text "R4S    /    Comparator bias"(exclude_from_sim no)(at 873.76 844 0)(effects(font(size 1.7 1.7))(justify left))(uuid "{uid("senseTitle")}"))')
    return s[:s.rindex(')')]+'\n'.join(extra)+'\n)\n'


def routing():
    output=[]
    for channel,offset in [('A',0),('B',41)]:
        def chain(net,*points):
            for a,b in zip(points,points[1:]):
                output.append((net,(a[0],round(a[1]-offset,5),b[0],round(b[1]-offset,5))))
        def via(net,x,y):
            output.append((net,(x,round(y-offset,5))))
        clean='OV_'+channel
        chain('SENSE_'+channel,(268,210),(268,211.275),(267.625,211.65))
        chain(clean,(265.975,211.65),(265.325,211),(264.1375,211),(264.1375,212.8875),(263.75,213.275))
        chain(clean,(265.975,211.65),(265.975,212.65),(265.4,213.225))
        chain('SEC_GND',(263.75,214.825),(263.75,216.1))
        via('SEC_GND',263.75,216.1)
        chain('S_5V',(265.4,214.875),(265.4,216.15))
        via('S_5V',265.4,216.15)
    return output


def copper(s):
    chunks=s.split('\n\t(footprint "')
    fps={re.search(r'\(property "Reference" "([^"]+)"',piece)[1]:i for i,piece in enumerate(chunks[1:],1)}
    def position(obj,x,y):
        return re.sub(r'\(at [\d.]+ [\d.]+ ',f'(at {x} {y} ',obj,count=1)
    def refpos(obj,x,y):
        return re.sub(r'(\(property "Reference" "[^"]+"\s+)\(at [^)]+\)',rf'\1(at {x} {y} 0)',obj,count=1)
    extra=[]
    for ref,(src,(x,y),parts,pins) in ADD.items():
        obj=chunks[fps[src]]
        obj=obj[:obj.index('\n\t)')+3]
        obj=position(obj,x,y)
        obj=refpos(obj,-5.75,-1.5) if src=='R39' else refpos(obj,-1,7.15)
        if src=='R35':
            start=obj.index('(property "Reference"')
            stop=obj.index('(property "Value"',start)
            obj=obj[:start]+one(obj[start:stop],'(hide yes)','')+obj[stop:]
        obj=fresh(values(obj,parts).replace('"'+src+'"','"'+ref+'"'),ref)
        obj=re.sub(r'\(path "(/[^/]+/)([^"]+)"\)',lambda m:'(path "'+m[1]+uid(ref+m[2])+'")',obj)
        extra.append(update_pads(obj,dict(zip(('1','2'),pins)),ref))
    for ref,changes in PINS.items():
        obj=update_pads(chunks[fps[ref]],changes,ref)
        if ref in MOVE:
            obj=refpos(position(values(obj,FILTER),*MOVE[ref]),-0.31,5.55)
        else:
            obj=refpos(obj,-4.8,2.15)
        chunks[fps[ref]]=obj
    s='\n\t(footprint "'.join(chunks[:1]+extra+chunks[1:])
    removed=[]
    def remove(m):
        b=m[0]
        name=re.search(r'\(net "([^"]*)"',b)
        if not name or name[1] not in ('/SEC_GND','/SENSE_A','/SENSE_B'):
            return b
        point=re.search(r'\((?:at|start) ([\d.]+) ([\d.]+)\)',b)
        if not point:
            return b
        x,y=map(float,point.groups())
        if (name[1]=='/SEC_GND' and x==270.75 and y in (214.775,216.325,173.775,175.325)) or (
            name[1]!='/SEC_GND' and (x in (265.25,270.525) or
            (x==268 and ('(end 265.25 ' in b or '(end 270.525 ' in b)))):
            removed.append(b)
            return ''
        return b
    s=re.sub(r'\n\t\((?:segment|via)\n.*?\n\t\)',remove,s,flags=re.S)
    require(len(removed)==12,'Prior sense traces '+str(len(removed)))
    items=[]
    for net,pts in routing():
        token=uid(('R4S',net,pts))
        if len(pts)==2:
            x,y=pts
            items.append(f'(via (at {x} {y})(size 0.85)(drill 0.4)(layers "F.Cu" "B.Cu")(net "/{net}")(uuid "{token}"))')
        else:
            x,y,u,v=pts
            items.append(f'(segment(start {x} {y})(end {u} {v})(width 0.24)(layer "F.Cu")(net "/{net}")(uuid "{token}"))')
    return s.replace('\n\t(segment','\n\t'+'\n\t'.join(items)+'\n\t(segment',1)


def rules(s):
    for ch in 'AB':
        s,n=re.subn(r"([AB]\.NetName) == '/SENSE_"+ch+"'",
                    lambda m:"("+m[0]+" || "+m[1]+" == '/OV_"+ch+"')",s)
        require(n>=5,'Sense rule coverage '+ch)
    return s


def project(folder):
    folder.mkdir(exist_ok=True)
    files=[]
    for ext,transform in [('sch',schematic),('pcb',copper),('dru',rules),('pro',str)]:
        data=(PREV/(OLD+'.kicad_'+ext)).read_text().replace('R4G','R4S')
        out=folder/(NAME+'.kicad_'+ext)
        out.write_text(transform(data))
        files.append(out)
    for file in ('fp-lib-table','sym-lib-table','.backplane.json'):
        out=folder/file
        out.write_text((PREV/file).read_text().replace('R4G','R4S'))
        files.append(out)
    return files


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory(dir=ROOT) as tmp:
        folder=Path(tmp)
        files=project(folder)
        for source,opts in [(files[0],['sch','erc']), (files[1],['pcb','drc','--save-board','--refill-zones','--schematic-parity'])]:
            subprocess.run(['kicad-cli',*opts,'--severity-all','--exit-code-violations',
                            '-o',folder/'checks.txt',source],check=True)
        for f in files:
            dest=DEST/f.name
            if args.write:
                DEST.mkdir(exist_ok=True)
                shutil.copyfile(f,dest)
            else:
                require(f.read_bytes()==dest.read_bytes(),'Stale R4S file '+f.name)
    print('R4S CAD checked. HOLD.')
