"""UCC28704 single-output cells. Custom magnetics and land patterns are review candidates."""
from pathlib import Path
import uuid,re
import pcbnew as k
import planar as pl
ID='33f61d2f-1d38-5e1d-93f3-fb4059e67918'
uid=lambda s:str(uuid.uuid5(uuid.UUID(ID),'S4/'+s))
rules="""
(rule "Flyback primary switching" (condition "(A.NetName == '/FX*_DRAIN' || A.NetName == '/FX*_CLAMP' || A.NetName == '/AUX1' || A.NetName == '/AUX2' || A.NetName == '/AUX3') && (B.NetName == '/FX*' || B.NetName == '/AUX*')") (constraint clearance (min 2mm)))
(rule "Auxiliary barrier" (condition "(A.NetName == '/FX*' || A.NetName == '/AUX*') && (B.NetName == '/PRI_GND' || B.NetName == '/VHOT' || B.NetName == '/P_12V' || B.NetName == '/BIAS' || B.NetName == '/ISO*' || B.NetName == '/CASE*' || B.NetName == '/SHOT_BUS' || B.NetName == '/P_CAP' || B.NetName == '/KICK')") (constraint clearance (min 8mm)))
(rule "Auxiliary clearance to remote circuits" (condition "(A.NetName == '/FX*' || A.NetName == '/ISO*') && (B.NetName == '/SEC*' || B.NetName == '/BL_*' || B.NetName == '/OUT_P' || B.NetName == '/H_*' || B.NetName == '/S_5V' || B.NetName == '/RECT_P')") (constraint clearance (min 10mm)))
"""
# Body width, height, land dimensions, drill (zero = SMT), numbered offsets.
fp={
 'DBV6':(3.9,3.1,1.2,.6,0,[(-1.15,-.95),(-1.15,0),(-1.15,.95),(1.15,.95),(1.15,0),(1.15,-.95)]),
 'TO220_form':(11.6,9,2.2,2.2,1.25,[(-2.54,2.5),(0,-2.5),(2.54,2.5)]),
 'SMC':(9,6.2,2.4,3.4,0,[(-3.1,0),(3.1,0)]),
 'SMA':(6.5,3.3,1.6,1.9,0,[(-2.1,0),(2.1,0)]),
 'C10':(10.4,10.4,2,2,.95,[(-2.5,0),(2.5,0)]),
 'C8':(8.5,8.5,1.8,1.8,.9,[(-1.75,0),(1.75,0)]),
 'R2512':(7.3,3.6,1.6,3.2,0,[(-2.7,0),(2.7,0)]),
 'RC1206':(4.5,2.3,1.25,1.8,0,[(-1.5,0),(1.5,0)]),
 'RC0805':(3.25,1.75,1.05,1.35,0,[(-1,0),(1,0)])}
names={'U':'NTC VDD DRV CS GND VS','Q':'G D S','T':'Pdot P- Adot A+ Sdot S+ PJ AJ','TX':'Pdot P- Adot A+ Sdot S+ PJ AJ SJ','R':'~ ~','D':'K A','C':'+ -'}
parts=[]
channels=[(267,'VHOT','5.1',1,'15k'),(27,'BIAS','15',3,'16k5'),(334,'P_12V','12',3,'21k9')]
# Input-side placement origins and offsets relative to the original circuit template
dy={1:21,2:-95,3:21}
outs={1:(229,248),2:(76,201),3:(357,248)}

