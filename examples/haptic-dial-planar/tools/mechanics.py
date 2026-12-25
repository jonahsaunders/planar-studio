"""Haptic Dial C, millimetres. Origin at spindle, +Z towards the hand."""
import math,json
from pathlib import Path
import cadquery as cq
from itertools import combinations
from dimensions import WIDTH,DEPTH,FRONT,BACK,MOUNT,SHIFT
from models import box,controller,fasteners,color,colors
import sys
modules=Path("mechanical/modules")
modules.mkdir(parents=True,exist_ok=True)
mesh=Path("build/mesh");mesh.mkdir(parents=True,exist_ok=True)
records=[]
subsets={}
group="Stator"
path=Path('mechanical')
path.mkdir(exist_ok=True)
assy=cq.Assembly(name='HapticDial')
items={}
printables={}
def cylinder(r,z,h,bore=0):
    sketch=cq.Workplane('XY',origin=(0,0,z)).circle(r)
    if bore:sketch=sketch.circle(bore)
    return sketch.extrude(h)
def block(w,z,h,r=0):
    part=cq.Workplane('XY',origin=(0,0,z)).box(w,w,h,centered=(True,True,False))
    return part.edges('|Z').fillet(r) if r else part
def four(d):return [(i*d,j*d) for i in (-1,1) for j in (-1,1)]
def ring(n,r):
    return [(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n)) for i in range(n)]
def drill(obj,points,r,z,h):
    return obj.cut(cq.Workplane('XY',origin=(0,0,z)).pushPoints(points).circle(r).extrude(h))
def add(name,obj,material,printas=None):
    solid=obj.val()
    assert name not in items and solid.isValid(),name
    if group not in subsets:subsets[group]=cq.Assembly(name=group)
    subsets[group].add(obj,name=name,color=color(material))
    items[name]=solid
    records.append(dict(name=name,material=material,group=group))
    solid.exportStl(str(mesh/(name+'.stl')),tolerance=.045,angularTolerance=.13)
    if printas and printas not in printables:
        printables[printas]=name
        if '--print' in sys.argv or not (path/(printas+'.stl')).exists():
            solid.exportStl(str(path/(printas+'.stl')),tolerance=.035,angularTolerance=.095)
def move(obj,x,y):return obj.translate((x,y,0))
def flip(obj):return obj.rotate((0,0,0),(1,0,0),180)
print('Creating populated assemblies',flush=True)
stator=box(0,(FRONT+BACK)/2,-.8,WIDTH,DEPTH,1.6,5).cut(cylinder(12,-1,2))
stator=drill(stator,four(MOUNT),1.6,-1,2)
stator=drill(stator,[(-43,-50-SHIFT-i*2.54) for i in range(5)],.5,-1,2)
for i in [-1,1]:
    stator=drill(stator,[(20+i*2.89,-61.4-SHIFT)],.325,-1,2)
    for y,d in [(-60.87,1.7),(-65.05,1.2)]:
        stator=stator.cut(cq.Workplane('XY',origin=(20+i*4.32,y-SHIFT,-1)).slot2D(d,.6,90).extrude(2))
stator=drill(stator,[(0,-36.033018-2.6*i) for i in range(3)],.5,-1,2)
add('WindingBoard',stator,'PCB')
group='Controller'
controller(add)
group='Mount'
fasteners(add)
print('Building motor',flush=True)
# Chamfer-free bearing seats. Adjust slip fits after measuring the print.
frame=block(116,-22.6,14,5).cut(cylinder(8,-24,18))
frame=frame.cut(cylinder(9.55,-14.6,7)).cut(cylinder(9.55,-23.6,7))
frame=drill(frame,four(MOUNT),1.7,-25,20)
# Weight relief windows and an access hole below the winding test pads.
for i in range(4):
    window=cq.Workplane('XY',origin=(0,0,-24)).center(0,32).rect(54,15).extrude(17).edges('|Z').fillet(4)
    frame=frame.cut(window.rotate((0,0,0),(0,0,1),90*i))
frame=drill(frame,[(0,-40)],4,-24,17)
add('Frame',frame,'Frame','frame')
for i,(x,y) in enumerate(four(MOUNT)):
    add(f'OuterSpacer{i}',move(cylinder(4,-8.6,7.8,1.7),x,y),'Spacer','stator-spacer')
for i,z in enumerate([-14.6,-22.6]):
    add(f'BearingOuter{i}',cylinder(9.5,z,6,8.12).edges().fillet(.18),'Bearing')
    add(f'BearingInner{i}',cylinder(4.6,z,6,3).edges().fillet(.18),'Bearing')
    add(f'Shield{i}',cylinder(8.12,z+.25,5.5,4.6),'Seal')
group='Spindle'
add('Axle',cylinder(3,-26,35),'Gold')
add('ThrustSpacer',cylinder(4.3,-8.6,2,3.07),'Spacer','thrust-spacer')
# The two hub noses butt at z=0 inside the PCB bore. Two polymer dowels index them.
pts=ring(16,23)
rotor=cylinder(29,1.6,3.6,3.07).union(cylinder(10,0,1.6,3.07))
rotor=drill(rotor,pts,4.14,2.1,4)
rotor=drill(rotor,[(7.5,0),(-7.5,0)],1.06,-1,8)
cap=cylinder(29,5.2,1.4,3.07)
for i,(x,y) in enumerate(pts):
    for top in [True,False]:
        group='UpperRotor' if top else 'LowerRotor'
        m=move(cylinder(4,2.1 if top else -5.1,3),x,y)
        add(('Upper' if top else 'Lower')+f'Magnet{i:02d}',m,'North' if (i%2==0)==top else 'South')
