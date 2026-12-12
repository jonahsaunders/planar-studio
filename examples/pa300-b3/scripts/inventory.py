"""Extract the as-placed model map and audit connection names using KiCad 10."""
import pcbnew as k
from pathlib import Path
import csv,os,xml.etree.ElementTree as ET
os.chdir(Path(__file__).resolve().parents[1])
root=Path('design/PA300')
b=k.LoadBoard(str(root/'PA300.kicad_pcb'))
fp={f.GetReference():f for f in b.GetFootprints()}
cpl={p['Designator'] for p in csv.DictReader(open('manufacturing/PA300-CPL.csv'))}
parts={}
for p in csv.DictReader(open('manufacturing/PA300-BOM.csv')):
 refs=p['Designator'].split(',');assert len(refs)==int(p['Qty'])
 for ref in refs:
  assert ref not in parts;parts[ref]=p
assert set(parts)==cpl and len(cpl)==44
assert 'J3' not in cpl and 'J4' not in cpl and 'J7' not in cpl
assert all(parts[r]['LCSC Part #']==part for refs,part in [('C2 C3 C6 C7','C14860'),('D1 D2','C2924102'),('R18 R19','C25480')] for r in refs.split())
data=[];nets={};pads=[]
for ref,f in sorted(fp.items()):
 name=str(f.GetFPID().GetLibItemName())
 if ref in cpl:assert parts[ref]['Footprint']==name
 category='placement' if ref in cpl else ('hardware' if ref.startswith('H') else 'magnetic' if ref in ('L1','T1') else 'wire')
 if ref in ['FID1','FID2','FID3','J7']:
  assert len(f.Models())==0
  category='native copper' if ref!='J7' else 'DNP pair'
  model=''
 else:
  assert len(f.Models())==1,ref
  model=f.Models()[0].m_Filename
  assert model.startswith('$'+'{KIPRJMOD}/models/') and (root/model.split('/',1)[1]).is_file()
  assert model in (root/'PA.pretty'/(name+'.kicad_mod')).read_text()
  model=model.split('/')[-1]
 p=f.GetPosition()
 data.append([ref,category,name,model,p.x/1e6,round(160-p.y/1e6,7),f.GetOrientationDegrees()])
 for a in f.Pads():
  n=a.GetNetname().lstrip('/');i=a.GetNumber();p=a.GetPosition()
  pads.append([ref,i,n,p.x/1e6,round(160-p.y/1e6,7),a.GetDrillSize().x/1e6])
  if not ref.startswith('FID'):nets[ref+'.'+i]=n
for name,head,rows in [('models',['ref','scope','footprint','file','x','y','rotation'],data),('pads',['ref','pin','net','x','y','drill'],pads)]:
 with open('checks/'+name+'.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(head);w.writerows(rows)
netlist=ET.parse('checks/netlist.xml')
sch={t.get('ref')+'.'+t.get('pin'):n.get('name').lstrip('/') for n in netlist.findall('.//nets/net') for t in n}
assert nets==sch,(nets.items()^sch.items())
# Independent pin schedule. Includes the two intentional printed winding transitions.
expected={}
for j,g in enumerate(['A','B']):
 pair=str(2*j+1),str(2*j+2)
 expected['U'+str(j+1)]=['HI_'+g,'LI_'+g,'PRI_GND','PERMIT','PRI_GND','LO_'+g,'BIAS',None,None,None,'SW_'+g,'HO_'+g,'HB_'+g,None]
 expected['D'+str(j+1)]=['HB_'+g,'BOOT_'+g]
 expected['R'+str(18+j)]=['BIAS','BOOT_'+g]
 expected['Q'+pair[0]]=['GH_'+g,'LINK_P','SW_'+g]
 expected['Q'+pair[1]]=['GL_'+g,'SW_'+g,'PRI_GND']
 for i,ns in enumerate([['HB_'+g,'SW_'+g],['BIAS','PRI_GND'],['BIAS','PRI_GND'],['LINK_P','PRI_GND']]):expected['C'+str(4*j+i+1)]=ns
 for i,ns in enumerate([['HO_'+g,'GH_'+g],['LO_'+g,'GL_'+g],['GH_'+g,'SW_'+g],['GL_'+g,'PRI_GND']]):expected['R'+str(4*j+i+1)]=ns
 expected['D'+str(3+2*j)]=['RECT_P','SEC_'+g]
 expected['D'+str(4+2*j)]=['SEC_'+g,'RECT_N']
expected.update(U3=['VLOGIC','DGND','IN_AH','IN_AL','IN_BH','IN_BL',None,'DGND','PRI_GND','PERMIT','LI_B','HI_B','LI_A','HI_A','PRI_GND','VHOT'],
 J1=['LINK_P'],J2=['PRI_GND'],J3=['VLOGIC','DGND','IN_AH','IN_AL','IN_BH','IN_BL'],J4=['VHOT','PRI_GND','PERMIT','BIAS'],J5=['OUT_P'],J6=['RECT_N'],J7=['SEC_A','SEC_B'],
 T1=['SW_A','SW_B','SEC_A','SEC_B'],L1=['RECT_P','OUT_P'],D7=['RECT_P','RECT_N'],D8=['OUT_P','RECT_N'],C9=['VLOGIC','DGND'],C10=['VHOT','PRI_GND'])
for i,n in enumerate(['IN_AH','IN_AL','IN_BH','IN_BL','HI_A','LI_A','HI_B','LI_B','PERMIT']):
 expected['R'+str(i+9)]=[n,'DGND' if i<4 else 'PRI_GND']
for j in range(8):expected['H'+str(j+1)]=['CASE_N' if j<4 else 'CASE_S']
assert sum(map(len,expected.values()))==len(nets)
for ref,ns in expected.items():
 for i,n in enumerate(ns):
  pin=ref+'.'+str(i+1)
  assert nets[pin]==n if n else nets[pin].startswith('unconnected-'),pin
print('Checked',len(nets),'pins on',len(expected),'references against pin schedule and netlist.')
print(len(data),'footprints,',len([r for r in data if r[3]]),'linked,',len(set(r[3] for r in data if r[3])),'unique local models.')