for i,(cx,out,volts,turns,rlo) in enumerate(channels,1):
    g='AUX_RET'; ret='PRI_GND'; raw=f'AUX{i}'
    d,cl,vs,ref,vdd,drv,gate,cs,sh=[f'FX{i}_'+n for n in 'DRAIN CLAMP VS REF VDD DRV GATE CS SH'.split()]
    ac=f'ISO{i}_AC'
    def part(a,j,val,pat,x,y,nets,usd,mpn='HOLD-spec'):
        r=a+str(300+i*20+j)
        xx,yy=cx+x,y+dy[i]
        if a=='T':
            nets=nets+[None]*(2 if i==1 else 3)
            xx,yy=pl.cells[301+i*20][:2]
        if (a=='D' and j==4) or (a=='C' and j>=4):
            xx,yy=outs[i][0]+x,outs[i][1]+y-253
        parts.append((i,r,val,pat,xx,yy,nets,usd,mpn))
    part('T',1,f'300u {pl.cells[301+i*20][3]}:{turns}:4',pl.pattern(301+i*20),0,275,[raw,d,g,ref,ret,ac],8.5,'PL43-GAP-HOLD')
    part('U',1,'UCC28704','DBV6',10,316,[None,vdd,drv,cs,g,vs],1.55,'UCC28704DBVR-1')
    part('Q',1,'600V NMOS','TO220_form',-3,303,[gate,d,sh],1.4,'STP6N60M2')
    part('D',1,'UF 600V','SMA',-8,293,[cl,d],.22,'ES1J')
    part('D',2,'TVS 110V','SMC',-17,293,[cl,raw],.66,'SMCJ110A')
    part('D',3,'UF 600V','SMA',10,293,[vdd,ref],.22,'ES1J')
    part('D',4,'10A 100V','SMC',-8,255,[out,ac],1.25,'SK1010C')
    part('C',1,'10u 200V','C10',-17,305,[raw,g],.83)
    part('C',2,'22u 35V','C8',8,301,[vdd,g],.24)
    part('C',3,'100n 50V','RC0805',6.85,313.1,[vdd,g],.04)
    part('C',4,'470u 25V','C10',2.5,253,[out,ret],.84)
    part('C',5,'470u 25V','C10',15,253,[out,ret],.84)
    part('R',1,'330k','R2512',-15,317,[raw,vdd],.04)
    part('R',2,'10R','RC0805',4,317,[gate,drv],.03)
    part('R',3,'47k','RC0805',-6,311,[gate,sh],.03)
    part('R',4,'0R43 1W','R2512',1,311,[sh,g],.19)
    part('R',5,'150R','RC0805',11,320,[sh,cs],.03)
    part('R',6,'68k','RC0805',17,311,[ref,vs],.03)
    part('R',7,rlo,'RC0805',17,315,[vs,g],.03)
def footprint(p):
    w,h,dx,dy,dr,lands=fp[p]
    attr='through_hole' if dr else 'smd'
    q=f'(footprint "{p}" (version 20241229)(generator "pcbnew")(layer "F.Cu")(attr {attr})\n'
    q+=f'(property "Reference" "REF**" (at 0 {-h/2-1.3})(layer "F.SilkS")(hide yes)(effects(font(size 1 1)(thickness 0.16))))'
    q+=f'(property "Value" "{p}" (at 0 0)(layer "F.Fab")(hide yes)(effects(font(size 1 1)(thickness 0.16))))'
    for l,m,ww in [('F.CrtYd',.15,.05),('F.Fab',0,.1)]:
        q+=f'(fp_rect(start {-w/2-m} {-h/2-m})(end {w/2+m} {h/2+m})(stroke(width {ww})(type default))(fill none)(layer "{l}"))\n'
    for j,(x,y) in enumerate(lands,1):
        typ='thru_hole' if dr else 'smd'
        shape='circle' if dr and j!=1 else 'rect'
        kind=f'(drill {dr})(layers "*.Cu" "*.Mask")' if dr else '(layers "F.Cu" "F.Paste" "F.Mask")'
        q+=f'(pad "{j}" {typ} {shape}(at {x} {y})(size {dx} {dy}){kind})\n'
    if p in ('SMA','SMC','DBV6','C8','C10','T20','TO220_form'):
        x,y=lands[0]
        q+=f'(fp_line(start {x-.5} {y-dy/2-.45})(end {x+.5} {y-dy/2-.45})(stroke(width 0.22)(type default))(layer "F.SilkS"))'
    q+='(model "${KIPRJMOD}/models/Aux-'+p+'.wrl" (offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))'
    return q+')\n'
def model(p):
    # Unqualified review volumes, VRML units of 0.1 inch.
    w,h=fp[p][:2]
    s='#VRML V2.0 utf8\n'
    def shape(geo,z,color):
        nonlocal s
        s+=f'Transform {{ translation 0 0 {z/2.54} children [ Shape {{ appearance Appearance {{material Material {{ diffuseColor {color} }} }} geometry {geo} }} ] }}\n'
    def box(x,y,z,zc,col):
        shape(f'Box {{ size {x/2.54} {y/2.54} {z/2.54} }}',zc,col)
    dark='0.11 0.13 0.16'
    if p=='T20':
        box(27,23,2,1,dark);box(24,21,12,8,'0.86 0.54 0.11');box(26,22,4,16,dark);box(10,22.2,18,9,'0.19 0.2 0.22')
    elif p in ('C8','C10'):
        ht=20 if p=='C10' else 13
        import math
        for z,d,col in [(ht/2,ht,'0.07 0.18 0.24'),(ht,.2,'0.63 0.65 0.67')]:
            v=[f'{(w-.6)*math.cos(j*math.pi/16)/5.08:.5f} {(w-.6)*math.sin(j*math.pi/16)/5.08:.5f} {k*d/5.08:.5f}' for k in [-1,1] for j in range(32)]
            faces=[f'{j} {(j+1)%32} {32+(j+1)%32} {32+j} -1' for j in range(32)]
            faces+=[' '.join(map(str,indices))+' -1' for indices in [range(31,-1,-1),range(32,64)]]
            shape('IndexedFaceSet { solid FALSE coord Coordinate { point [ '+', '.join(v)+' ] } coordIndex [ '+', '.join(faces)+' ] }',z,col)
    elif p=='TO220_form':
        box(10.3,1,19,10,'0.58 0.59 0.63');box(10.4,4.5,10,8,dark)
    else:
        box(.8*w,.85*h,min(2,h*.55),min(1,h*.275),dark)
    return s
