"""Haptic Dial A, millimetres. Origin at PCB centre, +Z towards the hand."""
import math,json
from pathlib import Path
import cadquery as cq
from itertools import combinations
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
def add(name,obj,color,printas=None):
    assert obj.val().isValid(),name
    assy.add(obj,name=name,color=cq.Color(color))
    items[name]=obj.val()
    if printas and printas not in printables:
        printables[printas]=name
        obj.val().exportStl(str(path/(printas+'.stl')),tolerance=.035,angularTolerance=.095)
def move(obj,x,y):return obj.translate((x,y,0))
def flip(obj):return obj.rotate((0,0,0),(1,0,0),180)
# Mechanical envelopes of populated boards. Inventory and wiring live in KiCad.
add('Stator',drill(block(96,-.8,1.6,5).cut(cylinder(12,-1,2)),four(40),1.6,-1,2),'DARKGREEN')
add('Encoder',drill(block(40,-33.2,1.6,3),four(16),1.6,-34,4),'DARKGREEN')
add('AS5600',cq.Workplane('XY',origin=(0,0,-31.6)).box(3.9,4.9,1.75,centered=(True,True,False)),'BLACK')
# Chamfer-free bearing seats. Adjust slip fits after measuring the print.
frame=block(96,-22.6,14,5).cut(cylinder(8,-24,18))
frame=frame.cut(cylinder(9.55,-14.6,7)).cut(cylinder(9.55,-23.6,7))
frame=drill(frame,four(40)+four(16),1.7,-25,20)
frame=drill(frame,four(16),3.35,-12.1,5)
# Weight relief windows and a through hole for the three phase wires.
for i in range(4):
    window=cq.Workplane('XY',origin=(0,0,-24)).center(0,32).rect(54,15).extrude(17).edges('|Z').fillet(4)
    frame=frame.cut(window.rotate((0,0,0),(0,0,1),90*i))
frame=drill(frame,[(0,-40)],4,-24,17)
add('Frame',frame,'SLATEGRAY','frame')
for i,(x,y) in enumerate(four(40)):
    add(f'OuterSpacer{i}',move(cylinder(4,-8.6,7.8,1.7),x,y),'LIGHTGRAY','stator-spacer')
for i,(x,y) in enumerate(four(16)):
    add(f'InnerSpacer{i}',move(cylinder(3.5,-31.6,9,1.7),x,y),'LIGHTGRAY','encoder-spacer')
for i,z in enumerate([-14.6,-22.6]):
    add(f'Bearing{i}',cylinder(9.5,z,6,3),'LIGHTGRAY')
add('Axle',cylinder(3,-26,35),'GOLDENROD')
add('ThrustSpacer',cylinder(4.3,-8.6,2,3.07),'LIGHTGRAY','thrust-spacer')
# The two hub noses butt at z=0 inside the PCB bore. Two polymer dowels index them.
pts=ring(16,23)
rotor=cylinder(29,1.6,3.6,3.07).union(cylinder(10,0,1.6,3.07))
rotor=drill(rotor,pts,4.14,2.1,4)
rotor=drill(rotor,[(7.5,0),(-7.5,0)],1.06,-1,8)
cap=cylinder(29,5.2,1.4,3.07)
for i,(x,y) in enumerate(pts):
    for top in [True,False]:
        m=move(cylinder(4,2.1 if top else -5.1,3),x,y)
        add(('Upper' if top else 'Lower')+f'Magnet{i:02d}',m,'INDIANRED' if (i%2==0)==top else 'STEELBLUE')
add('UpperCarrier',rotor,'LIGHTGRAY','rotor')
add('LowerCarrier',flip(rotor),'LIGHTGRAY')
add('UpperLid',cap,'GRAY','retainer')
add('LowerLid',flip(cap),'GRAY')
for i,x in enumerate([-7.5,7.5]):add(f'Index{i}',move(cylinder(1,-5,10),x,0),'WHITE')
knob=cylinder(30,6.6,6).edges('>Z').fillet(1.4).cut(cylinder(3.25,6,3.7))
knob=drill(knob,ring(64,30.2),.83,6.4,6.5)
knob=drill(knob,[(0,24)],1.2,11.8,1.5)
add('Dial',knob,'DARKSLATEGRAY','knob')
# 0.20 mm axial play below the bearing. Shaft bottoms at z=-26, not inside magnet.
holder=cylinder(5.3,-28.7,5.0,3.07).union(cylinder(4.3,-23.7,.9,3.07))
add('PickupCup',holder,'LIGHTGRAY','encoder-cup')
add('PickupMagnet',cylinder(3,-28.5,2.5),'LIGHTGRAY')
# Broad phase followed by OCC Boolean checks on potential intersections.
def near(a,b):
    return all(min(getattr(a,q+'max'),getattr(b,q+'max'))-max(getattr(a,q+'min'),getattr(b,q+'min'))>.0001 for q in 'xyz')
hits={}
for (a,A),(b,B) in combinations(items.items(),2):
    if near(A.BoundingBox(),B.BoundingBox()):
        v=A.intersect(B).Volume()
        if v>1e-4:hits[a+' / '+b]=v
assert not hits,hits
assy.export(str(path/'HapticDial.step'))
print('Checked',len(items),'solids; no volume overlaps',flush=True)
Path('review/fit.json').write_text(json.dumps(dict(solids=len(items),nominal_intersections=hits,
    rotor_to_mask_mm=.8,magnet_to_mask_mm=1.3,pickup_to_package_mm=1.35,axial_float_mm=.2,
    scope='Nominal rigid envelopes. No wires, external ESC, mounting hardware, sensor passives, adhesive, flex or tolerance stack.'),indent=2)+'\n')
