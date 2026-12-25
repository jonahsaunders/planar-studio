"""Parametric package, controller and harness models for Haptic Dial. Units are mm.
The purchased controller is a fit model based on ST UM2516 figs 6–8 and 10.
Board-local +Y is up in the drawing. +Z points out of the component face.
"""
from pathlib import Path
import math
import cadquery as cq

def box(x,y,z,w,h,t,r=0):
    b=cq.Workplane('XY',origin=(x,y,z)).box(w,h,t,centered=(True,True,False))
    return b.edges('|Z').fillet(r) if r else b

def disk(x,y,z,r,h):
    return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)

def bundle(parts):
    return cq.Workplane('XY').newObject([cq.Compound.makeCompound([q.val() for q in parts])])

def package_models():
    # Body standoffs, terminals and pin 1 are modeled explicitly. Z=0 is the land.
    models={}
    for name,w,h,height,lead,ys1,ys2,toe in [
            ('AS5600',3.9,4.9,1.75,.41,(1.905,.635,-.635,-1.905),(1.905,.635,-.635,-1.905),3.03),
            ('XC6206',1.32,2.90,1.10,.38,(.95,-.95),(0,),1.19)]:
        lead_h=height*.46
        package=box(0,0,.14,w,h,height-.14).edges('|Z').fillet(.10).edges('>Z').chamfer(.07)
        dot=disk(-w/2+.32,h/2-.37,height-.045,.125,.045)
        pins=[]
        for side,ys in ((-1,ys1),(1,ys2)):
            for y in ys:
                x=w/2
                route=[(x,lead_h+.14),(x+.19,lead_h+.14),(toe-.22,.14),
                       (toe,.14),(toe,0),(toe-.33,0),(x+.08,lead_h),(x,lead_h)]
                pins.append(cq.Workplane('XZ',origin=(0,y+lead/2,0)).polyline([(side*u,z) for u,z in route]).close().extrude(lead))
        models[name]=[('Body',package.cut(dot),'IC'),('Pin1',dot,'Index'),('Leads',bundle(pins),'Tin')]
    models['MLCC0603']=[('Ceramic',box(0,0,.03,1.10,.74,.74),'Ceramic'),
                        ('Ends',bundle([box(x,0,0,.25,.8,.80) for x in [-.675,.675]]),'Tin')]
    return models

def populate(add):
    Path('encoder/Packages.3dshapes').mkdir(exist_ok=True)
    models=package_models()
    for name,parts in models.items():
        assembly=cq.Assembly(name=name)
        for ident,shape,mat in parts:
            assembly.add(shape,name=ident,color=color(mat))
        assembly.export('encoder/Packages.3dshapes/'+name+'.step')
    # Coordinates of the actual CPL, mapped from the lower-left datum.
    import csv
    for row in csv.DictReader(open('order/Encoder-CPL.csv')):
        ref=row['Designator']
        name={'U1':'AS5600','U2':'XC6206'}.get(ref,'MLCC0603')
        for ident,shape,mat in models[name]:
            body=shape.rotate((0,0,0),(0,0,1),float(row['Rotation']))
            add(ref+'_'+name+'_'+ident,body.translate((float(row['Mid X'])-20,float(row['Mid Y'])-20,-31.6)),mat)

# Reference colors are sRGB, also used by the GLB and product renders.
colors={
 'PCB':'07493f','Traces':'c7833f','Legend':'f6f4dc','Gold':'e8af54','Mask':'245e55',
 'Bearing':'acbbc2','Seal':'51595e','Frame':'24313a','Carrier':'d46832','Cover':'344149',
 'Hub':'d4d8d9','Grip':'26333d','Spacer':'899ca1','Foot':'151a21','Screw':'c5ccd0',
 'North':'db5431','South':'357fae','Black':'192029','BluePCB':'174476','Tag':'ddd8bb',
 'Terminal':'b4bac0','Tin':'bec5c7','IC':'242629','Index':'d7d9d4','Ceramic':'ba8954',
 'Cyan':'038ec4','Orange':'f56930','Yellow':'edb324','Blue':'2e76b8','Red':'d53124',
 'White':'e7e4df','Lime':'53a890','Solder':'a8acb0','Guide':'375063','FR4':'cfb587'}
