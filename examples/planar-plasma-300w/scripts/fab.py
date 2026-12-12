"""Regression checks specific to this B2 KiCad Gerber dialect. No general CAM or safety certification."""
from pathlib import Path
import os, math, csv, re, itertools, zipfile
os.chdir(Path(__file__).resolve().parents[1])
layers=Path('manufacturing/layers')
def parse(ext):
 ref='';ap={};pos=None;ds=[];ps=[];tool=None
 for line in next(layers.glob('*.'+ext)).read_text().splitlines():
  if line.startswith('%TO.C,'):ref=line[6:-2]
  if line.startswith('%TO.P,'):ref=line.split(',')[1]
  if line.startswith('%TD'):ref=''
  m=re.match(r'%ADD(\d+)([A-Za-z]+),([.\dX-]+)',line)
  if m:ap[int(m[1])]=(m[2],list(map(float,m[3].split('X'))))
  if line.startswith('D') and line[1:-1].isdigit():tool=int(line[1:-1])
  q=re.match(r'X(-?\d+)Y(-?\d+)D(\d+)',line)
  if q:
   p=(int(q[1])/1e6,int(q[2])/1e6)
   if int(q[3])==3:ps.append((ref,p,ap.get(tool)))
   if int(q[3])==1:ds.append((pos,p,ap.get(tool)))
   pos=p
 return ps,ds
pins=list(csv.DictReader(open('checks/pads.csv')))
expected={(a['ref'],(float(a['x']),float(a['y']))) for a in pins if a['drill']=='0.0' and a['pin'] and not a['ref'].startswith('FID')}
paste,_=parse('gtp');mask={(n,p) for n,p,_ in parse('gts')[0]}
assert len(paste)==len(expected) and {(n,p) for n,p,_ in paste}==expected and expected<=mask
ar=[]
for n,p,(shape,a) in paste:
 assert shape=='RoundRect';r=a[0];w=2*(abs(a[1])+r);h=2*(abs(a[2])+r)
 ar.append((n,*p,w,h,(w*h-(4-math.pi)*r*r)/(.125*(2*(w+h)-8*r+2*math.pi*r))))
with open('checks/paste.csv','w',newline='') as f:
 o=csv.writer(f);o.writerow(['ref','x','y','width','height','area_ratio_at_125um']);o.writerows(ar)
print(len(ar),'apertures match SMT and mask centers. Minimum aperture area ratio at 125 um',min(q[-1] for q in ar))
holes=[tuple(map(float,r)) for r in list(csv.reader(open('checks/drills.csv')))[1:]]
edge=min(math.dist(a[:2],b[:2])-(a[2]+b[2])/2 for a,b in itertools.combinations(holes,2))
print('Minimum drill edge spacing',edge,'mm')
assert edge>.45
for ext in ['gtl','gbl','gts','gbs']:
 ps,ds=parse(ext);copper=ext in ('gtl','gbl')
 for y in ([1.7,158.3] if copper else [1.55,158.45]):
  for a,b in [(10,105),(105,121),(121,355),(355,371),(371,474)]:
   thin=a in [105,355]
   dia=(1.9 if thin else 3.4) if copper else (1.3 if thin else 3.1)
   assert ((a,y),(b,y),('C',[dia])) in ds,(ext,a,b,y,dia)
 if ext=='gtl':assert ((192,76.2),(192,83.8),('C',[3.4])) in ds
 if ext=='gbl':assert ((249,74),(249,86),('C',[2.4])) in ds
print('Both T1 links and all 40 spans on the two mask and two outer copper layers match EP-01.')
with zipfile.ZipFile('manufacturing/PA300-B2-CAM-REVIEW.zip') as z:
 assert z.testzip() is None and len(z.namelist())==11
 for n in z.namelist():assert z.read(n)==(layers/n).read_bytes()
print('CAM archive matches 11 generated layers and drill files.')
