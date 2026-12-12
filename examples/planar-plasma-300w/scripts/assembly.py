"""Compare KiCad's STEP export with the 58 model poses. Check nominal interferences and lead margins."""
from pathlib import Path
import os,sys,csv,re,math,itertools,json
from collections import defaultdict
import cadquery as cq
from scipy.optimize import linear_sum_assignment
import numpy as np
os.chdir(Path(__file__).resolve().parents[1])
path=Path('mechanical/PA300-B2.step')
src=Path('design/PA300/models')
def load(f):
 return cq.importers.importStep(str(f)).val().Solids()
def save(f,head,rows):
 with open('checks/'+f+'.csv','w',newline='') as h:
  w=csv.writer(h);w.writerow(head);w.writerows(rows)
mp={r['ref']:r for r in csv.DictReader(open('checks/models.csv')) if r['file']}
text=path.read_text()
steprefs=set(re.findall("NEXT_ASSEMBLY_USAGE_OCCURRENCE\\('\\d+','([A-Z]+[0-9]+)','',#5,",text))
assert steprefs==set(mp),steprefs^set(mp)
complete=load(path)
board=max(complete,key=lambda q:q.BoundingBox().xlen)
solids=[o for o in complete if o is not board]
assert board.isValid() and abs(board.BoundingBox().xlen-484)<.002
models={};placed={};material={};byref=defaultdict(list)
for ref,row in mp.items():
 name=row['file']
 if name not in models:
  file=src/name
  shapes=load(file)
  assert all(q.isValid() for q in shapes),name
  names=[re.sub('[0-9]+$','',s) for s in re.findall("NEXT_ASSEMBLY_USAGE_OCCURRENCE\\('\\d+','([^']+)'",file.read_text())]
  assert len(shapes)==len(names),(name,names,len(shapes))
  models[name]=list(zip(shapes,names))
 for j,(obj,mat) in enumerate(models[name]):
  idx=ref,j
  placed[idx]=obj.rotate((0,0,0),(0,0,1),float(row['rotation'])).translate((float(row['x']),float(row['y']),1.98))
  material[idx]=mat
def bbox(item):
 b=item.BoundingBox()
 return [b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax]
assert len(placed)==len(solids)
err=np.abs(np.array(list(map(bbox,placed.values())))[:,None,:]-np.array(list(map(bbox,solids)))[None,:,:]).max(2)
ix,iy=linear_sum_assignment(err)
print('Exported poses',len(mp),'models',len(models),'component solids',len(solids),'largest bound error mm',err[ix,iy].max())
assert err[ix,iy].max()<.002
stl=defaultdict(list);refs=list(placed);body=[]
for i,j in zip(ix,iy):
 key=refs[i];q=solids[j];ref=key[0]
 assert abs(q.Volume()-placed[key].Volume())<.002 and q.isValid()
 byref[ref].append(q);stl[material[key]].append(q)
 if q.BoundingBox().zmin<1.86 and q.BoundingBox().zmax>0:body.append((key,q))
pieces={ref:cq.Compound.makeCompound(items) for ref,items in byref.items()}
def gap(a,b):
 p=bbox(a);q=bbox(b)
 return math.sqrt(sum(max(p[i]-q[i+3],q[i]-p[i+3],0)**2 for i in range(3)))
pairs=[];hits=[]
for r,s in itertools.combinations(sorted(pieces),2):
 a,b=pieces[r],pieces[s];g=gap(a,b)
 if g>12:continue
 d=a.distance(b);pairs.append((r,s,round(d,5)))
 if d<.0001 and a.intersect(b).Volume()>1e-5:hits.append((r,s))
print('Pairs',math.comb(len(mp),2),'near pairs',len(pairs),'closest',sorted(pairs,key=lambda r:r[2])[:5],flush=True)
save('assembly-gaps',['ref_a','ref_b','min_body_gap_mm'],pairs)
# Restrict exact solid intersections to the through-board portions of the model.
for key,q in body:
 if q.intersect(board).Volume()>1e-5:hits.append((key,'PCB'))
print('Through-board solids checked',len(body),'solid interference',hits)
assert not hits
pads=[p for p in csv.DictReader(open('checks/pads.csv')) if float(p['drill']) and p['ref'] not in ('T1','J7')]
hole=[]
for p in pads:
 ref=p['ref'];x=float(p['x']);y=float(p['y']);d=float(p['drill'])
 candidate=[q for q in byref[ref] if bbox(q)[2]<0 and bbox(q)[5]>1.86 and (q.Center().x-x)**2+(q.Center().y-y)**2<1]
 # The shoulder on a lead is wider than the part passing through the hole.
 if ref=='D8':candidate=[q for q in byref[ref] if bbox(q)[2]<0 and bbox(q)[1]<y<bbox(q)[4]]
 assert len(candidate)==1,(ref,p['pin'])
 section=candidate[0].intersect(cq.Workplane('XY',origin=(x,y,.2)).box(4,4,1.3,centered=(True,True,False)).val())
 bb=section.BoundingBox()
 assert abs((bb.xmin+bb.xmax)*.5-x)<.002 and abs((bb.ymin+bb.ymax)*.5-y)<.002
 lead=max(bb.xlen,bb.ylen) if ref[0]=='H' or ref in ('C4','C8','D8','J1','J2','J5','J6','L1') else math.hypot(bb.xlen,bb.ylen)
 hole.append((ref,p['pin'],d,round(lead,5),round((d-lead)/2,5)))
assert min(a[-1] for a in hole)>0
save('fit',['ref','pin','bore_mm','nominal_lead_envelope_mm','radial_room_mm'],hole)
print('Pins / screws checked',len(hole),'smallest nominal radial margin',min(hole,key=lambda r:r[-1]))
print('T1 to laminate body',pieces['T1'].distance(board),'mm, T1 z bounds',bbox(pieces['T1'])[2::3])
if '--stl' in sys.argv:
 from models import palette
 target=Path('mechanical/stl');target.mkdir(exist_ok=True)
 palette.update(fr4='143A2E')
 stl['fr4']=[board]
 for y in (0,160):
  for x1,x2 in [(10,105),(121,355),(371,474)]:stl['gold'].append(cq.Workplane('XY',origin=((x1+x2)/2,y,.93)).box(x2-x1,.04,1.86).val())
 for key,arr in stl.items():
  cq.exporters.export(cq.Compound.makeCompound(arr),str(target/(key+'.stl')),tolerance=.04,angularTolerance=.14)
 (target/'palette.json').write_text(json.dumps(palette))