def color(key):
    rgb=colors[key];return cq.Color(*[int(rgb[i:i+2],16)/255 for i in [0,2,4]],1.,True)

# The main board and ST-LINK section remain joined. Controller is MCU side up.
from dimensions import EX,EY,EZ,SUPPORTS,PORT
J7=[(EX-19.2,EY-y) for y in [.95,6.35,11.75]]
J8=[(EX+13.9,EY-y) for y in [1.65,3.6,5.55,7.5,9.45]]
def controller(add):
    def put(name,part,mat):
        add(name,part.translate((EX,EY,EZ)),mat)
    board=box(0,0,-1.6,41,30,1.6,.24)
    for x,w in [(-11.25,18.5),(9.2,9.8),(18.25,4.5)]:
        board=board.cut(box(x,3.35,-2,w,1.,3))
    put('MB1419',board,'BluePCB')
    # Gold pads, castellations represented as surface lands.
    lands=[]
    for x,y in J7:
        for z in [0,-1.64]:lands.append(box(x-EX,y-EY,z,2.45,4.05,.04,.08))
    for x,y in J8:lands.append(box(x-EX,y-EY,0,1.45,1.5,.04,.08))
    for y in [1.20,-13.25]:
        for z in [0,-1.64]:lands.append(box(18.5,y,z,3.8,2.95,.04))
    for i in range(4):lands.append(box(6.1+1.9*i,-14.,0,1.55,1.82,.04,.18))
    for i in range(3):lands.append(box(14.5+2.35*i,13.96,0,1.68,1.74,.04,.13))
    for i in range(5):lands.append(box(19.75,-2.05-i*1.88,-1.64,1.4,1.4,.04))
    put('SolderLands',bundle(lands),'Gold')
    # 7 mm UFQFPN48 with a 0.5 mm lead pitch on the motor-control side.
    x,y=1.7,-6.25
    mcu=box(x,y,.10,7,7,.80,.09).edges('>Z').chamfer(.05)
    dot=disk(x-2.84,y+2.83,.86,.225,.04)
    put('STM32G431CBU6',mcu.cut(dot),'IC')
    put('STM32G431_pin1',dot,'Index')
    pins=[]
    for j in range(12):
        v=(j-5.5)*.5
        for sign in [-1,1]:
            pins.extend([box(x+v,y+sign*3.44,0,.25,.60,.10),box(x+sign*3.44,y+v,0,.60,.25,.10)])
    put('UFQFPN48',bundle(pins),'Tin')
    for i in range(3):
        y=-.98-5.38*i
        put('Shunt'+str(i+1),box(-10.4,y,0,5.15,3.1,.65),'Seal')
        put('ShuntEnds'+str(i+1),bundle([box(u,y,0,.9,3.1,.7) for u in [-13.425,-7.375]]),'Terminal')
    # Ceramic input bank, current-sense passives and small support packages.
    caps=[];ends=[];rs=[]
    def chip(x,y,w,h,t,cap=True):
        (caps if cap else rs).append(box(x,y,.04,w*.64,h*.95,t-.04))
        for i in [-1,1]:ends.append(box(x+i*w*.41,y,0,w*.18,h,t))
    for k in range(7):
        for x in [16.05,18.35]:chip(x,-1.06-1.54*k,2.04,1.26,1.2)
    for k in range(12):
        for x in [-5.35,-3.55,6.27,11.85]:chip(x,1.3-1.23*k,1.44,.72,.61,k%3!=0)
    for k in range(5):
        for x in [-16.7,-15.35]:chip(x,-.65-2.83*k,1.,.64,.51,k%2==0)
        for x in [x0*1.52-1.4 for x0 in range(5)]:
            if k<2:chip(x,.85-1.4*k,1.35,.75,.57,k!=0)
            elif k==2:chip(x,-11.12,1.35,.75,.57)
    for i in range(6):chip(12.1,4.95+i*1.49,1.72,.82,.72,i%2==0)
    for y in [5,6.4,8]:chip(17.7,y,1.63,.8,.6)
    for y in [-3,-7.1,-11.2]:put('Support'+str(abs(y)),box(9.1,y,0,2.72,2.64,.9,.08),'IC')
    put('Bypass',bundle(caps),'Ceramic');put('Resistors',bundle(rs),'IC')
    put('Terminations',bundle(ends),'Tin')
    put('LDO',box(-.6,8.7,0,4.3,6.55,1.65,.13),'IC')
    put('Tab',box(-3.97,8.7,0,2.43,3.8,.23),'Tin')
    put('LDO_pins',bundle([box(2.6,y,0,2.1,.78,.3) for y in (6.41,8.7,10.99)]),'Tin')
    put('STLinkSupport',box(7.05,9.4,0,3.36,3.4,.89,.06),'IC')
    # Reverse face. Six power MOSFETs and three SO-8 gate drivers.
    for j in range(3):
        y=-1.02-j*5.35
        for i,x in enumerate([-14.74,-7.59]):
            put('STL180N6F7_'+str(2*j+i+1),box(x,y,-2.66,5.91,4.84,.96,.14),'IC')
            put('FetLand'+str(2*j+i+1),box(x,y,-1.7,6.30,4.75,.10),'Tin')
        for part,solid,mat in package_models_cached():
            component=solid.rotate((0,0,0),(1,0,0),180)
            put('L6387_'+str(j+1)+part,component.translate((4.95,y,-1.6)),mat)
    put('PowerInductor',box(13.9,-2.45,-4.8,5.25,5.25,3.2,.34),'Seal')
    put('PowerSupply',box(13.7,-8.78,-2.68,4.7,4.6,1.08,.18),'IC')
    put('STM32F103',box(2.7,9.55,-3.0,7,7,1.22,.12),'IC')
    p=[]
    for j in range(12):
        v=(j-5.5)*.5
        for side in [-1,1]:
            p.extend([box(2.7+v,9.55+side*4,-2.17,.22,1,.57),box(2.7+side*4,9.55+v,-2.17,1,.22,.57)])
    put('STLinkLeads',bundle(p),'Tin')
    put('Crystal',box(-5.6,7.2,-2.66,3.6,3.7,1.06,.28),'Terminal')
    put('Button',box(-5.7,12.55,-3.8,4.2,3.5,2.2,.20),'Tin')
    put('ButtonTop',disk(-5.7,12.55,-4.5,1.12,.7),'Black')
    put('PotBase',box(-14.72,9.52,-4.2,10.1,9.6,2.6,.3),'Cyan')
    put('Pot',disk(-14.72,9.52,-7.6,4.15,3.4).cut(box(-14.72,9.52,-7.7,6.6,1.06,1.5)),'Blue')
    shell=box(18.5,8.22,-4.34,6,7.64,2.74).cut(box(19.6,8.22,-4.04,4.2,7.04,2.14))
    put('MicroB',shell,'Tin')
    put('MicroB_tongue',box(19.15,8.22,-3.42,3.3,5.3,.51),'Black')
    put('MicroB_contacts',bundle([box(19.15,8.22+i*.65,-3.47,3.15,.28,.05) for i in range(-2,3)]),'Gold')
    # One printed frame. Four M3 lugs clamp it to the stator, with an open
    # centre for the top-entry phase wires. No screws go through the ST module.
    tray=box(EX,EY+.5,.8,44,33,2.4,2.1).cut(box(EX,EY,0,36,26,4,2.6))
    # Clearance around the TP1 land at the back of the cable window.
    tray=tray.cut(disk(0,-36.033018,0,2.15,4))
    for x,y in SUPPORTS:
        tab=box(x*.87,y,.8,7.,8.,2.4).union(disk(x,y,.8,4.,2.4))
        tray=tray.union(tab).cut(disk(x,y,0,1.7,4))
    # Wide uprights with narrow contact tips at the four unused edge strips.
    for x,y,width in [(-19.6,4.25,.66),(-19.6,-3.67,1.1),
                      (19.6,13.5,.65),(19.6,-11.32,.65)]:
        tray=tray.union(box(EX+x,EY+y,3.2,2.25,width,EZ-4.8))
    return tray

