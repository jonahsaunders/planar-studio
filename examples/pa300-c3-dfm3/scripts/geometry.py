"""Independent geometry checks for the C3 pads and tracks on the exported KiCad 10 PCB."""
import pcbnew as k
from pathlib import Path
import csv,os,json,math,itertools
os.chdir(Path(__file__).resolve().parents[1])
b=k.LoadBoard('hardware/PA300.kicad_pcb')
layers=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu]
geom=json.load(open('../planar-plasma-300w/analysis/winding.json'))
digital={p.GetNetname().strip('/') for f in b.GetFootprints() if f.GetFPIDAsString().startswith('CTRL:') for p in f.Pads() if p.GetNetname()}
def grp(n):
 if n in digital:return 'Logic'
 if n.startswith('CASE'):return 'Case'
 if n.startswith('unconnected-'):return 'NC3' if 'U3' in n else 'NC22'
 if n in ('SEC_A','SEC_B','BL_A1','BL_A2','BL_B1','BL_B2','RECT_P','RECT_N','OUT_P'):return n
 if n.startswith('IN_') or n in ('DGND','VLOGIC'):return 'Logic'
 if n=='LINK_P':return 'Bus'
 if n.startswith(('SW_','HB_','GH_','HO_','BOOT_')):return 'High '+n[-1]
 return 'Hot low'
def coord(p):return (p.x/1e6,p.y/1e6)
best={}
def log(a,c,dist,layer,n,p,m,q):
 key=tuple(sorted([a,c]));data=[dist,b.GetLayerName(layer)]+([n,p,m,q] if a<c else [m,q,n,p])
 if key not in best or data<best[key]:best[key]=data
for layer in layers:
 ss=[]
 def add(it,ref):
  if it.IsOnLayer(layer) and it.GetNetname():
   n=it.GetNetname().strip('/');ss.append((grp(n),n,ref,it.GetEffectiveShape(layer)))
 for f in b.GetFootprints():
  for p in f.Pads():add(p,f.GetReference()+'.'+p.GetNumber())
 for t in b.GetTracks():add(t,str(coord(t.GetStart())))
 for (a,n,p,u),(c,m,q,v) in itertools.combinations(ss,2):
  if a!=c:log(a,c,u.GetClearance(v)/1e6,layer,n,p,m,q)
 for t in b.GetDrawings():
  if t.GetLayer()!=k.Edge_Cuts:continue
  x,y=coord(t.GetStart())
  if not 175<x<270:continue
  sh=t.GetEffectiveShape(k.Edge_Cuts)
  for a,n,p,u in ss:
   if n in geom:log(a,'Slot',u.GetClearance(sh)/1e6,layer,n,p,'cutout',str((x,y)))
data=[]
for n,g in geom.items():
 l=layers[['F','In1','In2','B'].index(g['layer'])]
 paths=[];a=g['points'];turns=0
 for p,q in zip(a,a[1:]):
  matches=[t for t in b.GetTracks() if t.GetNetname()=='/'+n and t.GetLayer()==l and coord(t.GetStart())==tuple(p) and coord(t.GetEnd())==tuple(q) and abs(t.GetWidth()/1e6-g['width'])<.0001]
  assert len(matches)==1,(n,p,q);paths.append(matches[0].GetEffectiveShape(l))
  if min(p[0],q[0])<224<max(p[0],q[0]) and p[1]<80:turns+=1 if p[0]<q[0] else -1
 assert abs(turns)==g['turns']
 score=min((r.GetClearance(s)*1e-6,i,j) for i,r in enumerate(paths) for j,s in enumerate(paths) if j>=i+5)
 print(n,'turn crossings',turns,'minimum non-local turn gap',score)
 data.append([n,turns,*score])
assert sum(abs(v[1]) for v in data)==18 and data[0][1]==-data[1][1] and data[2][1]==-data[3][1]
for path,h,rows in [('turns',['section','signed outward crossings','mm','segment1','segment2'],data),('copper-gaps',['Group1','Group2','Gap mm','Layer','Net1','Feature1','Net2','Feature2'],[list(k)+v for k,v in sorted(best.items())])]:
 with open('checks/'+path+'.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(h);w.writerows(rows)
sec=set(['SEC_A','SEC_B','BL_A1','BL_A2','BL_B1','BL_B2','RECT_P','RECT_N','OUT_P'])
pri=set(['High A','High B','Hot low','Bus'])
for x,y in [({'Case'},{'Logic'}),(pri,sec),(pri,{'Case'}),(sec,{'Case'}),(pri,{'Logic'}),({'Hot low'},pri-{'Hot low'}),(sec,{'Slot'}),(pri,{'Slot'}),({'RECT_N','RECT_P','OUT_P'},sec)]:
 print(min((v,k) for k,v in best.items() if (k[0] in x and k[1] in y or k[1] in x and k[0] in y)))

for domain,gap in [(pri|sec,7),({'Case'},8)]:
 assert min(v[0] for k,v in best.items() if 'Logic' in k and set(k)&domain)>=gap
