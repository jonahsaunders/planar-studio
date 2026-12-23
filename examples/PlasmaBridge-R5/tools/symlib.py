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
def sym(name,pre,pins,gfx,ref=(2.0,1.0,'left'),val=(2.0,-1.0,'left'),names=False,nums=False,power=False,off=0.762):
    SYM[name]=dict(name=name,pre=pre,pins=pins,gfx=gfx,ref=ref,val=val,names=names,nums=nums,power=power,off=off)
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
sym('NMOS8','Q',[('4','G',-2*U,0,0,2*U-1.27,'input'),('5','D',U/2,2*U,270,U,'passive'),('1','S',U/2,-2*U,90,U,'passive'),('2','S',U/2,-2*U,90,U,'passive'),('3','S',U/2,-2*U,90,U,'passive')],mos,ref=(3.6,1.0,'left'),val=(3.6,-1.0,'left'),nums=False)
sym('NMOS3','Q',[('1','G',-2*U,0,0,2*U-1.27,'input'),('3','D',U/2,2*U,270,U,'passive'),('2','S',U/2,-2*U,90,U,'passive')],mos,ref=(3.6,1.0,'left'),val=(3.6,-1.0,'left'))
sym('NPN','Q',[('1','B',-2*U,0,0,2*U-1.27,'input'),('3','C',U/2,2*U,270,U,'passive'),('2','E',U/2,-2*U,90,U,'passive')],[pl((-1.27,1.9),(-1.27,-1.9),w=0.4),pl((-1.27,0.6),(1.27,U)),pl((-1.27,-0.6),(1.27,-U)),pl((0.9,-2.3),(0.1,-2.05),(0.55,-1.45),(0.9,-2.3),fill='outline')],ref=(3.0,1.0,'left'),val=(3.0,-1.0,'left'))
sym('BAV99','D',[('1','A1',0,-2*U,90,U,'passive'),('3','K1A2',-2*U,0,0,2*U,'passive'),('2','K2',0,2*U,270,U,'passive')],
    [pl((0,-U),(0,U),w=0.2),circ(0,0,0.25,fill='outline')]+[pl((-0.9,y-0.65),(0.9,y-0.65),(0,y+0.65),(-0.9,y-0.65)) for y in(-1.4,1.4)]+[pl((-0.9,y+0.65),(0.9,y+0.65)) for y in(-1.4,1.4)],ref=(1.8,1.0,'left'),val=(1.8,-1.0,'left'))
def dd(x,y): return [pl((x-0.7,y-0.5),(x+0.7,y-0.5),(x,y+0.6),(x-0.7,y-0.5),w=0.2),pl((x-0.7,y+0.6),(x+0.7,y+0.6),w=0.2)]
def coil(x,y0,n,s,r=0.635): return [arc((x,y0-2*r*i),(x+s*r,y0-2*r*i-r),(x,y0-2*r*(i+1)),w=0.25) for i in range(n)]
sym('XFMR','T',[('1','P1',-3*U,2*U,0,U,'passive'),('2','P2',-3*U,-2*U,0,U,'passive'),('3','S1',3*U,2*U,180,U,'passive'),('4','S2',3*U,-2*U,180,U,'passive')],
    [rect(-2*U,3*U,2*U,-3*U)]+[pl((-2*U,2*U),(-2.6,2*U),(-2.6,2.54),w=0.25),pl((-2*U,-2*U),(-2.6,-2*U),(-2.6,-2.54),w=0.25),pl((2*U,2*U),(2.6,2*U),(2.6,2.54),w=0.25),pl((2*U,-2*U),(2.6,-2*U),(2.6,-2.54),w=0.25)]+coil(-2.6,2.54,4,1)+coil(2.6,2.54,4,-1)+[pl((-0.5,3.6),(-0.5,-3.6),w=0.3),pl((0.5,3.6),(0.5,-3.6),w=0.3),circ(-3.6,3.6,0.3,fill='outline'),circ(3.6,3.6,0.3,fill='outline'),txt('6T',-3.7,0,1.2),txt('32T',3.6,0,1.2)],ref=(0,4.6*U,None),val=(0,3.7*U,None),nums=True)
sym('CT','T',[('8','8',-U*2,U*2,270,U,'passive'),('7','7',-U*2,-U*2,90,U,'passive'),('1','1',2*U,U,180,U,'passive'),('3','3',2*U,-U,180,U,'passive'),('2','NC',0,-U*3,90,0,'no_connect'),('4','NC',0,-U*3,90,0,'no_connect'),('5','NC',0,-U*3,90,0,'no_connect'),('6','NC',0,-U*3,90,0,'no_connect')],
    [pl((-U*2,U),(-U*2,-U),w=0.3),pl((-1.2,2.3),(-1.2,-2.3),w=0.3),pl((-0.6,2.3),(-0.6,-2.3),w=0.3),pl((U,U),(0.4,U),(0.4,1.905),w=0.25),pl((U,-U),(0.4,-U),(0.4,-1.905),w=0.25)]+coil(0.4,1.905,3,-1)+[circ(-4.0,2.2,0.25,fill='outline'),circ(1.4,1.7,0.25,fill='outline')],ref=(0.2,4.6,'left'),val=(0.2,-4.4,'left'),nums=True)
