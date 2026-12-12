"""Build the local B2 footprint models. Z=0 is the top copper seating surface.
Dimensions in mm. Mechanical envelopes only. Requires CadQuery.
"""
from pathlib import Path
import os, math, json
import cadquery as cq
os.chdir(Path(__file__).resolve().parents[1])
dest=Path('design/PA300/models'); dest.mkdir(exist_ok=True)
palette={'mold':'252932','tin':'B7BECA','gold':'D9A454','ferrite':'34373A','ceramic':'A9906E','cap':'244F7B',
         'lead':'C6C9CD','carrier':'BE7441','glass':'18403C','white':'F1EFE1','wire':'304A56','band':'DFDACC','cer':'E8E4D7'}
def box(x,y,z,w,d,h,r=0):
 a=cq.Workplane('XY',origin=(x,y,z)).box(w,d,h,centered=(True,True,False))
 return a.edges('|Z').fillet(r) if r else a
def rod(x,y,z,r,h):return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)
def axial(x,z,r,l):return cq.Workplane('YZ',origin=(x,0,z)).circle(r).extrude(l)
def opening(x,y,z,r,d):return cq.Workplane('XZ',origin=(x,y,z)).circle(r).extrude(d)
def add(x,material='tin'):
 s=x.val()
 assert s.isValid()
 a.add(s,name=material+str(len(a.objects)),color=cq.Color(*[int(palette[material][i:i+2],16)/255 for i in (0,2,4)]))
def model(key):
 global a
 a=cq.Assembly(name=key)
 if key in ['R0805','R2512','C0805','C1206']:
  w,d,h,tc={'R0805':(2,1.25,.49,.34),'R2512':(6.3,3.2,.59,.58),'C0805':(2,1.25,1.24,.35),'C1206':(3.2,1.6,1.6,.48)}[key]
  r=key[0]=='R'
  add(box(0,0,.035,w-2*tc,d-.02,h-.06),'cer' if r else 'ceramic')
  if r:add(box(0,0,h-.025,w-2*tc-.04,d-.04,.036,.04),'mold')
  for s in (-1,1):add(box(s*(w-tc)/2,0,0,tc,d,h,.045))
 elif key=='ES2J':
  add(box(0,0,.12,4.5,3.62,2.24,.22),'mold')
  add(box(-1.54,0,2.36,.63,3.51,.025),'band')
  for s in (-1,1):
   add(box(s*2.53,0,0,.56,2.08,1.23).union(box(s*1.97,0,0,.56,2.08,.12)))
 elif key=='PHE426':
  add(box(7.5,0,.25,18,9.5,17.25,.45),'cap')
  for x in (0,15):add(rod(x,0,-3.5,.4,3.75))
 elif key=='30KPA':
  add(axial(5.4,4.8,4.35,9.2),'mold')
  add(axial(6.35,4.8,4.4,1).cut(axial(6.3,4.8,4.35,1.2)),'band')
  for x,sgn in [(0,1),(20,-1)]:
   # Sweep the bent leads without overlapping the molded case.
   line=cq.Workplane('XZ').moveTo(x,-3.5).lineTo(x,3.3).threePointArc((x+sgn*1.5*(1-math.sqrt(.5)),3.3+1.5*math.sqrt(.5)),(x+sgn*1.5,4.8)).lineTo(x+sgn*5.4,4.8)
   add(cq.Workplane('XY',origin=(x,0,-3.5)).circle(.61).sweep(line))
 elif key in ('XH4','XH6'):
  n=int(key[-1]);m=(n-1)*1.25
  housing=box(m,.475,.1,2.5*n+2.5,5.75,6.9,.2).cut(box(m,.475,1.5,2.5*n+1.1,4.35,7))
  for j in range(n):
   x=2.5*j
   housing=housing.cut(box(x,0,0,.65,.65,2))
   add(box(x,0,-3.4,.64,.64,9.1),'gold')
  for x in (.5,2*m-.5):housing=housing.cut(box(x,-2.175,3,.95,1.7,5))
  add(housing,'white')
 elif key in ('IRFP4868','C6D10170H'):
  fet=key.startswith('IR')
  pitch=5.45 if fet else 5.44
  w=15.9 if fet else 16.1;d=5.15 if fet else 5.2;h=20.8 if fet else 21.1
  # All live tabs face local +Y. Oversized shoulder above the narrow solder tail.
  z=5.5;back=2.4
  hole=opening(pitch,5,z+h-5.75,1.8,11)
  add(box(pitch,back-(d+.43)/2,z,w,d-.43,h,.35).cut(hole),'mold')
  add(box(pitch,back-.215,z+.9,w-1.9,.43,h-1.7,.14).cut(hole))
  for x in ([0,pitch,pitch*2] if fet else [0,pitch*2]):
   add(box(x,0,-3.5,1.2,.62,4.8).union(box(x,0,1.3,2.03,.62,z-1.3)),'lead')
  add(opening(0,back-d,z+2,.42,.025),'band')
 elif key.startswith('SOIC'):
  wide=key=='SOIC16W';n,w,d,h,x=(8,7.5,10.3,2.48,4.65) if wide else (7,3.9,8.65,1.52,2.475)
  add(box(0,0,.18,w,d,h,.22),'mold')
  add(rod(-w/2+.65,d/2-.7,h+.18,.31,.03),'band')
  for j in range(n):
   y=(.5*(n-1)-j)*1.27
   for s in (1,-1):
    toe=.56 if not wide else .78
    u=x-toe/2
    add(box(s*x,y,0,toe,.42,.16).union(box(s*(u+.075),y,.16,.15,.42,.5*h)).union(box(s*(w/2+u+.15)/2,y,.16+.5*h,u+.15-w/2,.42,.16)))
 elif key=='EELP102':
  for bottom in (False,True):
   q=box(0,0,12.3,37.5,102.4,7)
   for y,d in [(0,14.6),(47.1,8.2),(-47.1,8.2)]:q=q.union(box(0,y,-1,37.5,d,13.3))
   if bottom:q=q.rotate((0,0,-1),(1,0,-1),180)
   add(q,'ferrite')
   for y in (24.7,-24.7):
    # Insulating saddle concept. No structural or dielectric rating.
    q=box(0,y,.5,39,30,11.8,.6).cut(box(0,y-.1,1.9,42,26,9.1))
    if bottom:q=q.rotate((0,0,-1),(1,0,-1),180)
    add(q,'carrier')
 elif key=='Choke':
  add(box(0,0,1,62,52,43,3),'glass')
  add(box(0,0,44,61,51,2,2.5),'mold')
  for x in (-23,23):add(rod(x,0,-3.5,.87,4.5))
 elif key=='Pigtail':
  add(rod(0,0,-3.5,.69,5.4),'lead')
  add(rod(0,0,1.9,1.95,15.1),'wire')
 elif key=='M3':
  add(rod(0,0,.45,2.75,2.55).cut(cq.Workplane('XY',origin=(0,0,1.7)).polygon(6,2.92).extrude(2)).union(rod(0,0,-6,1.45,6.45)))
  add(rod(0,0,0,3.5,.45).cut(rod(0,0,-.1,1.62,.7)),'gold')
 else:raise ValueError(key)
 a.export(str(dest/(key+'.step')))
 print(key, len(a.objects)-1)
if __name__=='__main__':
 for key in ['R0805','R2512','C0805','C1206','ES2J','PHE426','30KPA','XH4','XH6','IRFP4868','C6D10170H','SOIC14','SOIC16W','EELP102','Choke','Pigtail','M3']:model(key)