group='UpperRotor'
# A rigid top flange holds the foil and insulating counterweight.
flange=cylinder(54.2,2.05,2.2,28.5)
for x,y in ring(12,36.6):
    flange=drill(flange,[(x,y)],5.85,1.9,3.)
add('UpperCarrier',rotor.union(flange),'Carrier','upper-rotor')
# Bond line is 0.05 mm on both halves. A small insulating gap separates them.
def sector(z,thickness,side):
    return cylinder(52.3,z,thickness,44.8).intersect(box(0,side*27.1,z-.1,110,54,thickness+.2))
add('AluminiumTarget',sector(1.85,.15,1),'Tin')
add('PETBalance',sector(1.70,.30,-1),'Hub')

add('UpperLid',cap,'Cover','retainer')
group='LowerRotor'
add('LowerCarrier',flip(rotor),'Carrier','lower-rotor')
add('LowerLid',flip(cap),'Cover')
group='Spindle'
for i,x in enumerate([-7.5,7.5]):add(f'Index{i}',move(cylinder(1,-5,10),x,0),'Hub')
group='Knob'
knob=cylinder(30,6.6,6).edges('>Z').fillet(1.4).cut(cylinder(3.25,6,3.7))
knob=drill(knob,ring(64,30.2),.83,6.4,6.5)
knob=drill(knob,[(0,24)],1.2,11.8,1.5)
add('Dial',knob,'Grip','knob')
# A painted index recessed 0.75 mm below the rim.
add('Pointer',move(cylinder(1.18,11.8,.05),0,24),'Orange')
group='Spindle'
# Bond the axial stop with a 0.20 mm running gap to the inner race.
add('ShaftCollar',cylinder(4.3,-25.8,3.,3.07),'Cover','shaft-collar')
(mesh/'index.json').write_text(json.dumps(dict(parts=records,colors=colors)))
print('Mesh ready. Checking volumes',flush=True)
# Broad phase followed by OCC Boolean checks on potential intersections.
def near(a,b):
    return all(min(getattr(a,q+'max'),getattr(b,q+'max'))-max(getattr(a,q+'min'),getattr(b,q+'min'))>.0001 for q in 'xyz')
hits={}
boxes={n:s.BoundingBox() for n,s in items.items()}
for (a,A),(b,B) in combinations(items.items(),2):
    if near(boxes[a],boxes[b]):
        v=A.intersect(B).Volume()
        if v>1e-4:
            print('Overlap',a,b,v,flush=True)
            hits[a+' / '+b]=v
# Check the sub-solids in each grouped package too.
for name,part in items.items():
    members=[(s,s.BoundingBox()) for s in part.Solids()]
    for (a,aa),(b,bb) in combinations(members,2):
        if near(aa,bb):
            volume=a.intersect(b).Volume()
            if volume>1e-4:hits[name+' internal']=volume
# USB-C overmould begins just beyond the socket mouth.
plug=box(20,-83.2-SHIFT,-1.,13,31,7).val()
grip=cylinder(30,6.6,6.2).val()
peripheral={e['name'] for e in records if e['group'] =='Controller'}
plug_bb,grip_bb=plug.BoundingBox(),grip.BoundingBox()
for name,part in items.items():
    if near(plug_bb,boxes[name]):
        vol=plug.intersect(part).Volume()
        if vol>1e-4:hits['USB plug / '+name]=vol
    if name in peripheral and near(grip_bb,boxes[name]):
        vol=grip.intersect(part).Volume()
        if vol>1e-4:hits['Grip sweep / '+name]=vol
sweep=cylinder(54.2,1.5,5.3).val()
for name in peripheral|{n for n in items if n.startswith('OuterScrew')}:
    if near(sweep.BoundingBox(),boxes[name]):
        v=sweep.intersect(items[name]).Volume()
        if v>1e-4:hits['Full sweep / '+name]=v
assert not hits,hits
for group,sub in subsets.items():
    sub.export(str(modules/(group+'.step')),write_pcurves=False)
    assy.add(sub)
assy.export(str(path/'HapticDial.step'),write_pcurves=False)
count=sum(len(part.Solids()) for part in items.values())
print('Checked',len(items),'items with',count,'solids',flush=True)
Path('review/fit.json').write_text(json.dumps(dict(solids=count,items=len(items),modules=list(subsets),
    stator_mm=[WIDTH,DEPTH],stm32_center_mm=[-14,-54.5-SHIFT],usb_center_mm=[20,-64-SHIFT],
    populated_main_parts=51,
    usb_plug_test_mm=[31,13,7],nominal_intersections=hits,rotor_to_mask_mm=.8,
    magnet_to_mask_mm=1.3,target_air_gap_mm=1.05,balance_gap_mm=.9,target_thickness_mm=.15,target_radii_mm=[44.8,52.3],sweep_radius_mm=54.2,axial_float_mm=.2,
    scope='Nominal rigid geometry. Package leads and connector details are simplified. No threads, adhesive, cable flex, tolerance stack, external power source or USB cable.'),indent=2)+'\n')
