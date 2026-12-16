"""Service silkscreen. Board coordinates in mm from the upper left."""
import pcbnew as k
import re,csv
from indicators import channels

def apply(b,fs,pt,xy,root):
    top,back=k.F_SilkS,k.B_SilkS
    for d in list(b.GetDrawings()):
        if d.GetLayer() in (top,back):b.Delete(d)
    for f in fs.values():f.Reference().SetVisible(False)
    def text(x,y,label,h=1.2,side=top,weight=False):
        t=k.PCB_TEXT(b);t.SetText(label);t.SetLayer(side)
        t.SetTextSize(pt(h*.89,h));t.SetTextThickness(k.FromMM(max(.16,h*(.19 if weight else .155))))
        t.SetMirrored(side==back);t.SetPosition(pt(x,y));b.Add(t)
    def stroke(*points,w=.22,side=top):
        for a,c in zip(points,points[1:]):
            t=k.PCB_SHAPE(b);t.SetLayer(side);t.SetShape(k.SHAPE_T_SEGMENT)
            t.SetWidth(k.FromMM(w));t.SetStart(pt(*a));t.SetEnd(pt(*c));b.Add(t)
    def frame(x,y,W,H,side=top,w=.2):
        a=x-W/2;d=x+W/2;v=y-H/2;u=y+H/2
        stroke((a,v),(d,v),(d,u),(a,u),(a,v),w=w,side=side)
    def bar(x,y,text1,num,span):
        frame(x+3.4,y,6.8,4.6,w=.28);text(x+3.4,y,num,1.72,weight=True)
        t=x+9+len(text1)*.97;text(t,y,text1,1.85,weight=True)
        end=x+12+len(text1)*1.94
        if end<x+span-2:stroke((end,y),(x+span,y),w=.28)
    # Header and energy isolation boundaries. Do not cover edge contacts.
    text(57,16.5,'PA300ONE',3.85,weight=True)
    frame(81,16.5,10,6,w=.36);text(81,16.5,'S5',2.2,weight=True)
    text(60,21.7,'ENGINEERING HOLD   /   NO POWER',1.35)
    bar(92,16.5,'BRIDGE','01',45)
    bar(145,16.5,'MAIN PLANAR   /   T1','02',136)
    bar(289,16.5,'RECTIFIER','03',72)
    for x,d in [(144,1),(281,-1)]:
        for y,dy in ((25,1),(134,-1)):
            stroke((x,y+dy*13),(x,y),(x+d*13,y),w=.4)
    text(212,23,'PRI    /    4 T',1.25)
    text(242,23,'SEC    /    14 T',1.25)
    text(163,78,'PRIMARY',1.6,weight=True);text(270,78,'SEC',1.6,weight=True)
    bar(158,143,'GUARD','04',64)
    bar(233,143,'ISOLATED SENSE','05',64)
    text(338,136.4,'L1    /    DC BANK',1.65,weight=True)
    bar(11,142,'BIAS   /   T341','06',70)
    text(45,193.2,'T341    /    16  :  3  :  4',1.12)
    bar(39,230,'T2   /   EXTERNAL SECONDARY','07',64)
    bar(110,339,'PULSE   /   INHIBITED','08',69)
    text(123,261,'PRIMARY ONLY    /    T2',1.3)
    text(104,141,'REQUEST',1.2)
    text(130,153,'J122    /    HEAD I-O',1.32)
    text(132.8,181.6,'READY',1.06)
    text(130,226,'ISOLATED HEAD',1.3)
    text(267,304.8,'T321    /    16  :  1  :  4',1.35,weight=True)
    text(344,304.8,'T361    /    18  :  3  :  4',1.35,weight=True)
    text(290,232.8,'AUXILIARY POWER    /    PRIMARY REFERENCE',1.55,weight=True)
    # Keyed connector and local return information.
    for x,y,label in [(131,21.5,'J1   +LINK'),(131,138,'J2   PRI-'),(377,161,'J5   OUT+'),(376,233.8,'J6   SEC-'),
        (335,29,'J7    DNP'),(20.2,21.7,'J8   FB'),(63.8,30.8,'J4   1'),(63,34,'AUX'),(63,37,'TEST'),
        (198,318,'J202'),(204,324,'PRI-'),(204,340,'J201   BUS+'),(157,184.75,'J121   COIL'),
        (214,150,'J120   STOP'),(184,228,'J118   CHAIN'),(289,180,'J102   HV'),(289,201,'J101   HV'),
        (212.8,225,'+5V1'),(206,225,'PRI-'),(147.8,173,'J110 SRC'),(148.5,167,'J111 -'),
        (148.5,203.1,'J108 EN'),(148.5,200,'J109 -'),(250,153,'J107    J106'),(262,186,'J105    J103'),(259,201,'J104'),
        (231,220,'ISOLATION')]:
        text(x,y,label,1.10)
    for x,ref in [(174,'117'),(182,'116'),(190,'115'),(198,'114')]:text(x,152,'J'+ref,1.12)
    for x,y,info in [(20.5,230,'J10   AUX2 +'),(263.8,347,'J9   AUX1 +'),(331,347,'J11   AUX3 +'),(302,352,'J12   RET')]:
        text(x,y,info,1.34,weight=True)
    for x,y in [(132,27),(132,133),(376,167),(376,227),(247.5,346),(7.5,230),(314.5,346),(302,347),(204,318),(204,334)]:
        for sign in [-1,1]:
            stroke((x+3.35*sign,y-1.85),(x+3.35*sign,y+1.85),w=.33)
    # Probe pairs and indicators. Values on the PCB stay legible without a drawing.
    for j,(n,g,x,y,tag,ohm) in enumerate(channels):
        a=11+2*j
        text(x+8,y-4.45,tag,1.36,weight=True)
        text(x,y+3.16,'TP'+str(a),1.0)
        text(x+16,y+3.16,'TP'+str(a+1),1.0)
        text(x+5.5,y+3.16,'R'+str(401+j),1.0)
        text(x+10.5,y+3.16,'D'+str(401+j),1.0)
        text(x,y-2.65,'+',1.15,weight=True)
        text(x+16,y-3.85,'-',1.14,weight=True)
        stroke((x-3,y-2.5),(x-3,y+5),(x+19,y+5),(x+19,y-2.5),w=.24)
    text(5.3,17.5,'TP9',1.02);text(10.8,17.5,'TP10',1.02)
    text(8,14.8,'USB   +5    -',1.13,weight=True)
    text(3.75,49.4,'USB',1.12);text(5.4,64,'BOOT',1.15)
    text(31,66,'TEST',1.18);text(32.8,26.8,'RESET',1.08)
    text(36.2,32.4,'SWD',1.05)
    text(18.5,90.8,'R31-34   OPEN',1.08)
    text(10.5,110,'U4    /    RP2350A',1.25,weight=True)
    text(10.5,113,'DGND',1.12)
    text(23,132.5,'U201    /    LOGIC ISOLATOR',1.18)
    # DNP labels have priority over ordinary component identifiers.
    text(184,342,'R201   OPEN',1.12)
    text(148,283,'R211   OPEN',1.12)
    text(64,350,'DANGER    /    HIGH VOLTAGE    /    STORED ENERGY',1.73,weight=True)
    text(89,355,'NO BUILD     +     NO MAINS     +     DO NOT ENERGIZE     /     J7    R31-34    R201    R211    OPEN',1.32)
    text(256,357,'LED OFF DOES NOT INDICATE DISCHARGE',1.35,weight=True)
    text(350,357,'PA300ONE    /    S5',1.62,weight=True)
    # Back-side legend, written for a flipped board. All maps start at the
    # same component-side origin. Mirror the lettering, never the net order.
    def rear(x,y,s,h=1.3,bold=False):text(x,y,s,h,back,bold)
    rear(194,16.5,'PA300ONE   /   S5      +      ENGINEERING HOLD      +      DO NOT ENERGIZE',2.3,True)
    rear(226,147,'DANGER    /    STORED ENERGY    /    NO MAINS    /    NO POWER',1.8,True)
    def card(x,y,w,title,lines):
        H=len(lines)*4+12
        frame(x,y+H/2,w,H,back,.32)
        rear(x,y+4,title,1.58,True)
        stroke((x-w/2+2,y+8),(x+w/2-2,y+8),side=back)
        for j,s in enumerate(lines):rear(x,y+11.8+j*4,s,1.21)
    card(338,38,73,'PROBE INDEX    /    USB LOGIC',[
        'TP1    SWCLK         TP2    SWD',
        'TP3    DGND          TP4    3V3',
        'TP5 / 6    A HIGH / LOW',
        'TP7 / 8    B HIGH / LOW',
        'TP9    VBUS          TP10    DGND',
        'TP11    3V3          TP12    DGND',
        'D401    LOGIC POWER'])
    card(338,130,73,'PRIMARY    /    NOT EARTH',[
        'TP13 / 14    5V1    + / PRI-    D402',
        'TP15 / 16    15V    + / PRI-    D403',
        'TP17 / 18    12V    + / PRI-    D404',
        'KEEP DGND AND PRI- SEPARATE',
        'DARK LED DOES NOT MEAN SAFE'])
    card(76,77,48,'J4    /    PRIMARY',[
        '1    VHOT   5V1',
        '2    PRI RETURN',
        '3    EXT ENABLE',
        '4    BIAS   15V'])
    card(125,192,40,'J122   /   HEAD',[
        '1    5V     2    RET',
        '3    SEND     8    SENSE',
        '4-5    TEMP',
        '6-7    FLOW'])
    rear(195,353,'ENGINEERING HOLD      /      EXTERNAL MAGNETICS REQUIRED      /      J7  R31-34  R201  R211   DNP',1.8,True)
    # Pin 1, clear of the circular body on the positive side.
    for family in [320,340,360]:
        for index in [1,2,4,5]:
            f=fs['C'+str(family+index)]
            x,y=xy(f.FindPadByNumber('1').GetPosition())
            text(x,y-(-5.9 if index==2 else 6.9),'+',1.5,weight=True)
    references(b,fs,pt,xy,root)

