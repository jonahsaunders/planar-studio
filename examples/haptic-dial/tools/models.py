"""Parametric package, controller and harness models for Haptic Dial. Units are mm.
Envelope models use nominal bodies and simplified leads.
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


from parts import models as package_names
def main_packages():
    lib=package_models()
    lib['CH340N']=lib['AS5600']
    for name,side,thick in [('SOT235',(.95,-.95),1.15),('SOT236',(.95,0,-.95),1.15),
                            ('STM32G431',tuple(2.75-.5*i for i in range(12)),1.6)]:
        qfp=name=='STM32G431'
        w,h,toe,b=(7.,7.,4.5,.22) if qfp else (1.6,2.9,1.45,.34)
        body=box(0,0,.11,w,h,thick-.11,.11).edges('>Z').chamfer(.08)
        dot=disk(-w/2+.37,h/2-.4,thick-.05,.17,.05)
        legs=[]
        for turn in (range(4) if qfp else [0,2]):
            for y in (side if turn else (side if qfp else (.95,0,-.95))):
                x=-w/2
                edge=[(x,.69),(x-.14,.69),(-toe+.23,.13),(-toe,.13),
                      (-toe,0),(-toe+.32,0),(x-.065,.55),(x,.55)]
                lead=cq.Workplane('XZ',origin=(0,y+b/2,0)).polyline(edge).close().extrude(b)
                legs.append(lead.rotate((0,0,0),(0,0,1),90*turn))
        lib[name]=[('Body',body.cut(dot),'IC'),('Pin1',dot,'Index'),('Leads',bundle(legs),'Tin')]
    q=box(0,0,.12,3,3,.88,.08)
    mark=disk(-1.03,1.03,.96,.14,.04)
    pads=[box(0,0,0,1.8,1.8,.12)]
    for a in range(4):
        for y in [-.75,-.25,.25,.75]:
            pads.append(box(1.29,y,0,.42,.23,.12).rotate((0,0,0),(0,0,1),a*90))
    lib['STSPIN233']=[('Body',q.cut(mark),'IC'),('Pin1',mark,'Index'),('Leads',bundle(pads),'Tin')]
    for n,w,h,t,end,mat in [('R0603',1.6,.8,.45,.27,'IC'),('MLCC0805',2.,1.25,1.25,.31,'Ceramic'),
                             ('PTC1206',3.2,1.6,.85,.50,'Yellow')]:
        lib[n]=[('Centre',box(0,0,.025,w-2*end,h-.04,t-.05),mat),
                ('Caps',bundle([box(i*(w-end)/2,0,0,end,h,t) for i in [-1,1]]),'Tin')]
    # USB-C receptacle with mounting tangs, locating pins and contact tongue.
    shell=box(0,0,.06,8.94,7.3,3.2).edges('|Y').fillet(1.41)
    inside=box(0,-.55,.29,8.48,7.2,2.74).edges('|Y').fillet(1.23)
    tongue=box(0,-.08,1.34,6.65,6.26,.64,.22)
    tails=[];gold=[]
    for i in range(12):
        x=.5*(i-5.5)
        for z in [1.308,1.98]:gold.append(box(x,-.6,z,.21,4.6,.032,.045))
    for x in [-3.25,-2.45,-1.75,-1.25,-.75,-.25,.25,.75,1.25,2.45,3.25]:
        tails.append(box(x,4.06,0,.4 if abs(x)>2 else .24,.82,.12))
    for sign in [-1,1]:
        for y,d in [(3.13,1.22),(-1.05,.8)]:tails.append(box(4.32*sign,y,-1.86,.27,d,1.92))
        tails.append(disk(sign*2.89,2.6,-.7,.29,.76))
    lib['USB_C']=[('Shell',shell.cut(inside),'Tin'),('Tongue',tongue,'IC'),
                  ('Contacts',bundle(gold),'Gold'),('Pins',bundle(tails),'Tin')]
    return {n:lib[n] for n in sorted(set(package_names.values()))}

def controller(add):
    import csv
    from dimensions import FRONT,WIDTH
    path=Path('stator/Packages.3dshapes')
    path.mkdir(exist_ok=True)
    library=main_packages()
    for model,parts in library.items():
        a=cq.Assembly(name=model)
        for key,shape,mat in parts:a.add(shape,name=key,color=color(mat))
        a.export(str(path/(model+'.step')),write_pcurves=False)
    for row in csv.DictReader(open('order/Stator-CPL.csv')):
        ref=row['Designator']
        name=package_names[ref]
        for key,shape,mat in library[name]:
            body=shape.rotate((0,0,0),(0,0,1),float(row['Rotation']))
            add('Main_'+ref+'_'+name+'_'+key,
                body.translate((float(row['Mid X'])-WIDTH/2,float(row['Mid Y'])+FRONT,.8)),mat)

def fasteners(add):
    for which,span,z,length,bottom in [('Outer',40,.8,30,-22.6),('Inner',16,-12.1,25,-33.2)]:
        locations=[(x,y) for x in [-span,span] for y in [-span,span]]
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
    for i,name in enumerate(['5V','GND','SCL','SDA']):
        y=3.81-2.54*i
        end=-51-2.54*i
        low=-36.8
        u=35-2.1*i
        path=[(16,y,-33.2),(16,y,low),(u,y,low),(u,-44,low),(u,end,-24),(43,end,-8),(43,end,-.8)]
        part,lengths[name]=lead(path,.39)
        add('J1_'+name,part,['Red','Black','Yellow','Lime'][i])
        for tag,x,v,z in [('Sensor',16,y,-31.6),('Main',43,end,.8)]:
            joint=disk(x,v,z,.78,.38).edges('>Z').fillet(.3).union(disk(x,v,z-1.6,.18,1.6))
            add(tag+'_Solder'+str(i+1),joint,'Solder')
    return lengths