from functools import lru_cache
@lru_cache(None)
def package_models_cached():
    return package_models()['AS5600']

def fasteners(add):
    for which,span,z,length,bottom in [('Outer',40,.8,30,-22.6),('Inner',16,-12.1,25,-33.2),
                                      ('Tray',None,3.2,8,-.8)]:
        locations=SUPPORTS if span is None else [(x,y) for x in [-span,span] for y in [-span,span]]
        for i,(x,y) in enumerate(locations):
            head=disk(x,y,z,2.75,3).edges('>Z').fillet(.25)
            recess=cq.Workplane('XY',origin=(x,y,z+1.5)).polygon(6,2.5/math.cos(math.pi/6)).extrude(2)
            body=head.cut(recess).union(disk(x,y,z-length,1.5,length))
            nut=cq.Workplane('XY',origin=(x,y,bottom-2.9)).polygon(6,5.5/math.cos(math.pi/6)).extrude(2.4)
            nut=nut.edges('>Z or <Z').chamfer(.16).cut(disk(x,y,bottom-3,1.5,3))
            washer=disk(x,y,bottom-.5,3.45,.5).cut(disk(x,y,bottom-1,1.6,1))
            add(which+'Screw'+str(i),body,'Screw')
            add(which+'Nut'+str(i),nut,'Screw')
            add(which+'Washer'+str(i),washer,'Bearing')
    for i,(x,y) in enumerate([(x,y) for x in (-42.,42.) for y in (-31.,31.)]):
        add('Foot'+str(i),disk(x,y,-42.6,5.,20.).edges('<Z').fillet(.85),'Foot')

