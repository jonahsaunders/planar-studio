"""Project symbols, drawn in the MicroLidar / SpaceGaN manner: one outline, port-ordered pins, small US passives."""
from sx import Q,dump
U=2.54
SYM={}
def st(w=0.254): return ['stroke',['width',w],['type','default']]
def pl(*pts,w=0.254,fill='none'): return ['polyline',['pts']+[['xy',round(x,3),round(y,3)] for x,y in pts],st(w),['fill',['type',fill]]]
def rect(x0,y0,x1,y1,w=0.254,fill='background'): return ['rectangle',['start',x0,y0],['end',x1,y1],st(w),['fill',['type',fill]]]
def circ(x,y,r,w=0.254,fill='none'): return ['circle',['center',x,y],['radius',r],st(w),['fill',['type',fill]]]
def arc(a,b,c,w=0.254): return ['arc',['start',*a],['mid',*b],['end',*c],st(w),['fill',['type','none']]]
def txt(t,x,y,s=1.0): return ['text',Q(t),['at',x,y,0],['effects',['font',['size',s,s]]]]
def sym(name,pre,pins,gfx,ref=(2.0,1.0,'left'),val=(2.0,-1.0,'left'),names=False,nums=False,power=False,off=0.762,units=None):
    SYM[name]=dict(name=name,pre=pre,pins=pins,gfx=gfx,ref=ref,val=val,names=names,nums=nums,power=power,off=off,units=units)
def p2(l): return [('1','',0,U,270,l,'passive'),('2','',0,-U,90,l,'passive')]
z=0.381
sym('R','R',p2(1.016),[pl((0,1.524),(z*2.6,1.27),(-z*2.6,0.762),(z*2.6,0.254),(-z*2.6,-0.254),(z*2.6,-0.762),(-z*2.6,-1.27),(0,-1.524),w=0.2)])
sym('C','C',p2(2.032),[pl((-1.524,0.508),(1.524,0.508),w=0.3),pl((-1.524,-0.508),(1.524,-0.508),w=0.3)])
sym('CP','C',p2(2.032),[pl((-1.524,0.508),(1.524,0.508),w=0.3),arc((1.524,-0.889),(0,-0.508),(-1.524,-0.889),w=0.3),pl((-1.27,1.524),(-0.762,1.524),w=0.15),pl((-1.016,1.27),(-1.016,1.778),w=0.15)])
sym('L','L',p2(0.508),[arc((0,y),(0.508,y-0.508),(0,y-1.016),w=0.2) for y in (2.032,1.016,0,-1.016)])
dg=[pl((-1.016,-0.762),(1.016,-0.762),(0,0.762),(-1.016,-0.762),w=0.254),pl((-1.016,0.762),(1.016,0.762),w=0.254)]
sym('D','D',[('1','K',0,U,270,1.778,'passive'),('2','A',0,-U,90,1.778,'passive')],dg)
sym('LED','D',[('1','K',0,U,270,1.778,'passive'),('2','A',0,-U,90,1.778,'passive')],dg+[pl((1.27,0.254),(2.032,1.016),w=0.15),pl((1.27,-0.508),(2.032,0.254),w=0.15)],ref=(2.6,1.0,'left'),val=(2.6,-1.0,'left'))
sym('FUSE','F',p2(1.016),[rect(-0.7,1.524,0.7,-1.524,fill='none'),pl((0,1.524),(0,-1.524),w=0.15)])
sym('NTC','RT',p2(1.016),[rect(-0.762,1.524,0.762,-1.524,fill='none'),pl((-1.6,-1.2),(-1.2,-1.2),(1.4,1.4),w=0.2),txt('-t',2.0,-1.9,0.8)],ref=(2.4,1.0,'left'),val=(2.4,-0.9,'left'))
mos=[pl((-1.27,1.9),(-1.27,-1.9)),pl((-0.6,2.1),(-0.6,1.0)),pl((-0.6,0.55),(-0.6,-0.55)),pl((-0.6,-1.0),(-0.6,-2.1)),pl((-0.6,1.55),(1.27,1.55),(1.27,U)),pl((-0.6,-1.55),(1.27,-1.55),(1.27,-U)),pl((-0.6,0),(1.27,0),(1.27,-1.55)),pl((-0.6,0),(0.2,0.4),(0.2,-0.4),(-0.6,0),fill='outline'),
     pl((1.27,1.55),(2.3,1.55),(2.3,-1.55),(1.27,-1.55),w=0.15),pl((1.9,-0.4),(2.7,-0.4),(2.3,0.4),(1.9,-0.4),w=0.15,fill='outline'),pl((1.9,0.4),(2.7,0.4),w=0.15)]
