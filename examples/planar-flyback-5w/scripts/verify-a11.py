"""Bound the A11 delta against frozen A10 geometry, component identities and actual netlist."""
import csv, hashlib, json, math, xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
import pcbnew as pcb
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'tests/A10'
commit='552deade704d1364dca35fcd46548e169af528c3'
def point(p):return p.x,p.y
def pads(f):return sorted((p.GetNumber(),p.GetNetname(),point(p.GetPosition()),point(p.GetSize()),point(p.GetDrillSize()),p.GetOrientationDegrees(),p.GetLayerSet().FmtHex()) for p in f.Pads())
def tracks(b):
    return Counter((t.GetNetname(),t.GetLayer(),t.GetWidth(),tuple(sorted([point(t.GetStart()),point(t.GetEnd())]))) for t in b.GetTracks() if not isinstance(t,pcb.PCB_VIA))
def vias(b):return sorted((t.GetNetname(),point(t.GetPosition()),t.GetWidth(t.TopLayer()),t.GetDrillValue(),t.TopLayer(),t.BottomLayer()) for t in b.GetTracks() if isinstance(t,pcb.PCB_VIA))
def edges(b):return sorted((g.GetShape(),point(g.GetStart()),point(g.GetEnd()),point(g.GetArcMid()),g.GetWidth()) for g in b.GetDrawings() if g.GetLayer()==pcb.Edge_Cuts)


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def refs(root):return {x['ref']:x for x in load(root/'circuit.json')['parts']}
def board(root):return pcb.LoadBoard(str(root/'kicad/PS-FLYBACK-5W.kicad_pcb'))
for path in ('mechanical.json','magnetics.json','stackup.json','planar-studio/T1-config.json','planar-studio/T1-artwork.json','evidence/winding-model.json'):
    assert load(BASE/path)==load(ROOT/path),path
core=ROOT/'kicad/3dmodels/custom/EELP22_factory_gapped_pair.step'
assert digest(core)=='df136a616c2d82c2801150b4267a2a3fa8836a993a5dfd5d19791f404ea6305b'
for field,path in load(ROOT/'.backplane.json').items():
    if field!='mech':assert (ROOT/path).is_file()
a,b=board(BASE),board(ROOT)
assert b.GetTitleBlock().GetRevision()=='A11'
assert a.GetDesignSettings().GetBoardThickness()==b.GetDesignSettings().GetBoardThickness()
assert vias(a)==vias(b) and edges(a)==edges(b)
old,new=refs(BASE),refs(ROOT)
expected={'D5':{'1':'PGND','2':'LED_IN'},'R9':{'1':'VIN','2':'LED_IN'},
          'D6':{'1':'GND_ISO','2':'LED_OUT'},'R10':{'1':'+5V_ISO','2':'LED_OUT'}}
assert set(new)==set(old)|set(expected)
fa,fb=[{f.GetReference():f for f in x.GetFootprints()} for x in [a,b]]
assert set(fa)==set(old) and set(fb)==set(new)
for r in old:
    x,y=fa[r],fb[r]
    assert (point(x.GetPosition()),x.GetOrientationDegrees(),x.GetFPID(),pads(x))==(point(y.GetPosition()),y.GetOrientationDegrees(),y.GetFPID(),pads(y)),r
    assert old[r]['nets']==new[r]['nets'],r
    if r!='R1':
        for key in ['value','mpn','lcsc','footprint','uuid']:assert old[r][key]==new[r][key],(r,key)
        assert x.GetValue()==y.GetValue(),r
assert old['R1']['value']=='649k 1%' and new['R1']['value']==fb['R1'].GetValue()=='620k 1%'
assert new['R1']['mpn']=='0603WAF6203T5E'
tree=ET.parse(ROOT/'evidence/schematic-netlist.xml')
pins={r:{} for r in new}
for net in tree.findall('.//nets/net'):
    for node in net.findall('node'):
        if node.get('ref') in pins:pins[node.get('ref')][node.get('pin')]=net.get('name').lstrip('/')