def lead(path,r):
    """Sweep a round cable along filleted straight sections with tangent arcs."""
    pts=[cq.Vector(*p) for p in path]
    segments=[];prev=pts[0]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        u,v=(a-b).normalized(),(c-b).normalized()
        reach=min((a-b).Length*.45,(c-b).Length*.45,8.)
        theta=u.getAngle(v)/2
        bisector=(u+v).normalized()
        start=b+u*reach;end=b+v*reach
        mid=b+bisector*(reach*(1/math.cos(theta)-math.tan(theta)))
        segments.extend([cq.Edge.makeLine(prev,start),cq.Edge.makeThreePointArc(start,mid,end)])
        prev=end
    segments.append(cq.Edge.makeLine(prev,pts[-1]))
    path=cq.Wire.assembleEdges(segments)
    profile=cq.Workplane(cq.Plane(origin=pts[0],normal=pts[1]-pts[0])).circle(r)
    return profile.sweep(path),round(path.Length(),2)

def harness(add):
    lengths={}
    for i,(x,y) in enumerate(J7):
        sy=-36.033018-2.6*i
        # The central cutout exposes all three stator terminals. Terminate
        # directly on the power-side faces of J7 before seating the controller.
        points=[(0,sy,1.03),(0,sy,4.55),(x,y,4.55),(x,y,EZ-1.64)]
        name='Phase_'+'ABC'[i];part,lengths[name]=lead(points,.56)
        add(name,part,['Orange','Yellow','Blue'][i])
        joint=disk(0,sy,.8,1,.23).edges('>Z').fillet(.16).union(disk(0,sy,-.8,.23,1.6))
        add('TP'+str(i+1),joint,'Solder')
    for i,j in enumerate([1,0,2,3]):
        x,y=J8[j];sy=3.81-i*2.54
        # Fan apart at J1 below the sensor, then rise together through
        # the dedicated unplated hole outside the frame and across to J8.
        low=[-38.5,-35.7,-37.4,-36.1][i]
        u,v=PORT[0]+(1.5-j)*1.1,PORT[1]+(1.5-j)
        high=EZ+3.25+.55*j
        route=[(16,sy,-33.2),(16,sy,low),(27-2*j,sy,low),
               (u,-28,low),(u,v,low),(u,v,high),(x,y,high),(x,y,EZ+.04)]
        name=['J1_5V','J1_GND','J1_SCL','J1_SDA'][i]
        part,lengths[name]=lead(route,.39)
        add(name,part,['Red','Black','Yellow','Lime'][i])
        joint=disk(16,sy,-31.6,.81,.38).edges('>Z').fillet(.3).union(disk(16,sy,-33.2,.18,1.6))
        add('J1_Solder'+str(i+1),joint,'Solder')
    return lengths
