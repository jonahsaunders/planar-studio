"""PA300 B3 only. Run on a copy, with KiCad CLI 10.0.6. Overwrites reports and CAM files."""
import csv,math,os,subprocess,zipfile
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'planar-plasma-300w'/'scripts'))
from convert_position import convert_positions
os.chdir(Path(__file__).resolve().parents[1])
board='design/PA300/PA300.kicad_pcb'; sch=board[:-3]+'sch'; base=Path('manufacturing')
for folder in ('documents','checks','manufacturing/layers','mechanical'):Path(folder).mkdir(parents=True,exist_ok=True)
def run(*a):subprocess.run(['kicad-cli',*a],check=True)
for src,task,f in [('sch','erc',sch),('pcb','drc',board)]:
 run(src,task,'--exit-code-violations','--severity-error','--severity-warning',*(['--refill-zones','--schematic-parity'] if src=='pcb' else []),'-o','checks/'+task+'.rpt',f)
run('sch','export','pdf','-o','documents/PA300-schematic.pdf',sch)
run('sch','export','netlist','--format','kicadxml','-o','checks/netlist.xml',sch)
xml=Path("checks/netlist.xml");xml.write_text(xml.read_text().replace(str(Path.cwd())+os.sep,"").replace("\\","/"))
run('sch','export','bom','--fields','Reference,Value,Footprint,Manufacturer,MPN,LCSC','--labels','Designator,Comment,Footprint,Manufacturer,MPN,LCSC','--exclude-dnp','-o','checks/parts.csv',sch)
fab=base/'layers'
run('pcb','export','gerbers','--use-drill-file-origin','--subtract-soldermask','--layers','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts','--precision','6','-o',str(fab)+'/',board)
run('pcb','export','drill','--format','excellon','--drill-origin','plot','--excellon-units','mm','--excellon-zeros-format','decimal','--excellon-separate-th','-o',str(fab)+'/',board)
with zipfile.ZipFile(base/'PA300-B3-CAM-REVIEW.zip','w',zipfile.ZIP_DEFLATED) as z:
 for src in sorted(fab.glob('*')):
  if src.suffix!='.gbrjob' and (src.suffix!='.drl' or '\nX' in src.read_text()):z.write(src,src.name)
run('pcb','export','pos','--format','csv','--units','mm','--use-drill-file-origin','--exclude-dnp','-o','checks/origin.csv',board)
convert_positions(Path('checks/origin.csv'),Path('checks/kistack.csv'))
idx={t['Designator']:t for t in csv.DictReader(open('checks/parts.csv'))}
points=[];items={}
for v in csv.DictReader(open('checks/kistack.csv')):
 ref=v['Designator'];p=idx[ref];ft=p['Footprint'].split(':')[-1]
 assert p['LCSC'].startswith('C')
 key=(p['Comment'],ft,p['LCSC'],p['MPN'],p['Manufacturer'])
 items.setdefault(key,[]).append(ref)
 x,y=float(v['Mid X']),float(v['Mid Y']);a=float(v['Rotation'])
 if ft.startswith('C_Rect'):dx=7.5
 elif ft.startswith('D_P600'):dx=10
 elif ft=='PA_TO247_2L':dx=5.44
 elif ft=='PA_TO247_3L':dx=5.45
 elif ft.startswith(('C_0','C_1','SOIC','D_SMB','R_0','R_2')):dx=0
 else:raise ValueError(ft)
 x+=dx*math.cos(math.radians(a));y+=dx*math.sin(math.radians(a))
 assert 0<x<484 and 0<y<160 and v['Layer']=='T'
 points.append([ref,f'{x:.4f}',f'{y:.4f}','T',f'{a%360:.1f}'])
assert set(idx)=={v[0] for v in points}
for n,h,rows in [('CPL',['Designator','Mid X','Mid Y','Layer','Rotation'],points),('BOM',['Comment','Designator','Footprint','LCSC Part #','MPN','Manufacturer','Qty'],[[comment,','.join(rr),ft,c,mpn,m,len(rr)] for (comment,ft,c,mpn,m),rr in items.items()])]:
 with (base/('PA300-'+n+'.csv')).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(h);w.writerows(rows)
print(len(points),'placements',len(items),'lines')