for r in new:assert pins[r]==new[r]['nets'],(r,pins[r],new[r]['nets'])
for r,nets in expected.items():
    assert pins[r]==nets and not fb[r].IsFlipped()
    assert {p.GetNumber():p.GetNetname().lstrip('/') for p in fb[r].Pads()}==nets
    for p in fb[r].Pads():
        y=pcb.ToMM(p.GetPosition().y)
        assert y<54 if r in ('R9','D5') else y>116
assert pins['R7']=={'1':'+5V_ISO','2':'GND_ISO'} and new['R7']['value']=='180R 0.25 W'
assert all({r for r in pins if n in pins[r].values()}==set(ids) for n,ids in [('LED_IN',['D5','R9']),('LED_OUT',['D6','R10'])])
def polygons(f):
    return {g.GetLayerName():g.GetPolyShape() for g in f.GraphicalItems() if isinstance(g,pcb.PCB_SHAPE) and g.GetLayerName().endswith('.Cu')}
pa,pb=polygons(fa['T1']),polygons(fb['T1'])
assert set(pa)==set(pb)=={'F.Cu','In1.Cu','In4.Cu','B.Cu'}
for layer in pa:
    for orig,other in [(pa,pb),(pb,pa)]:
        diff=pcb.SHAPE_POLY_SET(orig[layer]);diff.BooleanSubtract(other[layer])
        assert diff.Area()==0,layer
ta,tb=tracks(a),tracks(b)
assert not ta-tb
extra=list((tb-ta).elements())
assert len(extra)==4 and {r[0] for r in extra}=={'/LED_IN','/LED_OUT','/VIN','/+5V_ISO'}
assert all(l==pcb.F_Cu and w==300000 for n,l,w,p in extra)
for n,l,w,p in extra:
    assert all(y<54000000 if n in ('/LED_IN','/VIN') else y>116000000 for x,y in p)
with (ROOT/'manufacturing/BOM-JLCPCB.csv').open(encoding='utf-8-sig') as f:bom={x['Designator']:x for x in csv.DictReader(f)}
assert set(bom)==set(new)-{'T1','H1','H2','H3','H4'}
for r,row in bom.items():
    assert row['Comment']==new[r]['mpn'] and row['LCSC Part #']==new[r]['lcsc'] and row['Footprint']==new[r]['footprint'].split(':')[1]
sites=load(ROOT/'evidence/audit/probe-sites.json')
for s in sites[:2]:
    assert any(t.GetNetname()=='/'+s['net'] and math.dist(tuple(pcb.ToMM(t.GetPosition())),s['position_mm'])<.000001 and t.GetWidth(t.TopLayer())==1200000 for t in b.GetTracks() if isinstance(t,pcb.PCB_VIA))
report=dict(status='PASS',baseline=commit,original_footprint_poses_and_pads_preserved=len(old),components_added=sorted(expected),
    updated_existing_value='R1 649k to 620k',preserved_original_tracks=sum(ta.values()),added_tracks_F_Cu=extra,track_coordinate_units='nm',
    unchanged_vias=len(vias(a)),all_board_and_slot_edges_preserved=len(edges(a)),identical_T1_winding_polygons=sorted(pa),
    core_STEP_sha256=digest(core),T1_and_core_unchanged=True,assembly_references=len(bom),native_nets_checked=sum(len(v) for v in pins.values()),
    new_indicator_pins=expected,sha256={str(p.relative_to(ROOT).as_posix()):digest(p) for p in [BASE/'kicad/PS-FLYBACK-5W.kicad_pcb',ROOT/'kicad/PS-FLYBACK-5W.kicad_pcb',ROOT/'kicad/PS-FLYBACK-5W.kicad_sch',ROOT/'manufacturing/BOM-JLCPCB.csv']})
(ROOT/'evidence/audit/a11-checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS: original footprints, copper tracks, vias, core, windings and slots retained. Both LED branches and R1 verified.')
