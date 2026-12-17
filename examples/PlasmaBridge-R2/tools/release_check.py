"""Review the saved revision. No release action or hardware I/O."""
from review import ROOT as root, table,readcsv,require
import pcbnew as k
import csv,json,math,hashlib,zipfile,itertools,re
from collections import defaultdict,Counter
from pathlib import Path
R=root/'review';A=R/'assembly'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):return json.loads(name.read_text(encoding='utf8'))
def indexed(p,c):
    rows=readcsv(p)
    data={v[c]:v for v in rows}
    require(len(rows)==len(data),str(p))
    return data
pcb=root/read(root/'.backplane.json')['pcb']
b=k.LoadBoard(str(pcb));xy=lambda p:tuple(round(i,6) for i in k.ToMM(p))
fs={f.GetReference():f for f in b.GetFootprints()}
old=indexed(root/'baseline/population.csv','Reference')
new=indexed(R/'population.csv','Reference')
pins=indexed(R/'pins.csv','Pin')
source=indexed(root/'baseline/pins.csv','Pin')
require(pins==source and len(pins)==1004,'changed nets')
require(len(new)==381 and new.keys()==old.keys()==fs.keys(),'population inventory')
require(all(new[r]['Value']==old[r]['Value'] for r in new),'nominal values')
jacks={'J8','J118','J121','J122'}
require({r for r in new if old[r]['Process']!=new[r]['Process']}==jacks,'assembly changes')
require({r for r in new if old[r]['Footprint']!=new[r]['Footprint']}==jacks|{'C30'},'footprints')
dnp=set('R31 R32 R33 R34 R201 R211 J7'.split())
require({r for r,v in new.items() if v['Process']=='DNP'}==dnp,'DNP')
require({r for r in new if any(old[r][c]!=new[r][c] for c in ['X mm','Y mm','Angle deg'])}<=jacks|{'C30','D101'},'unexplained position change')
require(readcsv(root/'magnetics/planars.csv')==readcsv(root/'baseline/planars.csv'),'winding delta')
for name,field in [(A/'dfm.json','pcb_sha256'),(R/'routing.json','pcb_sha256'),(R/'planecheck.json','sha256')]:
    q=read(name)
    require(q.get('R2',q)[field]==sha(pcb),'stale '+str(name))
require(read(R/'winding-cam.json')['archive_sha256']==sha(R/'CAM-HOLD.zip'),'stale CAM')
require(read(root/'cam.json')['.']==dict(PTH=826,NPTH=2,paste_flashes=865,profile_loops=16),'CAM')
require(read(R/'routing.json')['objective_met'],'priority reference coverage')
require(not read(R/'planecheck.json')['R2']['within_local_clearance_pairs'],'pour proximity')
def rows_to_csv(p,body):
    table(p,'|'.join(body[0]),[list(r.values()) for r in body])
def pos(v):return ' / '.join(v[k] for k in ['X mm','Y mm','Angle deg'])
changes=[[r,v['Value'],old[r]['MPN'],v['MPN'],old[r]['Candidate code'],v['Candidate code'],pos(old[r]),pos(v)] for r,v in new.items() if v!=old[r]]
table(A/'selection-changes.csv','Ref|Value|Old MPN|New MPN|Old LCSC|New LCSC|Original XY deg|Revised XY deg',changes)
smt=[x for x in readcsv(R/'BOM-HOLD.csv') if x['Process']=='SMT']
# R367 remains unresolved. Never present an internal placeholder as an orderable MPN.
for r in smt:
    if r['MPN']=='HOLD-spec':r['MPN']=''
names=[r for x in smt for r in x['Designator'].split(',')]
cpl=[x for x in readcsv(R/'CPL-HOLD.csv') if new[x['Designator']]['Process']=='SMT']
post=[x for x in new.values() if x['Process'] in ('THT','Custom magnetic')]
require(len(names)==len(set(names))==len(cpl)==290 and set(names)=={x['Designator'] for x in cpl},'SMT BOM/CPL')
require(all(x['Layer']=='T' for x in cpl) and len(post)==27 and set(names).isdisjoint(dnp),'process')
for v in smt:
    require(len(v['Designator'].split(','))==int(v['Qty']),'qty')
    for r in v['Designator'].split(','):
        require(v['LCSC Part #']==new[r]['Candidate code'] and v['Footprint']==fs[r].GetFPIDAsString(),r)
rows_to_csv(A/'SMT-BOM-HOLD.csv',smt)
rows_to_csv(A/'SMT-CPL-HOLD.csv',cpl)
rows_to_csv(A/'secondary-assembly-HOLD.csv',post)
rows_to_csv(A/'do-not-fit.csv',[new[r] for r in sorted(dnp)])
rows_to_csv(A/'interface-lands.csv',[v for v in new.values() if v['Process']=='Interface land'])
quotes=[v for v in smt if not v['LCSC Part #']]
require(len(quotes)==5 and sum(int(v['Qty']) for v in quotes)==19,'unmapped')
rows_to_csv(A/'quotes-SMT.csv',quotes)
# Candidate by supplier ID, without merging unlike CAD land names in the BOM.
buy=defaultdict(list)
for r in names:
    if new[r]['Candidate code']:buy[new[r]['Candidate code']].append(r)
