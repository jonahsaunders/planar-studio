"""Offline inspection of R4 KiCad layout using KiCad 10's Python interpreter."""
from pathlib import Path
import pcbnew as k
import collections,csv,json,math,hashlib
P=Path(__file__).resolve().parent
root=P.parent if P.name=='source' else P.parent/'PlasmaBridge-R4'
old=root.parent/'PlasmaBridge-R3'
def rj(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def pt(a):return tuple(round(x,5) for x in k.ToMM(a))
def seg(t):return pt(t.GetStart()),pt(t.GetEnd())
def point_line(p,a,b):
    x,y=p;dx,dy=b[0]-a[0],b[1]-a[1]
    f=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(x-a[0]-dx*f,y-a[1]-dy*f)
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
def distance(a,b,c,d):
    if cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0:return 0
    return min(point_line(a,c,d),point_line(b,c,d),point_line(c,a,b),point_line(d,a,b))
def board(fn):
    a=k.LoadBoard(str(fn));assert a
    return a
main=board(root/'PlasmaBridge_R4.kicad_pcb')
base=board(old/'PlasmaBridge_R3.kicad_pcb')
def copper(b):
    tracks=sorted((str(type(t)),t.GetNetname(),t.GetLayerName(),*seg(t),t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth(),t.GetDrillValue() if isinstance(t,k.PCB_VIA) else 0) for t in b.GetTracks())
    pads=sorted((f.GetReference(),p.GetNumber(),p.GetNetname(),pt(p.GetPosition()),pt(p.GetSize()),pt(p.GetDrillSize()),p.GetLayerSet().FmtHex()) for f in b.GetFootprints() for p in f.Pads())
    wind=sorted((f.GetReference(),d.GetLayerName(),*seg(d),d.GetWidth()) for f in b.GetFootprints() for d in f.GraphicalItems() if d.GetLayer() in (k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu))
    cuts=sorted([seg(d) for d in list(b.GetDrawings())+[item for fp in b.GetFootprints() for item in fp.GraphicalItems()] if d.GetLayer()==k.Edge_Cuts])
    return tracks,pads,wind,cuts
geom=copper(main);original=copper(base)
assert geom[2:]==original[2:]
from collections import Counter
changes=Counter(geom[0])-Counter(original[0])
removed=Counter(original[0])-Counter(geom[0])
assert sum(changes.values())==9 and sum(removed.values())==6
assert {p[1] for p in changes}=={'/RECT_P','/OUT_P'} and {p[1] for p in removed}=={'/RECT_P','/OUT_P'}
old_L1=Counter(original[1])-Counter(geom[1])
assert sum(old_L1.values())==2 and {p[0] for p in old_L1}=={'L1'}
added=Counter(geom[1])-Counter(original[1])
assert sum(added.values())==3 and {p[0] for p in added}=={'L1'}
assert len(list(main.GetFootprints()))==381
def form(b):return sorted((z.GetNetname(),z.GetLayerSet().FmtHex(),str(z.Outline().Format())) for z in b.Zones())
assert form(main)==form(base)
schem={r['Reference']:r for r in read(root/'review/schematic.csv')}
stock={'L1':'RL-1256-6-2200','T1':'B66297G0000X187','T2':'B66297G0000X187',**{r:'B66291G0000X187' for r in ('T321','T341','T361')}}
fits={}
for ref,pn in stock.items():
    f=main.FindFootprintByReference(ref)
    assert schem[ref]['MPN']==pn and schem[ref]['Core qty']==('' if ref=='L1' else '2') and f.GetFieldText('MPN')==pn
    parts=list(f.Models());assert len(parts)==1
    mod=parts[0].m_Filename.replace('$'+'{KIPRJMOD}/','')
    assert (root/mod).is_file()
    x,y=pt(f.GetPosition())
    if ref=='L1':
        active={(p.GetNumber(),p.GetNetname(),pt(p.GetPosition()),pt(p.GetDrillSize())[0]) for p in f.Pads() if p.GetNumber()}
        assert active=={(str(no),net,(round(x+d*side,3),y),drill) for d,drill in [(17.78,2.2)] for side,no,net in [(-1,1,'/RECT_P'),(1,2,'/OUT_P')]}
        hole,=[p for p in f.Pads() if not p.GetNumber()]
        assert hole.GetAttribute()==k.PAD_ATTRIB_NPTH and pt(hole.GetPosition())==(338,167) and pt(hole.GetDrillSize())==(4.8,4.8)
        assert mod=='models/L1_Renco.wrl' and len(list(f.Pads()))==3
        assert f.GetValue()==schem[ref]['Value']=='2.2mH'
        assert not f.GetFieldText('Core qty')
        hx,hy=25.4,25.4
    else:
        big=ref in ('T1','T2')
        hx,hy=(19.05,51.75) if big else (14.25,22.05)
        cy=7.175 if big else 4.15
        inner=42.4 if big else 17.35
        edges=sorted([round(a[1]-y,3) for a,b in geom[3] if abs(a[0]-x)<22 and abs(b[0]-x)<22 and abs(a[0]-b[0])>25 and abs(a[1]-y)<hy+2])
        assert len(edges)==6,(ref,edges)
        margin=min(edges[-1]-hy,inner-edges[-2],edges[-3]-cy,(20.5-1.2 if big else 15.4-.55)-hx)
        assert margin>0
    for z in main.GetFootprints():
        if z.GetReference()==ref:continue
        bb=z.GetBoundingBox(False,False)
        assert bb.GetLeft()>k.FromMM(x+hx) or bb.GetRight()<k.FromMM(x-hx) or bb.GetBottom()<k.FromMM(y-hy) or bb.GetTop()>k.FromMM(y+hy),(ref,z.GetReference())
    fits[ref]=dict(core=pn,model=mod,center_from_top_left_mm=[x,y],envelope_clear_of_other_footprints=True)
    if ref!='L1':fits[ref].update(slot_edges_mm=edges,conservative_nominal_profile_margin_mm=round(margin,3))

report=rj(old/'review/checks.json')
for ref in fits:
    if ref!='L1':
        for field,value in fits[ref].items():assert report['magnetics'][ref][field]==value,(ref,field)
        fits[ref]=report['magnetics'][ref]
fits['L1']['MPN']=fits['L1'].pop('core')
fits['L1'].update(pitch_mm=35.56,drill_mm=2.20,max_body_dia_mm=50.8,max_height_mm=38.1,retention_hole_mm=4.8,L_mH=2.2,nominal_tol_mH=[1.98,2.42],DCR_max_ohm=0.270,catalog_rms_A=7.2,Isat_5pct_A=5.7)
# The board is intentionally non-operational. Confirm the full DNP set in CAD.
dnp=sorted(f.GetReference() for f in main.GetFootprints() if f.IsDNP())
assert dnp==sorted(['J7','R31','R32','R33','R34','R201','R211']),dnp
result=dict(status='R4 engineering hold, estimated parameters only',magnetics=fits,footprints=381,track_items=len(geom[0]),original_track_items=len(original[0]),pads=len(geom[1]),new_or_relocated_pads=sum(added.values()),replaced_pads=sum(old_L1.values()),DNP=dnp,same_transformer_copper_items=len(geom[2]),same_zone_outlines=main.GetAreaCount())
(root/'review/checks.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(fits['L1'])
