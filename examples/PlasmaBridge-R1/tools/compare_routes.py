"""Compare the saved board to the pinned S7J track and placement records. KiCad 10."""
import csv,hashlib,json,sys,math
from pathlib import Path
from collections import defaultdict
import pcbnew as k
from planecheck import xy,sep
root=Path(__file__).resolve().parents[1]
baseline=root/'baseline'
out=root/'review'
focus='ADC_I ADC_V VLOGIC B_AH P_AH TEST_N FX1_SH FX2_SH FX3_SH H_SENSE H_HIGH SHOT_REQ'.split()
def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as src:return list(csv.reader(src))
def net(t):return t.GetNetname().lstrip('/')
def snapshot(path):
    b=k.LoadBoard(str(path))
    lines=defaultdict(list)
    for t in b.GetTracks():
        v=isinstance(t,k.PCB_VIA)
        assert v or not isinstance(t,k.PCB_ARC)
        a,c=sorted([xy(t.GetStart()),xy(t.GetEnd())])
        lines[net(t)].append(['via' if v else b.GetLayerName(t.GetLayer()),*a,*c,round(k.ToMM(t.GetWidth(k.F_Cu) if v else t.GetWidth()),5),k.ToMM(t.GetDrillValue()) if v else 0])
    for data in lines.values():data.sort()
    pads=[];names=[];zones=[]
    for f in b.GetFootprints():
        names.append([f.GetReference(),f.GetFPIDAsString(),f.GetValue(),*xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer()])
        for p in f.Pads():
            pads.append([f.GetReference(),p.GetNumber(),net(p),*xy(p.GetPosition()),*xy(p.GetSize()),*xy(p.GetDrillSize()),p.GetShape(),p.GetOrientationDegrees()])
    for z in b.Zones():
        assert not z.GetIsRuleArea() and z.Outline().OutlineCount()==1 and not z.Outline().HoleCount(0)
        zones.append([net(z),z.GetLayer(),z.GetLocalClearance(),[xy(a) for a in z.Outline().Outline(0).CPoints()]])
    check=dict(pads=digest(sorted(pads)),placements=digest(sorted(names)),zones=digest(sorted(zones)),
               inner_tracks=digest(sorted((n,r) for n in lines for r in lines[n] if r[0].startswith('In'))),
               rules=hashlib.sha256(path.with_suffix('.kicad_dru').read_bytes().replace(b'\r\n',b'\n')).hexdigest())
    return dict(unchanged=check,hashes={n:digest(v) for n,v in lines.items()},
                focus={n:lines[n] for n in focus},via_count=sum(t[0]=='via' for v in lines.values() for t in v),
                track_length_mm=round(sum(length(v) for v in lines.values()),5))
def length(v):return sum(math.dist(q[1:3],q[3:5]) for q in v)
def vias(v):return sum(t[0]=='via' for t in v)
def run():
    old=json.loads((baseline/'S7J-tracks.json').read_text())
    new=snapshot(root/'PlasmaBridge_R1.kicad_pcb')
    assert old['unchanged']==new['unchanged']
    assert old['hashes'].keys()==new['hashes'].keys()
    changed={n for n,h in old['hashes'].items() if h!=new['hashes'][n]}
    assert changed==set(focus),changed
    assert rows(baseline/'S7J-pins.csv')==rows(out/'pins.csv')
    assert rows(baseline/'S7J-population.csv')==rows(out/'population.csv')
    cfg=json.loads((root/'.backplane.json').read_text())
    for p in cfg.values():
        data=(root/p).read_text(encoding='utf8')
        assert 'PA300ONE' not in data and 'S7J' not in data and 'PlasmaBridge' in data
    assert cfg=={role:'PlasmaBridge_R1.kicad_'+ext for role,ext in [('pcb','pcb'),('schematic','sch'),('project','pro')]}
    data=[]
    for n in focus:
        a=old['focus'][n];b=new['focus'][n]
        before,after=length(a),length(b)
        minimum=lambda group:min(t[5] for t in group if t[0]!='via')
        assert minimum(b)>=minimum(a) and vias(b)<=vias(a)
        data.append([n,round(before,4),round(after,4),round(after-before,4),vias(a),vias(b),minimum(b)])
    with (out/'route-delta.csv').open('w',newline='') as dst:
        w=csv.writer(dst,lineterminator='\n')
        w.writerow(['Net','S7J mm','R1 mm','Change mm','S7J vias','R1 vias','R1 minimum track mm']);w.writerows(data)
    result={}
    for tag,obj in [('S7J',old),('R1',new)]:
        group=obj['focus']
        result[tag]=dict(vias=obj['via_count'],total_track_mm=obj['track_length_mm'],changed_nets_mm=round(sum(length(v) for v in group.values()),4),
            changed_nets_vias=sum(vias(v) for v in group.values()))
    assert result['R1']['vias']==690 and result['R1']['total_track_mm']<result['S7J']['total_track_mm']
    assert all(vias(new['focus'][n])==0 for n in 'ADC_I ADC_V FX1_SH FX2_SH FX3_SH TEST_N B_AH'.split())
    def edge(a,b):return sep(a[1:3],a[3:5],b[1:3],b[3:5])-(a[5]+b[5])/2
    result['ADC_min_front_track_edge_gap_mm']=round(min(edge(a,b) for a in new['focus']['ADC_I'] for b in new['focus']['ADC_V'] if a[0]==b[0]=='F.Cu'),5)
    result['preserved']=new['unchanged']
    result['changed_nets']=focus
    result['longer_nets']=[d[0] for d in data if d[3]>0.0001]
    result['unchanged_routed_nets']=len(new['hashes'])-len(focus)
    result['methods']='Straight track centerlines, excluding via barrels, pad areas, pours and footprint artwork. Gap compares trace edges only.'
    (out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('Compared 12 edited nets, verified fixed pads, footprints, inner tracks, zones, pins, population and board identity.')
if __name__=='__main__':run()
