"""Local STEP review using Open Cascade (cadquery-ocp). All dimensions in mm."""
import os,sys
from pathlib import Path
if os.environ.get("OCPLIB"):
    pkg=Path(os.environ['OCPLIB'])
    dlls=[os.add_dll_directory(str(pkg/p)) for p in ['cadquery_ocp.libs','vtk.libs','vtkmodules','OCP','.'] if (pkg/p).is_dir()]
    sys.path.append(str(pkg))
import OCP.OCP as occ
os.chdir(Path(__file__).resolve().parents[1])
import math,itertools,csv,re
from collections import defaultdict
from types import SimpleNamespace
from functools import cached_property
from OCP.OCP.gp import gp_Trsf,gp_Vec,gp_Ax1,gp_Pnt,gp_Dir
from OCP.OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.OCP.BRepGProp import BRepGProp
from OCP.OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
class Part:
 def __init__(self,s):self.s=s
 @cached_property
 def B(self):
  b=occ.Bnd.Bnd_Box()
  occ.BRepBndLib.BRepBndLib.AddOptimal_s(self.s,b,False,False)
  return b.Get()
 def move(self,x,y,deg):
  t=gp_Trsf()
  t.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(0,0,1)),math.radians(deg))
  t.SetTranslationPart(gp_Vec(x,y,1.98))
  return Part(BRepBuilderAPI_Transform(self.s,t,False).Shape())
 @cached_property
 def mass(self):
  props=occ.GProp.GProp_GProps()
  BRepGProp.VolumeProperties_s(self.s,props)
  return props.Mass()
 def valid(self):return occ.BRepCheck.BRepCheck_Analyzer(self.s).IsValid()
 def distance(self,other):
  q=BRepExtrema_DistShapeShape(self.s,other.s);assert q.IsDone()
  return q.Value()
 def common(self,other):
  q=BRepAlgoAPI_Common(self.s,other.s);assert q.IsDone()
  return Part(q.Shape())
def load(f):
 r=occ.STEPControl.STEPControl_Reader();assert r.ReadFile(str(f))==occ.IFSelect.IFSelect_RetDone
 assert r.TransferRoots()
 a=occ.TopExp.TopExp_Explorer(r.OneShape(),occ.TopAbs.TopAbs_SOLID)
 o=[]
 while a.More():
  q=Part(a.Current())
  assert q.valid()
  o.append(q);a.Next()
 return o
def err(a,b):return max(abs(i-j) for i,j in zip(a.B,b.B))
def group(items):
 b=occ.BRep.BRep_Builder();g=occ.TopoDS.TopoDS_Compound();b.MakeCompound(g)
 for i in items:b.Add(g,i.s)
 return Part(g)
def gap(a,b):return math.sqrt(sum(max(x-y,t-z,0)**2 for x,y,t,z in zip(a.B[:3],b.B[3:],b.B[:3],a.B[3:])))
def rows(n):return list(csv.DictReader(open('checks/'+n+'.csv')))
path=Path(os.environ.get('C3_STEP','PA300-C3.step'))
allparts=load(path);board=max(allparts,key=lambda t:t.B[3]-t.B[0]);allparts.remove(board)
print('STEP body and solids',board.B,len(allparts),flush=True)
models={};pieces={};refs=defaultdict(list);errs=[];through=[]
for row in rows('models'):
 if not row['file']:continue
 name=row['file'];ref=row['ref']
 if name not in models:models[name]=load(Path(name.replace("$"+"{KIPRJMOD}","hardware").replace("$"+"{KICAD10_3DMODEL_DIR}",os.environ["KICAD10_3DMODEL_DIR"])))
 for s in models[name]:
  a=s.move(*[float(row[k]) for k in ['x','y','rotation']])
  b=min(allparts,key=lambda t:err(t,a));allparts.remove(b)
  e=err(a,b);assert e<.002 and abs(a.mass-b.mass)<.002,(ref,name,e)
  errs.append(e);refs[ref].append(b)
  if b.B[2]<1.86 and b.B[5]>0:through.append((ref,b))
 pieces[ref]=group(refs[ref])
assert not allparts
print('Models, poses, max error mm',len(models),len(pieces),max(errs),flush=True)
pairs={};n=0
for r,s in itertools.combinations(sorted(pieces),2):
 n+=1;a,b=pieces[r],pieces[s]
 if gap(a,b)>12:continue
 d=a.distance(b)
 pairs[r,s]=round(d,5)
 if d<.0001:assert a.common(b).mass<1e-5,(r,s)
print(n,'pairs,',len(pairs),'near',sorted(pairs.items(),key=lambda x:x[1])[:5],flush=True)
with open("checks/assembly-gaps.csv","w",newline='') as f:
 w=csv.writer(f);w.writerow(["ref_a","ref_b","min_body_gap_mm"]);w.writerows([[*k,v] for k,v in pairs.items()])
for ref,b in through:assert b.common(board).mass<1e-5,ref
print(len(through),'solids clear laminate. T1 to board',pieces['T1'].distance(board),flush=True)
fit=[]
for row in rows('pads'):
 r=row['ref'];d=float(row['drill']);p=row['pin']
 if not d or r in ('T1','J7','U4','J3'):continue
 x,y=float(row['x']),float(row['y'])
 block=Part(BRepPrimAPI_MakeBox(gp_Pnt(x-2,y-2,.2),4,4,1.3).Shape())
 options=[a.common(block) for a in refs[r] if gap(a,block)<1e-6]
 b,=[t.B for t in options if t.mass>1e-6]
 assert abs((b[0]+b[3])/2-x)<.002 and abs((b[1]+b[4])/2-y)<.002
 w=(math.hypot if r.startswith('Q') or r in ('D3','D4','D5','D6','D7') else max)(b[3]-b[0],b[4]-b[1])
 fit.append((r,p,d,round(w,5),round((d-w)/2,5)))
print(len(fit),'pins, smallest margin',min(fit,key=lambda x:x[-1]))
assert len(fit)==62 and min(v[-1] for v in fit)>0
with open('checks/fit.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(["ref","pin","bore_mm","nominal_lead_envelope_mm","radial_room_mm"]);w.writerows(fit)
