"""Specialized check for this KiCad X2 export, not a CAM interpreter."""
import os,csv,json,re,math,collections
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1]);s=Path('manufacturing/layers')
cpl={r['Designator']:(float(r['Mid X']),float(r['Mid Y'])) for r in csv.DictReader(open('manufacturing/PA300-CPL.csv'))}
bom=[ref for row in csv.DictReader(open('manufacturing/PA300-BOM.csv')) for ref in row['Designator'].split(',')]
assert sorted(cpl)==sorted(bom)
holes=[];tools={}
for a in (s/'PA300-PTH.drl').read_text().splitlines():
 if re.match('^T[0-9]+C',a):t,d=a.split('C');tools[t]=float(d)
 elif re.match('^T[0-9]+$',a):tool=a
 elif a.startswith('X'):holes.append([*map(float,a[1:].split('Y')),tools[tool]])
with open('checks/drills.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['x_mm','y_from_bottom_mm','diameter_mm']);w.writerows(holes)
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
  for x,y,d in holes:assert min(math.dist((x,y),a) for a in flash)<.001,(layer,x,y)
 for name,v in g.items():
  if v['layer']!=layer:continue
  pts=[(x,160-y) for x,y in v['points']]
  for p,q in zip(pts,pts[1:]):
   assert (p,q,v['width']) in paths or (q,p,v['width']) in paths,(name,p,q)
   seen+=1
 print(layer,'verified winding strokes,',len(flash),'flashed coordinates')
assert set(pins)==set(cpl)
err=max(math.dist(cpl[r],[sum(a)/len(a) for a in zip(*pins[r])]) for r in cpl);assert err<.001
print(len(holes),'plated drills checked on F and B;',seen,'winding strokes;',len(cpl),'placements; max centroid error %.6f mm'%err)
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