sym('RELAY2A','K',[('A1','A1',-4*U,2*U,270,U,'passive'),('A2','A2',-4*U,-2*U,90,U,'passive'),('11','11',0,-2*U,90,U,'passive'),('14','14',0,2*U,270,U,'passive'),('21','21',3*U,-2*U,90,U,'passive'),('24','24',3*U,2*U,270,U,'passive')],
    [rect(-5.4*U,U,4*U,-U),rect(-4.8*U,1.3,-3.2*U,-1.3,fill='none'),pl((-4*U,U),(-4*U,1.3),w=0.2),pl((-4*U,-U),(-4*U,-1.3),w=0.2),pl((0,-U),(0,-0.9),(-1.5,1.5)),pl((0,U),(0,1.3)),pl((3*U,-U),(3*U,-0.9),(3*U-1.5,1.5)),pl((3*U,U),(3*U,1.3)),pl((-3.2*U,0),(3*U-0.8,0),w=0.12)],ref=(4.3*U,1.0,'left'),val=(4.3*U,-1.0,'left'),nums=True)
sym('LUG','J',[('1','1',-U,0,0,U,'passive')],[circ(1.0,0,1.0),circ(1.0,0,0.45)],ref=(2.6,1.0,'left'),val=(2.6,-1.0,'left'))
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
ic('PS1','PS',[(1,'+Vin',PI),None,(3,'CTRL',NCt),None,(2,'-Vin',PI)],[(6,'+Vo',PO),None,(4,'TRIM',NCt),None,(5,'-Vo')],8)
ic('PS2','PS',[(2,'+Vin',PI),None,(1,'-Vin',PI)],[(4,'+Vo',PO),None,(3,'0V')],7)
ic('PS3','PS',[(1,'IN',PI),None,(2,'GND',PI)],[(3,'OUT',PO)],6)
ic('LM75','U',[(1,'SDA','bidirectional'),(2,'SCL','input'),(3,'OS',NCt)],[(8,'VCC',PI),(7,'A0','input'),(6,'A1','input'),(5,'A2','input'),(4,'GND',PI)],6)
ic('ADM2582E','U',[(2,'VCC',PI),(8,'VCC',PI),None,(4,'RxD','output'),(5,'/RE','input'),(6,'DE','input'),(7,'TxD','input'),None,(1,'GND1',PI),(3,'GND1',PI),(9,'GND1',PI),(10,'GND1',PI)],[(12,'VISOOUT',PO),(19,'VISOIN',PI),None,(13,'Y','output'),(15,'Z','output'),(18,'A','input'),(17,'B','input'),None,(11,'GND2',PI),(14,'GND2',PI),(16,'GND2',PI),(20,'GND2',PI)],10)
gp=lambda n,g:(n,g,'bidirectional')
ic('RP2040','U',[gp(2,'GPIO0'),gp(3,'GPIO1'),gp(4,'GPIO2'),gp(6,'GPIO4 TX'),gp(7,'GPIO5 RX'),gp(11,'GPIO8 SDA'),gp(12,'GPIO9 SCL'),gp(15,'GPIO12'),None,gp(29,'GPIO18'),gp(30,'GPIO19'),gp(31,'GPIO20'),gp(32,'GPIO21'),gp(35,'GPIO23'),gp(36,'GPIO24'),gp(41,'GPIO29'),None,gp(38,'ADC0'),gp(39,'ADC1'),gp(40,'ADC2'),None]+[(n,g,NCt) for n,g in((5,'GPIO3'),(8,'GPIO6'),(9,'GPIO7'),(13,'GPIO10'),(14,'GPIO11'),(16,'GPIO13'),(17,'GPIO14'),(18,'GPIO15'),(27,'GPIO16'),(28,'GPIO17'),(34,'GPIO22'),(37,'GPIO25'))],
   [(1,'IOVDD',PI),(10,'IOVDD',PI),(22,'IOVDD',PI),(33,'IOVDD',PI),(42,'IOVDD',PI),(49,'IOVDD',PI),(48,'USB_VDD',PI),(44,'VREG_VIN',PI),None,(45,'VREG_VOUT',PO),(23,'DVDD',PI),(50,'DVDD',PI),None,(43,'ADC_AVDD',PI),None,gp(47,'USB_DP'),gp(46,'USB_DM'),None,(56,'QSPI_SS','output'),(52,'QSPI_SCLK','output'),gp(53,'QSPI_SD0'),gp(55,'QSPI_SD1'),gp(54,'QSPI_SD2'),gp(51,'QSPI_SD3'),None,(20,'XIN','input'),(21,'XOUT','output'),None,(26,'RUN','input'),(24,'SWCLK','input'),gp(25,'SWDIO'),None,(19,'TESTEN','input'),(57,'GND',PI)],13)
