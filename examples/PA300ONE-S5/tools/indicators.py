"""Passive power indication, local paired probe lands and electrical schematic."""
from pathlib import Path
import json,re,uuid
import pcbnew as k
ROOT_ID='33f61d2f-1d38-5e1d-93f3-fb4059e67918'
uid=lambda s:str(uuid.uuid5(uuid.UUID(ROOT_ID),'S5/service/'+str(s)))
# Net, local reference, x at positive land, y, legend, ohms
channels=[
    ('VLOGIC','DGND',21,103,'3V3 LOGIC',1000),
    ('VHOT','PRI_GND',255,247,'5V1 HOT',1000),
    ('BIAS','PRI_GND',66,215,'15V BIAS',10000),
    ('P_12V','PRI_GND',311,247,'12V PILOT',10000)]
led='APT1608LSECK/J3-PRV'
rf={1000:'0805W8F1001T5E',10000:'0805W8F1002T5E'}
items={}
def point(n,x,y,net):
    items['TP'+str(n)]=('Pad',net,'Service:Probe_1p6',x,y,0,[net],'')
point(9,5.3,20.8,'VBUS')
point(10,10.8,20.8,'DGND')
for i,(n,g,x,y,tag,ohms) in enumerate(channels):
    a=401+i;mid='PWRLED_'+str(a)
    point(11+i*2,x,y,n);point(12+i*2,x+16,y,g)
    items['R'+str(a)]=('Res',str(ohms//1000)+'k','PA:R_0805_2012Metric',x+5.5,y,0,[n,mid],rf[ohms])
    items['D'+str(a)]=('Lamp',led,'CTRL:LED_0603_1608Metric',x+10.5,y,180,[g,mid],led)

def symbol(kind,prefix):
    ref={'Pad':'TP','Lamp':'D','Res':'R'}[kind]
    q=[f'(symbol "{prefix}{kind}"(pin_names(hide yes))(pin_numbers(hide yes))(exclude_from_sim no)(in_bom {"no" if kind=="Pad" else "yes"})(on_board yes)']
    for fld,v,y in [('Reference',ref,4),('Value',kind,-4)]:q.append(f'(property "{fld}" "{v}"(at 0 {y} 0)(effects(font(size 1.27 1.27))))')
    q.append(f'(symbol "{kind}_0_1"')
    def poly(coords,fill='none'):
        q.append('(polyline(pts'+''.join(f'(xy {a} {c})' for a,c in coords)+f')(stroke(width 0.3)(type default))(fill(type {fill})))')
    if kind=='Res':poly([(-3.81,-1.27),(3.81,-1.27),(3.81,1.27),(-3.81,1.27),(-3.81,-1.27)])
    if kind=='Lamp':
        poly([(-2.54,2.54),(-2.54,-2.54),(2.54,0),(-2.54,2.54)])
        poly([(2.54,-2.54),(2.54,2.54)])
        for x in (-1.27,1.27):
            poly([(x,2.54),(x+1.905,4.445)])
            poly([(x+1.905,4.445),(x+1.7,3.3),(x+.76,4.24),(x+1.905,4.445)],'outline')
    if kind=='Pad':q.append('(circle(center 0 0)(radius 1.27)(stroke(width 0.35)(type default))(fill(type none)))')
    q.append(f')(symbol "{kind}_1_1"')
    pins={'Pad':[(1,'TP',-1,1.27)],'Res':[(1,'~',-1,3.81),(2,'~',1,3.81)],'Lamp':[(1,'K',1,2.54),(2,'A',-1,2.54)]}
    for no,name,side,body in pins[kind]:
        q.append(f'(pin passive line(at {7.62*side} 0 {0 if side<0 else 180})(length {7.62-body:.5f})(name "{name}"(effects(font(size 1.1 1.1))))(number "{no}"(effects(font(size 1.1 1.1)))))')
    return ''.join(q)+'))\n'
def make(root,src):
    mod=root/'Service.pretty';mod.mkdir(exist_ok=True)
    (mod/'Probe_1p6.kicad_mod').write_text('''(footprint "Probe_1p6"(version 20260206)(generator "pcbnew")(layer "F.Cu")
(attr smd exclude_from_pos_files exclude_from_bom)
(fp_circle(center 0 0)(end 1.21 0)(stroke(width 0.18)(type default))(fill no)(layer "F.SilkS"))
(fp_circle(center 0 0)(end 1.50 0)(stroke(width 0.05)(type default))(fill no)(layer "F.CrtYd"))
(pad "1" smd circle(at 0 0)(size 1.6 1.6)(layers "F.Cu" "F.Mask")(solder_mask_margin 0.05)))\n''')
    for t,ext in [('sym','kicad_sym'),('fp','pretty')]:
        name=t+'-lib-table';q=(src/name).read_text().rstrip()[:-1]
        (root/name).write_text(q+'(lib (name "Service")(type "KiCad")(uri "${KIPRJMOD}/Service.'+ext+'")(options "")(descr "S5 local indicators"))\n)\n')
    symbols=lambda p:''.join(symbol(m,p) for m in ('Res','Lamp','Pad'))
    (root/'Service.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+symbols('')+')\n')
    s=(src/'PA300ONE_S4.kicad_sch').read_text(encoding='utf8').replace('PA300ONE_S4','PA300ONE_S5')
    s=s.replace('(rev "S4")','(rev "S5")').replace('1010 1260','1010 1350')
    s=re.sub(r'(\(text "[^"\n]*)\bS4\b',r'\g<1>S5',s)
    s=s.replace('(lib_symbols','(lib_symbols\n'+symbols('Service:'),1).rstrip()[:-1]
    add=json.loads((src/'additions.json').read_text())
    for r in ('C323','C343','C363'):
        s,cnt=re.subn(r'(\(property "Reference" "'+r+r'"[^\n]*?\(property "MPN" ")HOLD-spec"',r'\g<1>CL21B104KBCNNNC"',s)
        assert cnt==1
        add[r]['mpn']='CL21B104KBCNNNC'
    def note(x,y,msg,h):
        return f'(text "{msg}"(exclude_from_sim no)(at {x} {y} 0)(effects(font(size {h} {h}))(justify left))(uuid "{uid(msg+str(x))}"))\n'
    def pinpart(r,x,y):
        kind,val,fp,_,_,_,nets,mpn=items[r]
        add[r]=dict(nets=nets,footprint=fp,mpn=mpn,value=val)
        a=f'(symbol(lib_id "Service:{kind}")(at {x} {y} 0)(unit 1)(exclude_from_sim no)(in_bom {"no" if kind=="Pad" else "yes"})(on_board yes)(dnp no)(uuid "{uid(r)}")'
        for key,v,off in [('Reference',r,-7.62),('Value',val,6.35),('Footprint',fp,0),('MPN',mpn,0)]:
            if not v:continue
            a+=f'(property "{key}" "{v}"(at {x} {y+off:.5f} 0)'+('(hide yes)' if off==0 else '')+'(effects(font(size 1.4 1.4))))'
        a+=''.join(f'(pin "{j+1}"(uuid "{uid(r+str(j))}"))' for j in range(len(nets)))
        return a+f'(instances(project "PA300ONE_S5"(path "/{ROOT_ID}"(reference "{r}")(unit 1)))))\n'
    def wire(x,y,u,n=None):
        key=f'{x} {y} {u}'
        q=f'(wire(pts(xy {x:.5f} {y})(xy {u:.5f} {y}))(stroke(width 0.2)(type default))(uuid "{uid(key)}"))\n'
        if n:
            side,ang=('left',0) if u>x else ('right',180)
            q+=f'(label "{n}"(at {u:.5f} {y} {ang})(effects(font(size 1.27 1.27))(justify {side} bottom))(uuid "{uid(key+"l")}"))\n'
        return q
    s+=note(20,1237,'23    /    RAIL INDICATION AND LOCAL PROBE PAIRS     •     Power presence only. Dark does not indicate discharge.',2.3)
    s+=note(20,1246,'TP9–TP12 are referenced to DGND. TP13–TP18 are primary-referenced and may be hazardous relative to earth. No common return between these groups.',1.8)
    for j,(n,g,_,_,tag,res) in enumerate([('VBUS','DGND',0,0,'USB INPUT',0)]+channels):
        x=round(58.42+195.58*j,2)
        s+=note(x-35,1261,tag+'    /    '+g,1.8)
        if j:
            y=1280.16
            s+=pinpart('R'+str(400+j),x,y)+pinpart('D'+str(400+j),x+66.04,y)
            s+=wire(x-7.62,y,x-20.32,n)+wire(x+73.66,y,x+86.36,g)
            s+=wire(x+7.62,y,x+35.56,'PWRLED_'+str(400+j))+wire(x+35.56,y,x+58.42)
        for idx,net in enumerate([n,g]):
            y=1310.64;xx=x+idx*66.04
            s+=pinpart('TP'+str(9+2*j+idx),xx,y)+wire(xx-7.62,y,xx-20.32,net)
    (root/'additions.json').write_text(json.dumps(add,indent=2)+'\n')
    (root/'PA300ONE_S5.kicad_sch').write_text(s+')\n',encoding='utf8')

def install(root,b,fs,net,route,via,pt):
    for r,(kind,val,fp,x,y,ang,nets,mpn) in items.items():
        lib,ident=fp.split(':')
        f=k.FootprintLoad(str(root/(lib+'.pretty')),ident)
        f.SetFPID(k.LIB_ID(lib,ident));f.SetPosition(pt(x,y));f.SetOrientationDegrees(ang)
        f.SetReference(r);f.SetValue(val)
        f.Reference().SetVisible(False);f.Value().SetVisible(False)
        if mpn:
            f.SetField('MPN',mpn);f.GetField('MPN').SetVisible(False)
        path=k.KIID_PATH();path.push_back(k.KIID(ROOT_ID));path.push_back(k.KIID(uid(r)));f.SetPath(path)
        b.Add(f);fs[r]=f
        for pad in f.Pads():
            j=int(pad.GetNumber())-1;pad.SetNet(net(nets[j]));pad.SetPinType('passive')
            pad.SetPinFunction({'Lamp':['K','A'],'Pad':['TP'],'Res':['~','~']}[kind][j])
    for r in ('C323','C343','C363'):fs[r].SetField('MPN','CL21B104KBCNNNC')
    F=k.F_Cu
    for i,(n,g,x,y,tag,_) in enumerate(channels):
        route(n,F,.33,(x,y),(x+4.5875,y))
        route('PWRLED_'+str(i+401),F,.33,(x+6.4125,y),(x+9.7125,y))
        route(g,F,.36,(x+11.2875,y),(x+16,y),(x+16,y-1.85))
        via(g,x+16,y-1.85)
    route('VLOGIC',F,.33,(21,103),(21,108),(24,111),(32,111),(34.5,113.5),(34.5,115.25))
    route('VBUS',F,.32,(5.3,20.8),(5.3,30.15))
    route('DGND',F,.32,(10.8,20.8),(10.8,26.6));via('DGND',10.8,26.6)
    route('VHOT',F,.42,(241.5,245),(245,241.5),(249.5,241.5),(255,247))
    route('P_12V',F,.42,(341.475,248),(341.475,242.475),(339,240),(318,240),(311,247))
    route('BIAS',F,.42,(60.475,201),(60.475,209.475),(66,215))
    route('PRI_GND',F,.36,(82,215),(88,215));via('PRI_GND',88,215)