lines=[]
for c,rs in sorted(buy.items()):
    mpns={new[r]['MPN'] for r in rs}
    require(len(mpns)==1,'part code conflict '+c)
    lines.append([c,mpns.pop(),len(rs),5*len(rs),','.join(rs)])
table(A/'feeders-HOLD.csv','Candidate ID|MPN|Per board|Five before overage|References',lines)
def keys(pop,types):
    return {(v['Candidate code'] or v['MPN']+'|'+v['Value']) for v in pop.values() if v['Process'] in types}
# Check every ordinary drilled via on F.Cu against every SMT copper box, including
# the unnumbered hold-downs. A box overestimates rounded pad area.
vias=[t for t in b.GetTracks() if isinstance(t,k.PCB_VIA)]
drills=[(*xy(v.GetPosition()),k.ToMM(v.GetDrillValue()),v.GetNetname()) for v in vias]
exposed=[];mins=[];lands=0;minring=10
for r,f in fs.items():
    for p in f.Pads():
        if p.GetDrillSize().x and p.GetAttribute()!=k.PAD_ATTRIB_NPTH:
            minring=min(minring,(min(xy(p.GetSize()))-k.ToMM(p.GetDrillSize().x))/2)
        if not p.IsOnLayer(k.F_Cu) or p.GetAttribute()!=k.PAD_ATTRIB_SMD:continue
        lands+=1
        box=p.GetBoundingBox();l,u=xy(box.GetOrigin());rr,d=xy(box.GetEnd())
        gap,x,y,h,n=min((math.hypot(max(l-x,0,x-rr),max(u-y,0,y-d))-h/2,x,y,h,n) for x,y,h,n in drills)
        mins.append([round(gap,6),r,p.GetNumber(),x,round(370-y,6),h,n])
        if gap<=0:exposed.append(mins[-1])
table(A/'via-clearance.csv','Drill edge to land box mm|Ref|Pad|Via X|Via Y|Drill|Net',sorted(mins))
require(not exposed and minring>=.254,'solder land or ring failure')
table(A/'no-blanket-fill.csv','X mm|Y mm|Drill mm|Net',sorted([[x,round(370-y,6),d,n] for x,y,d,n in drills if d>.50]))
# Digest nominal part envelopes. Keep baseline extents for unchanged components.
boxes={};inventory=indexed(root/'baseline/model-inventory.csv','Ref')
for r,t in inventory.items():
    if not t['Left mm']:continue
    ext=list(map(float,list(t.values())[4:]))
    if r=='D101':ext=[x+y for x,y in zip(ext,[-8.48,5,0,-8.48,5,0])]
    if r=='C30':ext=[11.075,61.35,0,12.325,63.35,1.25]
    if r in jacks:
        x,y=xy(fs[r].GetPosition())
        if r=='J121':ext=[x-7.92,y-3.95,0,x+7.92,y+5.8,11.75]
        else:
            half=len([p for p in fs[r].Pads() if p.GetNumber()])+1.975
            a,c=(-2.94,4.25) if r=='J118' else (-4.25,2.94)
            ext=[x-half,y+a,0,x+half,y+c,6.6]
    boxes[r]=ext
table(A/'envelopes.csv','Ref|Left|Top|Z min|Right|Bottom|Z max',[[r,*[round(v,5) for v in a]] for r,a in boxes.items()])
gaps=[]
for (r,m),(s,n) in itertools.combinations(boxes.items(),2):
    g=[max(m[i]-n[i+3],n[i]-m[i+3]) for i in range(3)]
    require(max(g)>=0,(r,s,'overlap'))
    if {r,s}&(jacks|{'D101','C30'}):gaps.append((round(math.hypot(*(max(v,0) for v in g)),5),r,s))
table(A/'nearest-changed.csv','Box gap mm|Ref A|Ref B',sorted(gaps)[:40])
# Build a map from CAD, not from an assumed left-to-right conductor order.
pinrows=[]
for r in ['J8','J118','J120','J121','J122']:
    f=fs[r];pads=sorted((p for p in f.Pads() if p.GetNumber()),key=lambda p:int(p.GetNumber()))
    want=3.96 if r=='J121' else 2.
    for a,c in zip(pads,pads[1:]):
        require(abs(math.dist(xy(a.GetPosition()),xy(c.GetPosition()))-want)<.0001,r)
    for p in pads:
        x,y=xy(p.GetPosition());key=r+'.'+p.GetNumber()
        require(source[key]['Net']==p.GetNetname().lstrip('/'),key)
        pinrows.append([r,p.GetNumber(),source[key]['Net'],want,x,round(370-y,6),'HOLD'])
table(A/'harness-pins.csv','Ref|Pin|Net|Pitch mm|Land X|Land Y|Status',pinrows)
result=dict(status='HOLD',board_sha256=sha(pcb),CAM_sha256=sha(R/'CAM-HOLD.zip'),same_nets=len(pins),via_count=len(vias),
            min_pth_ring_mm=round(minring,5),checked_smt_boxes=lands,via_land_hits=len(exposed),min_hole_land_mm=sorted(mins)[0],known_SMT_ids=len(buy),
            original_groups=len(keys(old,['SMT','THT'])),new_groups=len(keys(new,['SMT','THT'])),original_SMT_groups=len(keys(old,['SMT'])),new_SMT_groups=len(keys(new,['SMT'])),
            open_smt_groups=len(quotes),open_smt=19,envelope_count=len(boxes),changed_min=sorted(gaps)[0])
(R/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