def local_lib(root,src):
    for kind,ending in [('sym','kicad_sym'),('fp','pretty')]:
        fn=kind+'-lib-table'
        st=(src/fn).read_text().rstrip()[:-1].replace('Pulse study S2','Pulse study')
        (root/fn).write_text(st+'(lib (name "Aux")(type "KiCad")(uri "$'+'{KIPRJMOD}/Aux.'+ending+'")(options "")(descr "S4 flyback review"))\n)\n')
    for key in pl.cells:pl.make(root,key)
    for p in fp:
        (root/'Aux.pretty'/(p+'.kicad_mod')).write_text(footprint(p))
        (root/'models'/('Aux-'+p+'.wrl')).write_text(model(p))
def pin_positions(a):
    ns=names[a].split()
    m=len(ns)//2 if len(ns)!=3 else 1
    for j,label in enumerate(ns):
        left=j<m
        yield j+1,label,(-1 if left else 1),round((((m if left else len(ns)-m)-1)/2-(j if left else j-m))*5.08,4)
def libsymbol(a,pre):
    h=12.7 if a.startswith('T') else 7.62 if a in 'UTQ' else 2.54
    body=f'(symbol "{pre}{a}_S4"(pin_names(offset 0.7))(exclude_from_sim no)(in_bom yes)(on_board yes)'
    body+=f'(property "Reference" "{a}" (at 0 {h+2.54} 0)(effects(font(size 1.27 1.27))))(property "Value" "{a}_S4"(at 0 {-h-2.54} 0)(effects(font(size 1.27 1.27))))'
    body+=f'(symbol "{a}_S4_1_1"(rectangle(start -7.62 {h})(end 7.62 {-h})(stroke(width 0.25)(type default))(fill(type background)))'
    for j,label,side,y in pin_positions(a):
        typ='passive'
        if a=='U':typ=['input','passive','output','input','passive','input'][j-1]
        body+=f'(pin {typ} line(at {side*12.7} {y} {0 if side<0 else 180})(length 5.08)(name "{label}"(effects(font(size 1.1 1.1))))(number "{j}"(effects(font(size 1 1)))))'
    return body+'))\n'