ic('W25Q16','U',[(1,'/CS','input'),(6,'CLK','input'),gp(5,'IO0'),gp(2,'IO1'),gp(3,'IO2'),gp(7,'IO3')],[(8,'VCC',PI),None,None,None,None,(4,'GND',PI)],7)
ic('USBLC6','U',[gp(1,'IO1'),None,gp(3,'IO2'),None,(2,'GND',PI)],[gp(6,'IO1'),None,gp(4,'IO2'),None,(5,'VBUS',PI)],7)
ic('LDO5','U',[(1,'IN',PI),(3,'EN','input'),(2,'GND',PI)],[(5,'OUT',PO),(4,'NC',NCt)],6)
ic('USBC','J',[],[('A4,A9,B4,B9','VBUS'),None,('A5','CC1'),('B5','CC2'),None,('A6,B6','D+'),('A7,B7','D-'),None,('A8','SBU1',NCt),('B8','SBU2',NCt),None,('A1,A12,B1,B12','GND'),('SH','SHIELD')],8)
sym('XTAL4','Y',[('1','1',-U,0,0,U-0.9,'passive'),('3','3',U,0,180,U-0.9,'passive'),('2','G',0,-2*U,90,U*0.7,'passive'),('4','G',0,-2*U,90,U*0.7,'passive')],[pl((-0.9,1.2),(-0.9,-1.2),w=0.3),pl((0.9,1.2),(0.9,-1.2),w=0.3),rect(-0.45,1.4,0.45,-1.4,fill='none'),pl((-1.6,-2.2),(-1.6,-3.3),(1.6,-3.3),(1.6,-2.2),w=0.15)],ref=(0,3.6,None),val=(0,2.0,None))
sym('SW','SW',p2(0.8),[circ(0,1.27,0.35),circ(0,-1.27,0.35),pl((-1.1,1.6),(-1.1,-1.6),w=0.3),pl((-1.1,0),(-2.0,0),w=0.2)],ref=(1.4,1.0,'left'),val=(1.4,-1.0,'left'))
def amp(name,plus,minus,out,vp,vn):
    sym(name,'U',[(plus,'+',-3*U,U,0,U,'input'),(minus,'-',-3*U,-U,0,U,'input'),(out,'',3*U,0,180,U,'output'),(vp,'V+',0,3*U,270,1.75*U,'power_in'),(vn,'V-',0,-3*U,90,1.75*U,'power_in')],[pl((-2*U,2.4*U),(2*U,0),(-2*U,-2.4*U),(-2*U,2.4*U),fill='background'),txt('+',-1.5*U,U,1.3),txt('-',-1.5*U,-U,1.5)],ref=(1.6,2.6*U,'left'),val=(1.6,1.9*U,'left'),nums=True)
amp('LMV321','1','3','4','5','2');amp('INA180','3','4','1','5','2')
for n in (2,6):
    ic(f'CONN{n}','J',[],[(i+1,'') for i in range(n)],4)
    SYM[f'CONN{n}']['names']=False
def pwr(name,up):
    g=[pl((-0.9,1.2),(0,2.4),(0.9,1.2),w=0.2),pl((0,0),(0,2.4),w=0.2)] if up else [pl((-1.27,-1.27),(1.27,-1.27),(0,-2.54),(-1.27,-1.27),w=0.2),pl((0,0),(0,-1.27),w=0.2)]
    sym('PWR_'+name,'#PWR',[('1',name,0,0,90 if up else 270,0,'power_in')],g,ref=(0,-3,None),val=(0,3.5 if up else -3.7,None),power=True)
for n in ('+120V','+12V','+12V_SAFE','+12V_DRV','+5V','+3V3','+5V_ISO','+1V1'): pwr(n,True)
for n in ('SGND','PGND','GND_ISO'): pwr(n,False)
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
    u=['symbol',Q(n+'_1_1')];seen=set()
    for num,nm,x,y,a,l,t in d['pins']:
        pin=['pin',t,'line',['at',round(x,3),round(y,3),a],['length',round(l,3)]]
        if (round(x,3),round(y,3)) in seen: pin.append(['hide','yes'])
        seen.add((round(x,3),round(y,3)))
        pin+=[['name',Q(nm),eff(1.1)],['number',Q(num),eff(1.0)]];u.append(pin)
    s+=[u,['embedded_fonts','no']];return s
def write_lib(path):
    lib=['kicad_symbol_lib',['version','20251024'],['generator',Q('kicad_symbol_editor')],['generator_version',Q('10.0')]]+[sexpr(d) for d in SYM.values()]
    open(path,'w').write(dump(lib)+'\n')
