"""Specialized check for this KiCad X2 export, not a CAM interpreter."""
import os,csv,json,re,math,collections
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1]);s=Path('prototype/layers')
cpl={r['Designator']:(float(r['Mid X']),float(r['Mid Y'])) for r in csv.DictReader(open('prototype/CPL.csv'))}
bom=[ref for row in csv.DictReader(open('prototype/BOM.csv')) for ref in row['Designator'].split(',')]
assert sorted(cpl)==sorted(bom)

assert len(cpl)==52 and not (set(cpl)&set("U1 U2 U3 J4 J7 R31 R32 R33 R34 T1 L1 D8".split()))
poses={r["Designator"]:r for r in csv.DictReader(open("checks/placement-review.csv"))}
for r in csv.DictReader(open("prototype/CPL.csv")):
 t=poses[r["Designator"]]
 assert t["Layer"]==r["Layer"]=="T"
 assert abs(math.remainder(float(t["Rotation"])-float(r["Rotation"]),360))<.00001
 assert math.dist(cpl[r["Designator"]],(float(t["Mid X"]),float(t["Mid Y"])))<.00001
holes=[];tools={};slots=[]
for a in (s/'PA300-PTH.drl').read_text().splitlines():
 if re.match('^T[0-9]+C',a):t,d=a.split('C');tools[t]=float(d)
 elif re.match('^T[0-9]+$',a):tool=a
 elif a.startswith("X"):
  ends=[tuple(map(float,node[1:].split("Y"))) for node in a.split("G85")]
  start,end=ends[0],ends[-1]
  d=tools[tool]
  if start!=end:
   assert abs(start[1]-end[1])<.00001 and math.dist(start,end)>=d-1e-6
   slots.append((*start,*end,d))
  holes.append((round((start[0]+end[0])/2,6),round(start[1],6),round(math.dist(start,end)+d,6),d))
assert len(slots)==4 and len(set(holes))==len(holes)
pins0=list(csv.DictReader(open("checks/pads.csv")))
component_holes={(float(t["x"]),float(t["y"]),float(t["drill"]),float(t["drill_y"])) for t in pins0 if float(t["drill"])}
assert component_holes<=set(holes),component_holes-set(holes)
assert len([a for a in component_holes if a[2]==.25])==9
with open("checks/drills.csv","w",newline="") as f:
 w=csv.writer(f);w.writerow(["x_mm","y_from_bottom_mm","length_mm","width_mm"]);w.writerows(holes)
def space(a,b):
 x,y,w,h=a;u,v,c,d=b
 return math.hypot(max(abs(x-u)-(w-h+c-d)/2,0),y-v)-(h+d)/2
from itertools import combinations
pair=min((space(a,b),a,b) for a,b in combinations(holes,2))
assert pair[0]>=.2 and min(space(a,b) for a,b in combinations(component_holes,2))>=.45
print("Minimum nominal drill gap",pair,"with four plated USB slots")
expected=collections.Counter((t["ref"],float(t["x"]),float(t["y"])) for t in csv.DictReader(open("checks/paste.csv")))
seen0=collections.Counter()
for line in (s/"PA300-F_Paste.gtp").read_text().splitlines():
 if line.startswith("%TO.C,"):ref=line[6:-2]
 if line.startswith("%TD"):ref=""
 if line.startswith("X"):
  m=re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*",line)
  assert m,line
  seen0[ref,int(m[1])/1e6,int(m[2])/1e6]+=1
assert seen0==expected and {q[0] for q in seen0}==set(cpl),(seen0-expected,expected-seen0)
assert sum(seen0.values())==199
print("Matched every stencil aperture, including four U4 windows, D9 and R40. No excluded part has paste.")
g=json.load(open('../planar-plasma-300w/analysis/winding.json'))
pins=collections.defaultdict(list);seen=0
for layer,t in [('F','gtl'),('In1','g1'),('In2','g2'),('B','gbl')]:
 flash=set();paths=set();ref=None;ap={};dia=None
 for a in (s/('PA300-'+layer+'_Cu.'+t)).read_text().splitlines():
  if a.startswith('%TO.P,'):ref=a.split(',')[1]
  if a.startswith('%TD'):ref=None
  m=re.match(r'%ADD(\d+)C,([\d.]+)',a)
  if m:ap[int(m[1])]=float(m[2])
  if a.startswith('D') and a[1:-1].isdigit():dia=ap.get(int(a[1:-1]))
  if a.startswith('X'):
   m=re.match(r'X(-?\d+)Y(-?\d+)D(\d+)',a)
   x,y,k=int(m[1])/1e6,int(m[2])/1e6,int(m[3])
   if k==3:
    if ref in cpl and layer=='F':pins[ref].append((x,y))
    flash.add((x,y))
   if k==1:paths.add((prev,(x,y),dia))
   prev=x,y
 if layer in ('F','B'):
  for x,y,d,h in holes:assert min(math.dist((x,y),a) for a in flash)<.001,(layer,x,y)
 for name,v in g.items():
  if v['layer']!=layer:continue
  pts=[(x,160-y) for x,y in v['points']]
  for p,q in zip(pts,pts[1:]):
   assert (p,q,v['width']) in paths or (q,p,v['width']) in paths,(name,p,q)
   seen+=1
 print(layer,'verified winding strokes,',len(flash),'flashed coordinates')
assert set(pins)==set(cpl)
print(len(holes),"plated hole or slot centers checked on F and B,",seen,"winding strokes,",len(cpl),"placements")
edges=collections.defaultdict(set)
for a in (s/'PA300-Edge_Cuts.gm1').read_text().splitlines():
 if a.startswith('X'):
  m=re.match(r'X(-?\d+)Y(-?\d+)D(\d+)',a);e=(int(m[1])/1e6,int(m[2])/1e6)
  if int(m[3])==1:edges[prev].add(e);edges[e].add(prev)
  prev=e
assert all(len(v)==2 for v in edges.values())
assert len(edges)==32
count=0
while edges:
 q=[next(iter(edges))];count+=1
 while q:
  for other in edges.pop(q.pop(),set()):q.append(other)
assert count==4
print('Four closed profile loops. Confirm sidewall selection, orientation, solder and material with supplier.')
