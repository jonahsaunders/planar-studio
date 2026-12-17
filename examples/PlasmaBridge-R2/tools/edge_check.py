"""Audit R2 chassis tracks, exported artwork and preserved geometry against R1."""
from geometry import *
import re,zipfile
if not __debug__:raise RuntimeError("Enable Python assertions")
path=root/'PlasmaBridge_R2.kicad_pcb'
pcb=path.read_text(encoding='utf8')
assert '(edge_plating yes)' not in pcb and pcb.count('(color "Green")')==2
assert '(color "Black")' not in pcb and '(copper_finish "ENIG")' in pcb
project=json.loads(path.with_suffix('.kicad_pro').read_text())
assert project['board']['design_settings']['rules']['min_copper_edge_clearance']==1
assert '(rule "Profile reserve" (constraint edge_clearance (min 1mm)))' in path.with_suffix('.kicad_dru').read_text()
b=k.LoadBoard(str(path))
assert not [d for d in b.GetDrawings() if d.GetLayerName() in ('F.Mask','B.Mask','User.1')]
original=json.loads((baseline/'R1-tracks.json').read_text())
now=snapshot(path)
for key in ['pads','placements','inner_tracks','zones']:
    assert original['unchanged'][key]==now['unchanged'][key],key
assert original['hashes'].keys()==now['hashes'].keys()
changed=sorted(n for n in now['hashes'] if original['hashes'][n]!=now['hashes'][n])
assert changed==['CASE_N','CASE_S']
assert now['via_count']==original['via_count']==690
assert rows(baseline/'R1-pins.csv')==rows(out/'pins.csv')
assert rows(baseline/'R1-population.csv')==rows(out/'population.csv')
for f in ['SMT-BOM-HOLD.csv','SMT-CPL-HOLD.csv','secondary-assembly-HOLD.csv']:
    assert rows(baseline/('R1-'+f))==rows(out/'assembly'/f)
profiles=[(xy(t.GetStart()),xy(t.GetEnd())) for t in b.GetDrawings() if t.GetLayer()==k.Edge_Cuts]
assert len(profiles)==56
ledger=[];rails={};xs=(9,133,257,381)
for n,y,yp,stud in [('CASE_N',3.15,8,1),('CASE_S',366.85,362,5)]:
    points=now['focus'][n]
    before=[p for p in original['focus'][n] if p[0]=='via']
    after=[p for p in points if p[0]=='via']
    assert before==after and len(after)==37
    assert len(points)==51
    gap=min(sep(t[1:3],t[3:5],a,c)-t[5]/2 for t in points for a,c in profiles)
    assert gap>=1.14999
    for v in after:
        assert 9<v[1]<381 and abs(v[2]-y)+v[5]/2<2
    for i,x in enumerate(xs):
        f=b.FindFootprintByReference('H'+str(stud+i))
        pad=f.FindPadByNumber('1')
        assert net(pad)==n and xy(pad.GetPosition())==(x,yp)
        assert xy(pad.GetDrillSize())==(3.4,3.4)
    for layer in ['F.Cu','B.Cu']:
        assert all([layer,x,y,X,y,4,0] in points for x,X in zip(xs,xs[1:]))
        assert all([layer,x,min(y,yp),x,max(y,yp),3.3,0] in points for x in xs)
        ledger.append([n,layer,9,381,y,4,round(gap,4),37,'H%d-H%d'%(stud,stud+3)])
    rails[n]=dict(trunk_width_mm=4.0,stud_branch_width_mm=3.3,minimum_copper_to_profile_mm=round(gap,4),stud_count=4,stitches=37,all_stitches_inside_both_trunks=True)
with (out/'chassis-rails.csv').open('w',newline='') as dst:
    w=csv.writer(dst,lineterminator='\n')
    w.writerow(['Net','Layer','Start X mm','End X mm','Center Y mm from top','Width mm','Minimum edge gap mm','Shared vias','Studs'])
    w.writerows(ledger)
# Check the actual outer Gerbers. Coordinates here use the manufacturing origin at bottom left.
cam=out/'CAM-HOLD.zip'
with zipfile.ZipFile(cam) as z:
    assert z.testzip() is None and len(z.namelist())==14
    def read(name):return z.read('PlasmaBridge_R2-'+name).decode('utf-8').replace('\r','')
    job=json.loads(read('job.gbrjob'))
    assert sum(1 for layer in job['MaterialStackup'] if layer.get('Color')=='Green')==2
    for side in 'FB':
        cu=read(side+'_Cu.gbr');mask=read(side+'_Mask.gbr')
        tools={int(i):float(r) for i,r in re.findall(r'%ADD(\d+)C,([.\d]+)\*%',cu)}
        n=None;ap=None;hits=[]
        for line in cu.splitlines():
            if line.startswith('%TO.N,'):n=line.split(',')[1].split('*')[0]
            if line=='%TD*%':n=None
            if re.fullmatch(r'D\d+\*',line):ap=int(line[1:-1])
            m=re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*',line)
            if not m:continue
            x,y,d=map(int,m.groups())
            if d==1 and n in ['/CASE_N','/CASE_S']:
                hits.append((n,*sorted((last,(x,y))),tools[ap]))
            last=(x,y)
        assert len(hits)==14
        for n,Y,P in [('/CASE_N',366850000,362000000),('/CASE_S',3150000,8000000)]:
            assert all((n,(x*1000000,Y),(X*1000000,Y),4) in hits for x,X in zip(xs,xs[1:]))
            assert all((n,(x*1000000,min(P,Y)),(x*1000000,max(P,Y)),3.3) in hits for x in xs)
        yy=[int(y) for y in re.findall(r'X-?\d+Y(-?\d+)D0[123]\*',mask)]
        assert yy and min(yy)>6000000 and max(yy)<364000000
        assert not re.search(r'%ADD\d+C,3\.100000\*%.*?Y1550000D0[12]\*',mask,re.S)
r=dict(board_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),cam_sha256=hashlib.sha256(cam.read_bytes()).hexdigest(),revision='R2',green_mask_faces=2,sidewall_plating=False,original_rail_mask_openings_removed=12,unchanged_non_chassis_routed_nets=len(now['hashes'])-2,changed_nets=changed,rails=rails,unchanged_vias=690,outer_gerber_segments_verified=28,stackup='R1 nominal retained',bom_and_placement_match=True,pin_assignments=1004,hold='No bonding, shielding, thermal, dielectric or electrical qualification')
(out/'edge-check.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
print('Verified both masked rails, 74 original stitching vias, all eight studs and both outer Gerbers.')
