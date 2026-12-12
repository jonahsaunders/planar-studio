import bpy as b,os,math,json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1];p=root/'mechanical/stl'
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.max_bounces=4;s.cycles.use_denoising=False;s.render.resolution_x=2650;s.render.resolution_y=1160;s.render.resolution_percentage=100
s.world=b.data.worlds.new('light');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.62,.69,.79,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.48
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.08
def color(w):return tuple((int(w[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1.,)
def mat(name,c,m=0,r=.38):
 q=b.data.materials.new(name);q.use_nodes=True;w=q.node_tree.nodes.get('Principled BSDF')
 w.inputs['Base Color'].default_value=color(c);w.inputs['Metallic'].default_value=m;w.inputs['Roughness'].default_value=r;return q
pal=json.load(open(p/'palette.json'));pal['ferrite']='47494B';pal['tin']='DDE1E5';pal['mold']='23262C';pal['gold']='EFB94D'
mats={key:mat(key,v,.87 if key in ('gold','tin','lead') else .24 if key=='ferrite' else .04,.31 if key!='ferrite' else .45) for key,v in pal.items()}
for fn in p.glob('*.stl'):
 key=fn.stem;b.ops.wm.stl_import(filepath=str(fn))
 ob=b.context.object;ob.data.materials.append(mats[key]);ob.name=key
 if key=='fr4':
  m=mat('board','184429',.085,.465);nt=m.node_tree;w=nt.nodes['Principled BSDF']
  im=nt.nodes.new('ShaderNodeTexImage');im.image=b.data.images.load(str(root/'documents/PA300-top.png'));nt.links.new(im.outputs[0],w.inputs['Base Color'])
  ob.data.materials.append(m)
  uv=ob.data.uv_layers.new()
  for face in ob.data.polygons:
   if face.normal.z>.99:
    face.material_index=1
    for j in face.loop_indices:
     v=ob.data.vertices[ob.data.loops[j].vertex_index].co
     uv.data[j].uv=(v.x/484,v.y/160)
 else:
  be=ob.modifiers.new('radius','BEVEL');be.width=.18 if key in ('ferrite','mold','lid','film') else .048;be.segments=3;be.limit_method='ANGLE';be.use_clamp_overlap=False
  no=ob.modifiers.new('normals','WEIGHTED_NORMAL')
def txt(t,x,y,z,sz,mt,angle=0,front=False):
 b.ops.object.text_add(location=(x,y,z),rotation=(math.pi/2 if front else 0,0,angle));ob=b.context.object;ob.data.body=t
 ob.data.align_x='CENTER';ob.data.align_y='CENTER';ob.data.size=sz;ob.data.materials.append(mats[mt])
 if os.getenv('PA_FONT'):ob.data.font=b.data.fonts.load(os.environ['PA_FONT'])
txt('PA   /   300',432,108,48.02,6,'white');txt('L1    +    2.2 mH    /    4 A',432,99.5,48.02,3.1,'gold');txt('B2     ·     DEVELOPMENT',432,88,48.02,2,'band')
txt('T1      /      N 87',224,100,21.32,4,'band')
txt('E E L P    1 0 2',224,92,21.32,2.3,'band')
txt('4   :   14',224,46,21.32,4.5,'gold')
for y in [51,109]:txt('1μ  250V',132,y,19.53,2.25,'white',math.pi/2)
for x,ys in [(116.45,[39,63,97,121]),(327.44,[54,106]),(358.44,[54,106]),(388.44,[80])]:
 for y in ys:
  txt('4868' if x<200 else 'SiC',x,y-2.83,14.5,2.2,'band',front=True)
  txt('300 V' if x<200 else '1700 V',x,y-2.83,11.5,1.42,'band',front=True)
for x,y in [(101.5,41),(101.5,60),(101.5,99),(101.5,118)]:txt('4R7',x,y,2.62,1.5,'band')
def point(o,q):o.rotation_euler=(Vector(q)-o.location).to_track_quat('-Z','Y').to_euler()
def light(pos,energy,size,tint):
 b.ops.object.light_add(type='AREA',location=pos);o=b.context.object;o.data.energy=energy;o.data.size=size;o.data.color=tint;point(o,(232,80,0))
light((84,-225,440),3600000,415,(1,.95,.87));light((320,355,310),1650000,350,(.80,.90,1));light((590,-65,246),1100000,320,(1,.97,.86))
b.ops.mesh.primitive_plane_add(size=3800,location=(225,80,-20.5));b.context.object.data.materials.append(mat('surface','DBE3E2',0,.69))
b.ops.object.camera_add(location=(328,-320,592));cam=b.context.object;cam.data.clip_end=4000;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=555;point(cam,(242,80,5))
s.render.filepath=str(root/'documents/PA300-assembly.png')
b.ops.render.render(write_still=True)