def make_sheet(root,src):
    s=(src/'PA300ONE_S2.kicad_sch').read_text(encoding='utf8').replace('PA300ONE_S2','PA300ONE_S4')
    s=s.replace('(rev "S2")','(rev "S4")').replace('converter     S2','converter     S4').replace('S2    /    120','S4    /    120')
    s=s.replace('Pin 3 defaults on.  Pin 6 is open for nominal trim.','See sections 20 to 22 for three independent flybacks.').replace('PS3 supplies','Channel 3 supplies')
    s=s.replace('Guard + monitor     S2','Guard + monitor     S4').replace('(text "S2   ', '(text "S4   ')
    s=s.replace('1010 895','1010 1260')
    s,n=re.subn(r'(?m)^(?:\(wire[^\n]*\n\(label[^\n]*\n){2}\(no_connect[^\n]*\n(?:\(wire[^\n]*\n\(label[^\n]*\n){2}\(no_connect[^\n]*\n\(symbol\(lib_id "Full:Converter"[^\n]*\n[^\n]*\n[^\n]*\n','',s)
    assert n==3,n
    (root/'Aux.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+''.join(libsymbol(a,'') for a in names)+')\n')
    s=s.replace('(lib_symbols','(lib_symbols\n'+''.join(libsymbol(a,'Aux:') for a in names),1).rstrip()[:-1]
    def label(x,y,v,size=1.75):
        return f'(text "{v}"(exclude_from_sim no)(at {x} {y} 0)(effects(font(size {size} {size}))(justify left))(uuid "{uid(v+str(x)+str(y))}"))\n'
    for j,(xx,vout,feed) in enumerate([(96,'VHOT   /   5.1 V','AUX1'),(237,'BIAS   /   15 V','AUX2'),(377,'P_12V   /   12 V','AUX3')]):
        s+=label(xx,504,f'{20+j}    /    {feed}    →    {vout}',1.65)
        s+=label(xx,511,f'T{321+20*j}     +     U{321+20*j}     /     See below',1.35)
    for i,(cx,out,volts,turns,_) in enumerate(channels,1):
        top=900+(i-1)*112
        s+=label(20,top,f'{19+i}    /    AUX{i}     +     J{i+8} and J12       |       {out}    {volts} V    /    20 W allocation       |       PRIMARY-SIDE REGULATION     /     HOLD',2.3)
        s+=label(20,top+7,'Transformer pin 1, 3 and 5 are dotted.    P : S : A ratio.    PJ, AJ and SJ are internal winding transitions only.    J12 and PRI_GND must remain separate.    Verify startup, isolation, clamp energy, output ripple and thermal limits.')
        s+=label(20,top+15,'Upper row    /    Transformer, controller, switch, clamps, rectifiers and local bypass.             Lower row    /    Reservoirs, startup, gate network, shunt and VS divider.',1.45)
        for j,(_,r,val,pat,_,_,nets,_,mpn) in enumerate(p for p in parts if p[0]==i):
            x=round(76.2+(j%10)*95.25,3);y=round(round((top+39+(j//10)*37)/1.27)*1.27,3)
            a='TX' if r in ('T341','T361') else r[0];u=uid(r);h=15.24 if a.startswith('T') else 10.16 if a in 'UTQ' else 5.08
            block=f'(symbol(lib_id "Aux:{a}_S4")(at {x} {y} 0)(unit 1)(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)(uuid "{u}")'
            for key,v,off in [('Reference',r,-h),('Value',val,h),('Footprint','Aux:'+pat,0),('MPN',mpn,0)]:
                hide='(hide yes)' if not off else ''
                block+=f'(property "{key}" "{v}"(at {x} {y+off:.5f} 0){hide}(effects(font(size 1.3 1.3))))'
            for m,pin,side,off in pin_positions(a):
                key=r+'-'+str(m);n=nets[m-1];xx=x+side*12.7;yy=y-off;end=xx+side*5.08
                block+=f'(pin "{m}"(uuid "{uid(key)}"))'
                if n is None:s+=f'(no_connect(at {xx:.5f} {yy:.5f})(uuid "{uid(key+"nc")}"))\n'
                else:
                    s+=f'(wire(pts(xy {xx:.5f} {yy:.5f})(xy {end:.5f} {yy:.5f}))(stroke(width 0.2)(type default))(uuid "{uid(key+"w")}"))\n'
                    angle,just=(180,'right') if side<0 else (0,'left')
                    s+=f'(label "{n}"(at {end:.5f} {yy:.5f} {angle})(effects(font(size 1.2 1.2))(justify {just} bottom))(uuid "{uid(key+"l")}"))\n'
            s+=block+f'(instances(project "PA300ONE_S4"(path "/{ID}"(reference "{r}")(unit 1)))))\n'
    assert 'WIRH' not in s
    (root/'PA300ONE_S4.kicad_sch').write_text(s+')\n',encoding='utf8')

def install(root,b,fs,net,route,via,rect,note,pt):
    F,B,I,J=k.F_Cu,k.B_Cu,k.In1_Cu,k.In2_Cu
    for i,r,val,pat,x,y,nets,usd,mpn in parts:
        f=k.FootprintLoad(str(root/'Aux.pretty'),pat)
        f.SetFPID(k.LIB_ID('Aux',pat));f.SetReference(r);f.SetValue(val)
        f.SetPosition(pt(x,y))
        if r.startswith('D') and pat=='SMC' and y==293+dy[i]:f.SetOrientationDegrees(180)
        if r.startswith('T'):f.SetOrientationDegrees(pl.cells[int(r[1:])][2])
        f.SetField('MPN',mpn);f.GetField('MPN').SetVisible(False)
        path=k.KIID_PATH();path.push_back(k.KIID(ID));path.push_back(k.KIID(uid(r)));f.SetPath(path)
        b.Add(f)
        for p in f.Pads():
            j=int(p.GetNumber());n=nets[j-1]
            if n:p.SetNet(net(n))
            else:
                nn=k.NETINFO_ITEM(b,'unconnected-('+r+'-'+names['TX' if r[0]=='T' else 'U'].split()[j-1]+'-Pad'+str(j)+')');b.Add(nn);p.SetNet(nn)
            p.SetPinFunction(names['TX' if r[0]=='T' else r[0]].split()[j-1])
            p.SetPinType(('passive+no_connect' if n is None else 'passive') if r[0]!='U' else ['input+no_connect','passive','output','input','passive','input'][j-1])
    fs['J12'].SetPosition(pt(302,347))
    for i,(cx,out,volts,turns,rlo) in enumerate(channels,1):
        def r(n,l,w,*pts):route(n,l,w,*[(cx+x,y+dy[i]) for x,y in pts])
        def v(n,x,y):via(n,cx+x,y+dy[i])
        g='AUX_RET';ret='PRI_GND';raw=f'AUX{i}'
        d,cl,vs,ref,vdd,drv,gate,cs,sh=[f'FX{i}_'+n for n in 'DRAIN CLAMP VS REF VDD DRV GATE CS SH'.split()]
        ac=f'ISO{i}_AC'
        fs['J'+str(8+i)].SetPosition(pt(cx-19.5,325+dy[i]))
        # Output reservoirs, Kelvin bypass and diode.
        ox,oy=outs[i]
        fs['C'+str(50+i)].SetPosition(pt(ox-17,oy))
        rect(out,F,ox-16.7,oy-7,ox-9.1,oy+4.5,priority=15,clear=.3)
        if i==2:
            rect(out,F,66,194,68.7,200,priority=16,clear=.3)

            rect(out,F,78.5,194,90,200.2,priority=18,clear=.3)
        else:rect(out,F,ox-10,oy-7,ox+14,oy-.8,priority=16,clear=.3)
        if i==2:route(out,F,1.7,(79,198),(76,198))
        route(out,F,1.7,(ox,oy-3),(ox,oy))
        route(out,F,1.7,(ox+12.5,oy-3),(ox+12.5,oy))
        route(ret,F,.9,(ox-18.475,oy),(ox-20,oy));via(ret,ox-20,oy)
        r(raw,F,1,(-19.5,325),(-19.5,305),(-19.5,293))
        r(d,F,1,(-3,293),(-3,300.5))
        r(ref,F,.4,(12.1,293),(16,296.9),(16,311))
        r(raw,F,1,(-19.5,293),(-20.1,293))
        r(raw,F,.4,(-19.5,317),(-17.7,317))
        r(d,F,.7,(-3,293),(-5.9,293))
        r(cl,F,.7,(-13.9,293),(-10.1,293))
        r(vdd,F,.55,(7.9,293),(7.9,299.35),(6.25,301),(6.25,307))
        r(vdd,B,.5,(6.25,301),(6.25,309.25),(2.5,313),(-9,313),(-12,316))
        v(vdd,-12,316);r(vdd,F,.4,(-12.3,317),(-12,316))
        r(vdd,F,.36,(6.25,307),(5.85,307.4),(5.85,313.1),(5.85,315),(6.85,316),(8.85,316))
        r(g,F,.35,(7.85,313.1),(7.85,311.4));v(g,7.85,311.4)
        r(g,F,.35,(11.15,316),(12.6,316));v(g,12.6,316)
        r(g,F,.35,(18,315),(20,315));v(g,20,315)
        r(g,F,.85,(3.7,311),(3.7,308.9));v(g,3.7,308.9)
        r(drv,F,.32,(8.85,316.95),(8.8,317),(5,317))
        r(gate,F,.42,(3,317),(-1,317),(-7,311),(-7,306.96),(-5.54,305.5))
        r(sh,F,.9,(-.46,305.5),(-.46,309.76),(-1.7,311),(-5,311))
        r(sh,F,.35,(-1.7,311),(-1.7,313),(1,315.7))
        v(sh,1,315.7);r(sh,B,.35,(1,315.7),(5.3,320),(8,320))
        v(sh,8,320);r(sh,F,.35,(8,320),(10,320))
        r(cs,F,.3,(12,320),(12,317.8),(11.15,316.95))
        r(vs,F,.32,(18,311),(18,313),(16,315),(15.95,315.05),(11.15,315.05))
        note(cx+1,329+dy[i],f'J{8+i}    +    AUX {i}     /     DC',1.1)
    note(302,352,'J12   RET',1.05)
