"""Read-only S5 CAD, CAM and connector fit audit. Run inside KiCad 10 Python."""
from pathlib import Path
import pcbnew as k
import itertools,csv,json,math,re,zipfile,hashlib
base=Path(__file__).resolve().parents[1]
out=base/'review/assembly'
out.mkdir(parents=True,exist_ok=True)
def table(name,fields,rows):
    with (out/name).open('w',newline='',encoding='utf8') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(fields.split('|'));w.writerows(rows)
def mm(p):return k.ToMM(p)
def xy(p):return tuple(round(v,6) for v in mm(p))
pcb=base/'PA300ONE_S5.kicad_pcb'
b=k.LoadBoard(str(pcb))
fs={f.GetReference():f for f in b.GetFootprints()}
pitch={'J8':('XH',.9,1.,1.6),'J118':('XH',.9,1.,1.6),'J122':('XH',.9,1.,1.6),
       'J120':('PH',.7,.8,1.6),'J121':('VH',1.65,1.75,1.6)}
pp=[];mask=[];narrow=[];drills=[];fid=[];ep=[];pairs=[]
for r in sorted(fs):
    f=fs[r]
    if r in pitch:
        name,minimum,maximum,thick=pitch[r]
        holes=[mm(p.GetDrillSize().x) for p in f.Pads()]
        assert len(set(holes))==1 and minimum<=holes[0]<=maximum
        pp.append([r,name,len(holes),thick,holes[0],minimum,maximum,round(holes[0]-.08,3),round(holes[0]+.13,3),'HOLD'])
    for p in f.Pads():
        pin=r+'.'+p.GetNumber()
        x,y=xy(p.GetPosition());w,h=xy(p.GetSize())
        a=p.GetOrientationDegrees()%180
        assert a in (0,90)
        if a==90:w,h=h,w
        hole=mm(p.GetDrillSize().x)
        if hole:drills.append((x,y,hole,'pad',pin))
        if r.startswith('FID'):fid.append([r,x,y,w,round(min(x,y,390-x,370-y)-1.5,4)])
        if p.IsOnLayer(k.F_Mask) and p.IsOnLayer(k.F_Cu):
            expansion=1 if r.startswith('FID') else .05 if re.fullmatch(r'TP(?:9|1[0-8])',r) else 0
            # USB4110 merges four A/B pairs into single electrical lands.
            if r=='J3' and p.GetNumber() in ('B1','B4','B9','B12'):
                other=f.FindPadByNumber({'B1':'A12','B4':'A9','B9':'A4','B12':'A1'}[p.GetNumber()])
                assert xy(other.GetPosition())==(x,y) and p.GetNetname()==other.GetNetname() and not p.IsOnLayer(k.F_Paste)
            else:mask.append((x,y,w/2+expansion,h/2+expansion,pin))
        if p.IsOnLayer(k.F_Cu) and p.GetAttribute()==k.PAD_ATTRIB_SMD and min(w,h)<.25:
            narrow.append([pin,x,y,w,h])
        if r=='U4' and p.GetNumber()=='61' and not hole:ep=[w,h]
for t in b.GetTracks():
    if isinstance(t,k.PCB_VIA):drills.append((*xy(t.GetPosition()),mm(t.GetDrillValue()),'via',t.GetNetname()))
mins={}
for (x,y,w,f,a),(i,j,d,g,q) in itertools.combinations(drills,2):
    category='/'.join(sorted((f,g)));gap=math.hypot(x-i,y-j)-.5*(w+d)
    if category not in mins or gap<mins[category][0]:mins[category]=[round(gap,6),a,q,[x,y],[i,j]]
for (x,y,w,h,p),(i,j,a,c,q) in itertools.combinations(mask,2):
    dx=abs(x-i)-w-a;dy=abs(y-j)-h-c
    if max(dx,dy)>.200001:continue
    gap=math.hypot(max(0,dx),max(0,dy))
    if gap<=.200001:
        def outline(t):
            r,no=t.split('.')
            assert r in ('J3','U4')
            return fs[r].FindPadByNumber(no).GetEffectivePolygon(k.F_Cu)
        def directed(a,b):
            path=a.Outline(0)
            return min(mm(b.Distance(path.CPoint(k0))) for k0 in range(path.PointCount()))
        A,B=outline(p),outline(q)
        actual=min(directed(A,B),directed(B,A))
        pairs.append([p,q,round(gap,5),round(actual,5)])
assert len(narrow)==60 and all(a[0].startswith('U4.') for a in narrow)
assert mins['pad/pad'][0]>=.45 and mins['via/via'][0]>=.2
assert len(fid)==3 and min(p[-1] for p in fid)>=3.35
table('connector-fit.csv','Ref|Series|Poles|Family max or stated board mm|CAD drill mm|JST drawing min mm|JST drawing max mm|JLC general low mm|JLC general high mm|Status',pp)
table('small-pads.csv','Ref.Pin|Top X mm|Top Y mm|Width X mm|Width Y mm',narrow)
table('mask-web.csv','Pad A|Pad B|Box lower bound mm|KiCad polygon gap mm',pairs)
table('fiducials.csv','Ref|Top X mm|Top Y mm|Diameter mm|3mm aperture to rectangle mm',fid)
with zipfile.ZipFile(base/'review/CAM-HOLD.zip') as z:
    def layer(ext):return z.read('PA300ONE_S5-'+ext).decode().replace('\r','')
    pth=layer('PTH.drl')
    component_drill=re.search(r'AperFunction,Plated,PTH,ComponentDrill\n(T\d+)C0\.300\n',pth)[1]
    thermal=pth.split('\n'+component_drill+'\n',1)[1].split('\nT',1)[0].count('X')
    assert thermal==9
    assert not any('User_1' in name or 'User_1' in name.replace('.','_') for name in z.namelist())
    paste=layer('F_Paste.gbr');u4=paste.split('%TO.C,U4*%')[1].split('%TD')[0]
    rows=u4.split('\nD')[0].count('D03*')
    assert rows==4 and u4.count('D03*')==64
    assert 'RoundRect,0.200000X0.450000X-0.450000' in paste
    coverage=round(100*4*(1.3**2-(4-math.pi)*.2**2)/math.prod(ep),2)
metrics={'pcb_sha256':hashlib.sha256(pcb.read_bytes()).hexdigest(),'thickness_mm':mm(b.GetDesignSettings().GetBoardThickness()),
         'header_sites':len(pp),'header_holes':sum(r[2] for r in pp),'small_smd_pads':len(narrow),
         'drill_edge_minima':mins,'mask_boxes_le_0p20':len(pairs),'mask_polygon_min_mm':min(p[-1] for p in pairs),'mask_at_0p20':sum(p[-1]==.2 for p in pairs),
         'U4_thermal_tool':component_drill,'U4_thermal_cam_class':'ComponentDrill','U4_thermal_count':thermal,
         'U4_ep_mm':ep,'U4_stencil_windows':rows,'U4_rect_area_paste_percent':coverage,'edge_map_in_cam':False}
(out/'dfm.json').write_text(json.dumps(metrics,indent=2)+'\n')
print(metrics)
