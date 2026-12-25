"""Blender 4.3. Run after mechanics.py, export.py and check_copper.py.
blender -b -t 8 -noaudio --factory-startup --python-exit-code 1 --python tools/render.py -- Hero Mount Motor Controller Sensor GLB
"""
import bpy, bmesh, math, struct, sys, re, json
from mathutils import Vector, Matrix
from pathlib import Path
from math import radians, sin, cos, pi, hypot
args=sys.argv[sys.argv.index('--')+1:]
quick='draft' in args
sys.path.insert(0,str(Path('tools').resolve()))
from dimensions import WIDTH,FRONT
mesh=Path('build/mesh')
index=json.loads((mesh/'index.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.use_denoising=False
scene.cycles.samples=5 if quick else 64
scene.cycles.max_bounces=4
scene.cycles.use_adaptive_sampling=False
scene.cycles.sample_clamp_indirect=4
scene.render.image_settings.file_format='PNG' if quick else 'JPEG'
scene.render.image_settings.quality=95
scene.render.image_settings.color_mode='RGB'
scene.render.resolution_percentage=100
scene.render.film_transparent=False
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.77,.86,1.,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.63
# All transforms in mm until glTF export.
materials={}
def material(k,hexcode):
    m=bpy.data.materials.new(k)
    rgb=tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1.,)
    m.diffuse_color=rgb
    m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=rgb
    p.inputs['Roughness'].default_value=.38
    if k in ['Gold','Tin','Terminal','Solder','Screw','Bearing','Traces','Spacer']:
        p.inputs['Metallic'].default_value=.73
        p.inputs['Roughness'].default_value=.28
    if k in ['PCB','BluePCB','Carrier','Grip','Cover']:
        p.inputs['Coat Weight'].default_value=.25
        p.inputs['Coat Roughness'].default_value=.32
    materials[k]=m
for k,c in {**index['colors'],'Ground':'bfcbd1','Mark':'d5ddd9','Mask':'2b7564','Traces':'f2ab57','Carrier':'da973e','North':'c92717','South':'145daa','Grip':'172738'}.items():material(k,c)
objects={}
def add(name,verts,faces,mat,group,bevel=0):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.materials.append(materials[mat])
    data.update()
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    objects[name]=o
    o['assembly']=group
    if bevel and name not in ('WindingBoard','SensorBoard','MB1419','UpperCarrier','LowerCarrier','SolderLands','Frame'):
        data.polygons.foreach_set('use_smooth',[True]*len(data.polygons))
        data.set_sharp_from_angle(angle=radians(42))
        b=o.modifiers.new('Edge glint','BEVEL')
        b.width=bevel;b.segments=3;b.harden_normals=True
        b.angle_limit=radians(42)
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def load_stl(part):
    name=part['name']
    v={};f=[]
    for rec in struct.iter_unpack('<12fH',(mesh/(name+'.stl')).read_bytes()[84:]):
        face=tuple(v.setdefault(rec[i:i+3],len(v)) for i in (3,6,9))
        if len(set(face))==3:f.append(face)
    return add(name,list(v),f,part['material'],part['group'],.035 if part['group'] in ('Encoder','Controller') else .12)
for part in index['parts']:load_stl(part)
print('Loaded all mechanical parts',flush=True)
# Surface ribbons trace the actual winding paths. Display copper through mask.
def plot(name,group,z,mat,paths):
    v=[];f=[];ends=set()
    # Gerber strokes share endpoints. Deduplicate the discs and separate
    # them from the ribbon by 1 micron to avoid coplanar render artifacts.
    cap_z=z+math.copysign(.001,z)
    for points,width in paths:
        for (a,b),(c,d) in zip(points,points[1:]):
            length=hypot(d-b,c-a)
            if not length:continue
            x,y=(c-a)*width/(2*length),(d-b)*width/(2*length)
            i=len(v)
            v.extend([(a+y,b-x,z),(c+y,d-x,z),(c-y,d+x,z),(a-y,b+x,z)])
            f.append((i,i+1,i+2,i+3) if z>=0 or group=='Encoder' else (i+3,i+2,i+1,i))
        if len(points)==1 or name in ('Coils F.Cu','Coils B.Cu') or name.endswith((' routing',' legend')):
            for a,b in points:
                if (a,b,width) in ends:continue
                ends.add((a,b,width))
                i=len(v)
                steps=12 if len(points)==1 else 6
                v.extend((a+cos(j*2*pi/steps)*width/2,b+sin(j*2*pi/steps)*width/2,cap_z if len(points)>1 else z) for j in range(steps))
                cap=tuple(range(i,i+steps))
                f.append(cap if z>=0 or group=='Encoder' else cap[::-1])
    if v:add(name,v,f,mat,group)
copper=json.load(open('build/checked.json'))
for entry in copper['cfg']['physicalStack']:
    layer=entry['name']
    z={'F.Cu':.805,'B.Cu':-.805}.get(layer,.8-entry['centerHeightMm'])
    strokes=[(t['pts'],.30) for t in copper['tracks'] if t['layer']==layer]
    assert strokes
    plot('Coils '+layer,'Stator',z,'Traces',strokes)
for group,x0,y0,z in [('Stator',WIDTH/2,-FRONT,.816),('Encoder',20,20,-31.587)]:
    layers=[('F_Silkscreen.gto',False),('F_Cu.gtl',True)]
    if group=='Stator':layers.append(('B_Cu.gbl',True))
    for suffix,metal in layers:
        rear=suffix=='B_Cu.gbl'

        t=Path(f'build/{group}-plots/{group}-{suffix}').read_text()
        sizes={int(k):float(s) for k,s in re.findall(r'%ADD(\d+)C,([0-9.]+)\*%',t)}
        rectangles={}
        for k,aperture in re.findall(r'%ADD(\d+)RoundRect,([^*]+)',t):
            r,*corners,rotation=map(float,aperture.split('X'))
            rectangles[int(k)]=tuple(2*(r+max(map(abs,corners[j::2]))) for j in [0,1])
        for k,w,h in re.findall(r'%ADD(\d+)R,([0-9.]+)X([0-9.]+)',t):
            rectangles[int(k)]=float(w),float(h)
        strokes=[];pads=[];prev=None;winding=False
        for line in t.splitlines():
            if line.startswith('%TO.N,'):winding=line=='%TO.N,/WINDING*%'
            if line.startswith('%TD'):winding=False
            if m:=re.fullmatch(r'D(\d+)\*',line):tool=int(m[1])
            if m:=re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*',line):
                p=(int(m[1])/1e6-x0,int(m[2])/1e6-y0)
                if m[3]=='1' and tool in sizes:
                    if not winding or sizes[tool]==.32:
                        strokes.append(([prev,p],sizes[tool]))
                if m[3]=='3' and metal and group=='Encoder':
                    w,h=rectangles.get(tool,(0,0))
                    if w:pads.append(([(p[0]-w/2,p[1]),(p[0]+w/2,p[1])],h))
                    else:pads.append(([p],sizes[tool]))
                prev=p
        if rear:plot('Stator rear routing',group,-.806,'Mask',strokes)
        else:plot(group+(' routing' if metal else ' legend'),group,z-(.01 if metal else 0),'Mask' if metal else 'Legend',strokes)
        if pads:plot('Encoder pads',group,z-.007,'Gold',pads)
plot('Phase lands','Stator',.811,'Gold',[([(0,-36.033018-2.6*i)],2) for i in range(3)])
plot('Via lands','Stator',.81,'Traces',[([(t['x'],t['y'])],.70) for t in copper['vias']+copper['pads'] if not t.get('number','').endswith('.1') and t.get('number') not in ('A','B','C')])
plot('Via bores','Stator',.813,'Black',[([(t['x'],t['y'])],.30) for t in copper['vias']+copper['pads'] if not t.get('number','').endswith('.1') and t.get('number') not in ('A','B','C')])
font=bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',check_existing=True)
def label(txt,x,y,z,size,group='Controller',mat='Mark',back=False):
    data=bpy.data.curves.new(txt,'FONT')
    data.resolution_u=3;data.body=txt;data.font=font;data.align_x='CENTER';data.align_y='CENTER'
    data.size=size;data.materials.append(materials[mat])
    o=bpy.data.objects.new(txt,data);scene.collection.objects.link(o);o.location=(x,y,z)
    if back:o.rotation_euler.x=pi
    o['assembly']=group
    objects[o.name]=o
# Top lands and traces at the same datum as the assembly files.
lands=[];holes=[]
for ref,num,x,y,w,h in json.load(open('build/lands.json')):
    if ref in ('J2','J3') and num!='1':lands.append(([(x,y)],w))
    else:lands.append(([(x-w/2,y),(x+w/2,y)],h))
    if ref in ('J2','J3'):holes.append(([(x,y)],1.))
plot('Controller vias','Stator',.809,'Mask',[([(x,-y)],.55) for net,w,layer,pt in json.load(open('tools/routing.json'))
     if layer=='via' for x,y in [pt]])
plot('Main lands','Stator',.813,'Gold',lands)
plot('Back lands','Stator',-.813,'Gold',[([(x,y)],1.7) for [(x,y)],_ in holes])
plot('Back drills','Stator',-.815,'Black',holes)
plot('Main holes','Stator',.815,'Black',holes+ [([(0,-36.033018-2.6*i)],1.) for i in range(3)])
from parts import pos
def chip(ref,txt,dy,z,size):
    x,y,_=pos[ref]
    label(txt,x,dy-y,z,size)
chip('U1','STM32',.75,2.414,1.67)
chip('U1','G431CB',-.88,2.414,1.28)
chip('U2','SPIN',.35,1.814,.79)
chip('U2','233',-.35,1.814,.72)
chip('U3','CH340N',0,2.564,1.15)
chip('F1','050',0,1.664,.97)
for ref in ['R1','R2','R3']:chip(ref,'0',0,1.27,.67)
label('AS5600',0,0,-29.84,1.06,'Encoder')
print('Finished artwork',flush=True)
def point_camera(obj,direction):
    obj.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
def light(name,position,energy,width,shade):
    lamp=bpy.data.lights.new(name,type='AREA');lamp.energy=energy;lamp.shape='DISK'
    lamp.size=width;lamp.color=shade
    obj=bpy.data.objects.new(name,lamp);scene.collection.objects.link(obj)
    obj.location=position;point_camera(obj,Vector((18,-8,-5))-Vector(position))
light('Key',(-80,-95,170),335000,125,(1,.93,.83))
light('Strip',(125,80,105),290000,95,(.82,.94,1))
light('Fill',(120,-135,50),130000,100,(.92,.95,1))
light('Edge',(-120,80,35),155000,85,(1,.95,.89))
camera=bpy.data.objects.new('Studio camera',bpy.data.cameras.new('Orthographic'))
camera.data.type='ORTHO'
camera.data.clip_end=1800
scene.collection.objects.link(camera)
scene.camera=camera
bpy.ops.mesh.primitive_plane_add(size=1600)
floor=bpy.context.object
floor.data.materials.append(materials['Ground'])
def shoot(name,direction,ratio,ground=-42.62,crop=None):
    floor.location.z=ground
    point_camera(camera,Vector(direction)*-1)
    bpy.context.view_layer.update()
    axes=camera.rotation_euler.to_matrix()
    coords=[axes.transposed()@(o.matrix_world@Vector(p)) for o in scene.objects
            if o!=floor and o.type in ('MESH','FONT') and not o.hide_render for p in o.bound_box]
    box=[(min(c[i] for c in coords),max(c[i] for c in coords)) for i in range(3)]
    centre=Vector([(lo+hi)*.5 for lo,hi in box])
    camera.location=axes@(centre+Vector((0,0,500)))
    w,h=[hi-lo for lo,hi in box[:2]]
    camera.data.ortho_scale=max(w,h*ratio)*1.095/min(1,ratio)
    if crop:
        camera.location=Vector(crop[:3])+axes@Vector((0,0,500))
        camera.data.ortho_scale=crop[3]
    sz=800 if quick else 1440
    scene.render.resolution_x=round(sz*min(1,ratio))
    scene.render.resolution_y=round(sz/max(1,ratio))
    scene.render.filepath=str(Path('build' if quick else 'review')/(name+('.png' if quick else '.jpg')))
    bpy.ops.render.render(write_still=True)
def show(groups):
    for name,o in objects.items():o.hide_render=o['assembly'] not in groups
if 'Hero' in args:shoot('Hero',(.32,-1,1.48),1.02)
if 'Mount' in args:shoot('Mount',(.045,-1,1.26),2.35,crop=(0,-50,2,105))
if 'Sensor' in args:
    show(['Encoder'])
    shoot('Sensor',(.34,-1,1.9),1.1,-33.21)
if 'Controller' in args:
    show(['Controller','Stator'])
    shoot('Controller',(.02,-1,2.35),1.65,-1,crop=(-9,-51,1.5,33))
if 'Motor' in args:
    show(['Knob','Spindle','Stator','UpperRotor','LowerRotor','Controller'])
    for n,o in objects.items():
        if n in ['PickupCup','PickupMagnet','ThrustSpacer']:o.hide_render=True
        o.location.z+=dict(UpperRotor=52,LowerRotor=-66,Knob=104).get(o['assembly'],0)
        if n=='UpperLid':o.location.z+=25
        if n.startswith('LowerMagnet'):o.location.z+=21
        if n=='LowerLid':o.location.z-=9
    edge=bpy.data.lights['Edge']
    power=edge.energy
    edge.energy=0
    shoot('Motor',(.96,-.38,.485),.7,-86)
    edge.energy=power
    for n,o in objects.items():
        o.location.z-=dict(UpperRotor=52,LowerRotor=-66,Knob=104).get(o['assembly'],0)
        if n=='UpperLid':o.location.z-=25
        if n.startswith('LowerMagnet'):o.location.z-=21
        if n=='LowerLid':o.location.z+=9
if 'GLB' in args:
    bpy.ops.object.select_all(action='DESELECT')
    groups={}
    for n,o in objects.items():
        o.hide_render=False
        o.select_set(True)
        g=o['assembly']
        if g not in groups:
            root=bpy.data.objects.new(g,None)
            scene.collection.objects.link(root)
            root.scale=(.001,)*3
            root.select_set(True)
            groups[g]=root
        o.parent=groups[g]
        o.modifiers.clear()
        if o.type=='MESH' and len(o.data.polygons)>3700 and n in {r['name'] for r in index['parts']}:
            # Keep fillets in the STEP models, decimate only the preview meshes.
            d=o.modifiers.new('Preview','DECIMATE')
            d.ratio=.22 if n.startswith(('Phase_','J1_','Bearing','Foot','OuterScrew','InnerScrew')) else .54
            d.use_collapse_triangulate=True
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=str(Path('mechanical/HapticDial.glb').resolve()),
        export_format='GLB',use_selection=True,export_apply=True,export_animations=False,
        export_cameras=False,export_lights=False,export_texcoords=False,export_yup=True)
    for o in objects.values():o.parent=None
if 'Section' in args:
    show(['Knob','Spindle','Stator','UpperRotor','LowerRotor','Mount','Encoder'])
    for n,o in objects.items():
        if o.hide_render:continue
        if o.type=='FONT':
            o.hide_render=True
            continue
        if n.startswith(('Outer','Inner','Foot','Tray','Coils In')):o.hide_render=True;continue
        if min(p[1] for p in o.bound_box)>=0:continue
        if max(p[1] for p in o.bound_box)<=0:o.hide_render=True;continue
        o.modifiers.clear()
        m=bmesh.new()
        m.from_mesh(o.data)
        cut=bmesh.ops.bisect_plane(m,geom=list(m.verts)+list(m.edges)+list(m.faces),
            plane_co=(0,0,0),plane_no=(0,1,0),clear_inner=True,dist=.0001)
        edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if edges and not n.startswith(('Coils','Via','Stator ','Encoder ')):
            fill=bmesh.ops.holes_fill(m,edges=edges,sides=0)
            for face in fill['faces']:face.smooth=False
            bmesh.ops.recalc_face_normals(m,faces=list(m.faces))
        m.to_mesh(o.data);m.free()
        o.data.update()
    shoot('Section',(.15,-1,.36),1.62,-42.63)