def references(b,fs,pt,xy,root):
    def box(t):return (*xy(t.GetOrigin()),*xy(t.GetEnd()))
    blocks=[box(f.GetBoundingBox(False,False)) for f in fs.values()]
    blocks.extend([box(d.GetBoundingBox()) for d in b.GetDrawings() if d.GetLayer() in (k.F_SilkS,k.Edge_Cuts,k.F_Mask)])
    def fits(t):
        a,c,u,v=box(t.GetBoundingBox());m=.42
        return min(a,c)>2 and u<388 and v<368 and not any(l<u+m and h>a-m and y<v+m and j>c-m for l,y,h,j in blocks)
    def num(r):
        name,n=re.fullmatch(r'([A-Z]+)([0-9]+)',r).groups()
        return ('UQDCYLR'.find(name),int(n))
    rows=[]
    for r in sorted(fs,key=num):
        f=fs[r];a,c,u,v=box(f.GetBoundingBox(False,False))
        if r.startswith(('H','FID','TP','SW','J','T')) or r in ('L1','R201','R211','R31','R32','R33','R34') or r[0] in 'DR' and 401<=int(r[1:])<=404:continue
        x,y=(a+u)*.5,(c+v)*.5
        sz=1.18 if r.startswith(('U','Q')) or u-a>6 or v-c>6 else 1.
        t=f.Reference();t.SetVisible(True);t.SetLayer(k.F_SilkS);t.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T))
        t.SetTextSize(pt(sz*.9,sz));t.SetTextThickness(k.FromMM(max(.16,.155*sz)))
        w,h=xy(t.GetBoundingBox().GetSize())
        trials=[]
        for sep in (.65,1.15,1.7):
            for shift in (0,-.55,.55):
                trials.extend([(x+shift,c-h/2-sep),(x+shift,v+h/2+sep),(u+w/2+sep,y+shift),(a-w/2-sep,y+shift)])
        for center in trials:
            t.SetPosition(pt(*center))
            if fits(t):
                blocks.append(box(t.GetBoundingBox()))
                break
        else:t.SetVisible(False)
        rows.append((r,'front' if t.IsVisible() else 'assembly drawing',*xy(f.GetPosition())))
    with (root/'review'/'ref-visibility.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Reference','Location','X top mm','Y top mm']);w.writerows(rows)