sym('NMOS3','Q',[('1','G',-2*U,0,0,2*U-1.27,'input'),('3','D',U/2,2*U,270,U,'passive'),('2','S',U/2,-2*U,90,U,'passive')],mos,ref=(3.6,1.0,'left'),val=(3.6,-1.0,'left'))
def dd(x,y): return [pl((x-0.7,y-0.5),(x+0.7,y-0.5),(x,y+0.6),(x-0.7,y-0.5),w=0.2),pl((x-0.7,y+0.6),(x+0.7,y+0.6),w=0.2)]
def coil(x,y0,n,s,r=0.635): return [arc((x,y0-2*r*i),(x+s*r,y0-2*r*i-r),(x,y0-2*r*(i+1)),w=0.25) for i in range(n)]
sym('XFMR','T',[('1','P1',-3*U,2*U,0,U,'passive'),('2','P2',-3*U,-2*U,0,U,'passive'),('3','S1',3*U,2*U,180,U,'passive'),('4','S2',3*U,-2*U,180,U,'passive')],
    [rect(-2*U,3*U,2*U,-3*U)]+[pl((-2*U,2*U),(-2.6,2*U),(-2.6,2.54),w=0.25),pl((-2*U,-2*U),(-2.6,-2*U),(-2.6,-2.54),w=0.25),pl((2*U,2*U),(2.6,2*U),(2.6,2.54),w=0.25),pl((2*U,-2*U),(2.6,-2*U),(2.6,-2.54),w=0.25)]+coil(-2.6,2.54,4,1)+coil(2.6,2.54,4,-1)+[pl((-0.5,3.6),(-0.5,-3.6),w=0.3),pl((0.5,3.6),(0.5,-3.6),w=0.3),circ(-3.6,3.6,0.3,fill='outline'),circ(3.6,3.6,0.3,fill='outline'),txt('6T',-3.7,0,1.2),txt('8T',3.6,0,1.2)],ref=(0,4.6*U,None),val=(0,3.7*U,None),nums=True)
sym('CT','T',[('8','8',-U*2,U*2,270,U,'passive'),('7','7',-U*2,-U*2,90,U,'passive'),('1','1',2*U,U,180,U,'passive'),('3','3',2*U,-U,180,U,'passive'),('2','NC',0,-U*3,90,0,'no_connect'),('4','NC',0,-U*3,90,0,'no_connect'),('5','NC',0,-U*3,90,0,'no_connect'),('6','NC',0,-U*3,90,0,'no_connect')],
    [pl((-U*2,U),(-U*2,-U),w=0.3),pl((-1.2,2.3),(-1.2,-2.3),w=0.3),pl((-0.6,2.3),(-0.6,-2.3),w=0.3),pl((U,U),(0.4,U),(0.4,1.905),w=0.25),pl((U,-U),(0.4,-U),(0.4,-1.905),w=0.25)]+coil(0.4,1.905,3,-1)+[circ(-4.0,2.2,0.25,fill='outline'),circ(1.4,1.7,0.25,fill='outline')],ref=(0.2,4.6,'left'),val=(0.2,-4.4,'left'),nums=True)
