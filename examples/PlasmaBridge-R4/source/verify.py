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
assert sum(changes.values())==8 and sum(removed.values())==4
assert {p[1] for p in changes}=={'/RECT_P','/OUT_P'} and {p[1] for p in removed}=={'/OUT_P'}
assert not Counter(original[1])-Counter(geom[1])
added=Counter(geom[1])-Counter(original[1])
assert sum(added.values())==3 and {p[0] for p in added}=={'L1'}
assert len(list(main.GetFootprints()))==381
def form(b):return sorted((z.GetNetname(),z.GetLayerSet().FmtHex(),str(z.Outline().Format())) for z in b.Zones())
assert form(main)==form(base)
schem={r['Reference']:r for r in read(root/'review/schematic.csv')}
stock={'L1':'B66335Q0250K187','T1':'B66297G0000X187','T2':'B66297G0000X187',**{r:'B66291G0000X187' for r in ('T321','T341','T361')}}
fits={}
for ref,pn in stock.items():
    f=main.FindFootprintByReference(ref)
    assert schem[ref]['MPN']==pn and schem[ref]['Core qty']=='2' and f.GetFieldText('MPN')==pn
    parts=list(f.Models());assert len(parts)==(2 if ref=='L1' else 1)
    mod=parts[0].m_Filename.replace('$'+'{KIPRJMOD}/','')
    assert (root/mod).is_file()
    x,y=pt(f.GetPosition())
    if ref=='L1':
        active={(p.GetNumber(),p.GetNetname(),pt(p.GetPosition()),pt(p.GetDrillSize())[0]) for p in f.Pads() if p.GetNumber()}
        assert active=={(str(no),net,(round(x+d*side,3),y),drill) for d,drill in [(23,2.35),(17.78,2.2)] for side,no,net in [(-1,1,'/RECT_P'),(1,2,'/OUT_P')]}
        hole,=[p for p in f.Pads() if not p.GetNumber()]
        assert hole.GetAttribute()==k.PAD_ATTRIB_NPTH and pt(hole.GetPosition())==(338,167) and pt(hole.GetDrillSize())==(4.8,4.8)
        assert 'L1_hand.wrl' in mod and 'L1_Renco.wrl' in parts[1].m_Filename
        assert (root/'models/L1_Renco.wrl').exists()
        for z in main.GetFootprints():
            if z.GetReference()==ref:continue
            bb=z.GetBoundingBox(False,False)
            assert bb.GetLeft()>k.FromMM(x+28.1) or bb.GetRight()<k.FromMM(x-28.1) or bb.GetBottom()<k.FromMM(y-29.8) or bb.GetTop()>k.FromMM(y+25.8),z.GetReference()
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
L=94**2*250e-9
length=94*.113+.30
ohms=length*.02095
assert length*5 < 199*.3048
fits['L1'].update(original_pad_pitch_mm=46,Renco_pitch_mm=35.56,Renco_model='models/L1_Renco.wrl',Renco_mH=2.2,Renco_max_DCR=.270,retention_hole_mm=4.8,turns=94,turns_by_layer=[24,24,23,23],L_mH=round(1000*L,4),L_range_mH=[round(1000*L*x,4) for x in [.9,1.1]],length_m=round(length,4),Rdc_20_ohm=round(ohms,6),B_linear_at_4A_high_AL=round(1.1*L*4/(94*351e-6),4),dc_W_at_4A=round(16*ohms,3),turns_layer_width_mm=round(24*1.12,3))
result=dict(status='R4 engineering hold, estimated parameters only',magnetics=fits,footprints=381,track_items=len(geom[0]),original_track_items=len(original[0]),pads=len(geom[1]),new_pads=len(added),same_transformer_copper_items=len(geom[2]),same_zone_outlines=main.GetAreaCount())
(root/'review/checks.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(fits['L1'])