sym('TP','TP',[('1','1',0,0,90,U*0.6,'passive')],[circ(0,2.3,0.762)],ref=(0,4.1,None),val=(1.2,2.3,'left'))
sym('HOLE','H',[],[circ(0,0,1.4),circ(0,0,0.8)],ref=(2.2,0.9,'left'),val=(2.2,-0.9,'left'))
def ic(name,pre,left,right,w,top=None,typ={}):
    """left/right: list of (num,name) or None (gap); one grid row each, top aligned"""
    n=max(len(left),len(right));h=(n+1)*U;y0=round(n/2)*U;pins=[]
    y0=(n//2)*U
    for side,L,x,a in ((0,left,-(w/2+1)*U,0),(1,right,(w/2+1)*U,180)):
        for i,e in enumerate(L):
            if not e: continue
            num,nm=e[0],e[1];t=e[2] if len(e)>2 else 'passive'
            for k in str(num).split(','): pins.append((k,nm,x,y0-i*U,a,U,t))
    sym(name,pre,pins,[rect(-w/2*U,y0+U,w/2*U,y0-n*U)],ref=(0,y0+U+3.1,None),val=(0,y0+U+1.2,None),names=True,nums=True)
NCt='no_connect';PI='power_in';PO='power_out'
ic('UCC21520','U',[(1,'INA','input'),None,(2,'INB','input'),None,(5,'DIS','input'),None,None,(6,'DT'),None,None,None,None,None,(3,'VCCI',PI),(8,'VCCI',PI),None,None,None,(4,'GND',PI),None,None,None,(7,'NC',NCt)],[(15,'OUTA','output'),None,None,None,(16,'VDDA'),None,None,None,(14,'VSSA'),None,(13,'NC',NCt),(12,'NC',NCt),None,(11,'VDDB',PI),None,None,None,None,None,(10,'OUTB','output'),None,None,(9,'VSSB',PI)],8)
def rows(d):
    L=[None]*(max(d)+1)
    for k,v in d.items(): L[k]=v
    return L
ic('UC3846','U',rows({0:(4,'C/S+','input'),2:(3,'C/S-','input'),5:(5,'E/A+','input'),8:(6,'E/A-','input'),11:(7,'COMP','output'),15:(1,'C/L SS'),18:(16,'SHDN','input')}),rows({0:(15,'VIN',PI),1:(13,'VC',PI),4:(2,'VREF',PO),11:(11,'A OUT','output'),14:(14,'B OUT','output'),18:(8,'CT'),22:(9,'RT'),23:(10,'SYNC',NCt),25:(12,'GND',PI)}),10)
def amp(name,plus,minus,out,vp,vn):
    sym(name,'U',[(plus,'+',-3*U,U,0,U,'input'),(minus,'-',-3*U,-U,0,U,'input'),(out,'',3*U,0,180,U,'output'),(vp,'V+',0,3*U,270,1.75*U,'power_in'),(vn,'V-',0,-3*U,90,1.75*U,'power_in')],[pl((-2*U,2.4*U),(2*U,0),(-2*U,-2.4*U),(-2*U,2.4*U),fill='background'),txt('+',-1.5*U,U,1.3),txt('-',-1.5*U,-U,1.5)],ref=(1.6,2.6*U,'left'),val=(1.6,1.9*U,'left'),nums=True)
amp('INA180','3','4','1','5','2')
sym('MOV','RV',p2(1.016),[rect(-0.762,1.524,0.762,-1.524,fill='none'),pl((-1.6,-1.2),(-1.2,-1.2),(1.4,1.4),w=0.2),txt('U',-1.9,0.9,0.8)],ref=(2.4,1.0,'left'),val=(2.4,-0.9,'left'))
sym('POT','RV',[('3','CW',0,U,270,1.016,'passive'),('1','CCW',0,-U,90,1.016,'passive'),('2','W',-2*U,0,0,U,'passive')],
    [pl((0,1.524),(z*2.6,1.27),(-z*2.6,0.762),(z*2.6,0.254),(-z*2.6,-0.254),(z*2.6,-0.762),(-z*2.6,-1.27),(0,-1.524),w=0.2),pl((-U,0),(-1.2,0),w=0.2),pl((-1.9,0.45),(-1.2,0),(-1.9,-0.45),(-1.9,0.45),w=0.15,fill='outline')],ref=(2.0,1.0,'left'),val=(2.0,-1.0,'left'))
sym('TL431','U',[('2','K',0,2*U,270,U,'passive'),('1','REF',-2*U,0,0,U,'passive'),('3','A',0,-2*U,90,U,'passive')],
    [pl((-1.27,-1.0),(1.27,-1.0),(0,1.0),(-1.27,-1.0),w=0.254,fill='background'),pl((-1.7,0.5),(-1.27,1.0),(1.27,1.0),(1.7,1.5),w=0.254),pl((0,1.0),(0,U),w=0.2),pl((0,-1.0),(0,-U),w=0.2),pl((-U,0),(-0.65,0),w=0.2)],ref=(2.6,1.0,'left'),val=(2.6,-1.0,'left'))
sym('OPTO','U',[('1','A',-4*U,U,0,U,'passive'),('2','K',-4*U,-U,0,U,'passive'),('4','C',4*U,U,180,U,'passive'),('3','E',4*U,-U,180,U,'passive')],
    [rect(-3*U,2*U,3*U,-2*U),pl((-3*U,U),(-3.6,U),(-3.6,0.9),w=0.2),pl((-3*U,-U),(-3.6,-U),(-3.6,-0.7),w=0.2),pl((-4.7,0.9),(-2.5,0.9),(-3.6,-0.7),(-4.7,0.9),w=0.25),pl((-4.7,-0.7),(-2.5,-0.7),w=0.25),
     pl((-1.6,0.7),(0.2,0.7),w=0.15),pl((-0.4,1.0),(0.2,0.7),(-0.4,0.4),w=0.15),pl((-1.6,-0.4),(0.2,-0.4),w=0.15),pl((-0.4,-0.1),(0.2,-0.4),(-0.4,-0.7),w=0.15),
     pl((2.0,1.6),(2.0,-1.6),w=0.4),pl((2.0,0.6),(4.2,U),(3*U,U),w=0.2),pl((2.0,-0.6),(4.2,-U),(3*U,-U),w=0.2),pl((3.9,-2.3),(3.0,-2.0),(3.5,-1.4),(3.9,-2.3),w=0.15,fill='outline')],ref=(0,2*U+3.1,None),val=(0,2*U+1.2,None),nums=True)
def dsym(x,y,a):
    import math
    c,s_=math.cos(math.radians(a)),math.sin(math.radians(a));f=lambda p:(x+p[0]*c-p[1]*s_,y+p[0]*s_+p[1]*c);return [pl(*map(f,[(-0.8,-0.7),(0.8,-0.7),(0,0.7),(-0.8,-0.7)]),w=0.2),pl(*map(f,[(-0.8,0.7),(0.8,0.7)]),w=0.2)]
sym('BRIDGE','BR',[('3','~',0,4*U,270,U,'passive'),('2','~',0,-4*U,90,U,'passive'),('4','+',4*U,0,180,U,'passive'),('1','-',-4*U,0,0,U,'passive')],
    [pl((0,3*U),(3*U,0),(0,-3*U),(-3*U,0),(0,3*U),w=0.2),txt('+',5.2,1.2,1.6),txt('-',-5.2,1.2,1.8)]+dsym(-3.81,3.81,-45)+dsym(3.81,3.81,-135)+dsym(-3.81,-3.81,-135)+dsym(3.81,-3.81,-45),ref=(4.6,8.6,'left'),val=(4.6,6.6,'left'),nums=True)
sym('NMOS','Q',[('1','G',-2*U,0,0,2*U-1.27,'input'),('2','D',U/2,2*U,270,U,'passive'),('3','S',U/2,-2*U,90,U,'passive')],mos,ref=(3.6,1.0,'left'),val=(3.6,-1.0,'left'),nums=True)
ic('HLK','PS',[(1,'AC/L',PI),None,(2,'AC/N',PI)],[(4,'+Vo',PO),None,(3,'-Vo')],8)
ic('REG3','U',[(3,'IN',PI),None,(2,'GND',PI)],[(1,'OUT',PO)],6)
def half(pl_,mi,o): return ([(pl_,'+',-3*U,U,0,U,'input'),(mi,'-',-3*U,-U,0,U,'input'),(o,'',3*U,0,180,U,'output')],[pl((-2*U,2.4*U),(2*U,0),(-2*U,-2.4*U),(-2*U,2.4*U),fill='background'),txt('+',-1.5*U,U,1.3),txt('-',-1.5*U,-U,1.5)])
u=[half('3','2','1'),half('5','6','7'),([('8','V+',0,2*U,270,U,'power_in'),('4','V-',0,-2*U,90,U,'power_in')],[rect(-1.5*U,U,1.5*U,-U),txt('V+',0,1.2,1.1),txt('V-',0,-1.2,1.1)])]
sym('LM358','U',sum((a for a,_ in u),[]),[],ref=(1.6,2.6*U,'left'),val=(1.6,1.9*U,'left'),nums=True,units=u)
for n in (2,3):
    ic(f'CONN{n}','J',[],[(i+1,'') for i in range(n)],4)
    SYM[f'CONN{n}']['names']=False
def pwr(name,up):
    g=[pl((-0.9,1.2),(0,2.4),(0.9,1.2),w=0.2),pl((0,0),(0,2.4),w=0.2)] if up else [pl((-1.27,-1.27),(1.27,-1.27),(0,-2.54),(-1.27,-1.27),w=0.2),pl((0,0),(0,-1.27),w=0.2)]
    sym('PWR_'+name,'#PWR',[('1',name,0,0,90 if up else 270,0,'power_in')],g,ref=(0,-3,None),val=(0,3.5 if up else -3.7,None),power=True)
for n in ('+170V','+120V_OUT','+12V','+12V_SAFE','+12V_P','+5V'): pwr(n,True)
for n in ('SGND','PGND','PE'): pwr(n,False)
sym('PWR_FLAG','#FLG',[('1','pwr',0,0,90,0,'power_out')],[pl((0,0),(0,1.27),(-1.016,1.905),(0,2.54),(1.016,1.905),(0,1.27),w=0.15)],ref=(0,-3,None),val=(0,3.4,None),power=True)
def eff(size,just=None,hide=False,bold=False):
    e=['effects',['font',['size',size,size]]+([['bold','yes']] if bold else [])]
    if just: e.append(['justify']+just.split())
    if hide: e.append(['hide','yes'])
    return e
def sexpr(d,prefix=''):
    n=d['name'];s=['symbol',Q(prefix+n)]
    if d['power']: s.append(['power','global'])
    if not d['nums']: s.append(['pin_numbers',['hide','yes']])
    s.append(['pin_names',['offset',d['off']]]+([] if d['names'] else [['hide','yes']]))
    s+= [['exclude_from_sim','no'],['in_bom','no' if d['power'] or n in('TP','HOLE','LUG','XFMR') else 'yes'],['on_board','yes']]
    s.append(['property',Q('Reference'),Q(d['pre']),['at',d['ref'][0],d['ref'][1],0],eff(1.27,d['ref'][2],hide=d['power'])])
    val=n[4:] if n.startswith('PWR_') and n!='PWR_FLAG' else n
    s.append(['property',Q('Value'),Q(val),['at',d['val'][0],d['val'][1],0],eff(1.27,d['val'][2])])
    for k in('Footprint','Datasheet','Description'): s.append(['property',Q(k),Q(''),['at',0,0,0],eff(1.27,hide=True)])
    s.append(['symbol',Q(n+'_0_1')]+d['gfx'])
    for k,(pins,gfx) in enumerate(d['units'] or [(d['pins'],[])],1):
        u=['symbol',Q(f'{n}_{k}_1')]+gfx;seen=set()
        for num,nm,x,y,a,l,t in pins:
            pin=['pin',t,'line',['at',round(x,3),round(y,3),a],['length',round(l,3)]]
            if (round(x,3),round(y,3)) in seen: pin.append(['hide','yes'])
            seen.add((round(x,3),round(y,3)))
            pin+=[['name',Q(nm),eff(1.1)],['number',Q(num),eff(1.0)]];u.append(pin)
        s.append(u)
    s+=[['embedded_fonts','no']];return s
def write_lib(path):
    lib=['kicad_symbol_lib',['version','20251024'],['generator',Q('kicad_symbol_editor')],['generator_version',Q('10.0')]]+[sexpr(d) for d in SYM.values()]
    open(path,'w').write(dump(lib)+'\n')
