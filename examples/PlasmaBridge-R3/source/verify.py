"""Offline inspection of both R3 KiCad boards using KiCad 10's Python interpreter."""
from pathlib import Path
import pcbnew as k
import collections,csv,json,math,hashlib
P=Path(__file__).resolve().parent
root=P.parent if P.name=='source' else P.parent/'PlasmaBridge-R3'
old=root.parent/'PlasmaBridge-R2'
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
main=board(root/'PlasmaBridge_R3.kicad_pcb')
base=board(old/'PlasmaBridge_R2.kicad_pcb')
def copper(b):
    tracks=sorted((str(type(t)),t.GetNetname(),t.GetLayerName(),*seg(t),t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth(),t.GetDrillValue() if isinstance(t,k.PCB_VIA) else 0) for t in b.GetTracks())
    pads=sorted((f.GetReference(),p.GetNumber(),p.GetNetname(),pt(p.GetPosition()),pt(p.GetSize()),pt(p.GetDrillSize()),p.GetLayerSet().FmtHex()) for f in b.GetFootprints() for p in f.Pads())
    wind=sorted((f.GetReference(),d.GetLayerName(),*seg(d),d.GetWidth()) for f in b.GetFootprints() for d in f.GraphicalItems() if d.GetLayer() in (k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu))
    cuts=sorted([seg(d) for d in list(b.GetDrawings())+[item for fp in b.GetFootprints() for item in fp.GraphicalItems()] if d.GetLayer()==k.Edge_Cuts])
    return tracks,pads,wind,cuts
geom=copper(main);assert geom==copper(base)
assert (root/'PlasmaBridge_R3.kicad_pcb').read_text().split('\n\t(zone\n',1)[-1]==(old/'PlasmaBridge_R2.kicad_pcb').read_text().split('\n\t(zone\n',1)[-1]
assert len(list(main.GetFootprints()))==381
schem={r['Reference']:r for r in read(root/'review/schematic.csv')}
stock={'L1':'B66335Q0250K187','T1':'B66297G0000X187','T2':'B66297G0000X187',**{r:'B66291G0000X187' for r in ('T321','T341','T361')}}
fits={}
for ref,pn in stock.items():
    f=main.FindFootprintByReference(ref)
    assert schem[ref]['MPN']==pn and schem[ref]['Core qty']=='2' and f.GetFieldText('MPN')==pn
    parts=list(f.Models());assert len(parts)==1
    mod=parts[0].m_Filename.replace('$'+'{KIPRJMOD}/','')
    assert (root/mod).is_file()
    x,y=pt(f.GetPosition())
    if ref=='L1':
        assert {pt(p.GetPosition()) for p in f.Pads()}=={(x-23,y),(x+23,y)}
        hx,hy=28.1,25.2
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
s=board(root/'L1/PB3_L1.kicad_pcb');cfg=rj(root/'L1/L1.planar.json')['config'];report=rj(root/'L1/engine-report.json')
paths=rj(root/'L1/paths.json')['paths']
assert s.GetCopperLayerCount()==2 and len(list(s.GetTracks()))==515
via,=[t for t in s.GetTracks() if isinstance(t,k.PCB_VIA)]
assert k.ToMM(via.GetDrillValue())==.9
pads=[p for f in s.GetFootprints() for p in f.Pads()]
assert len(pads)==2 and {pt(p.GetPosition()) for p in pads}=={(100,123)}
assert {(p.IsOnLayer(k.F_Cu),p.IsOnLayer(k.B_Cu)) for p in pads}=={(True,False),(False,True)}
length=0;turns=[];sep=1e9;edge=1e9
for path,l in zip(paths,[k.F_Cu,k.B_Cu]):
    points=[(round(x+100,5),round(y+100,5)) for x,y in path]
    edges=list(zip(points,points[1:]))
    tracks=[t for t in s.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetLayer()==l]
    assert sorted(edges)==sorted(seg(t) for t in tracks)
    assert pt(via.GetPosition())==points[-1 if l==k.F_Cu else 0]
    assert all(abs(k.ToMM(t.GetWidth())-cfg['traceW'])<1e-6 for t in tracks)
    def angle(a):return math.atan2(a[1]-100,a[0]-100)
    n=sum(math.remainder(angle(b)-angle(a),2*math.pi) for a,b in edges)/(2*math.pi)
    turns.append(round(n,6))
    for i,(a,b) in enumerate(edges):
        length+=math.dist(a,b)
        for c,d in edges[i+64:]: # exclude local polyline continuation, include every adjacent revolution
            sep=min(sep,distance(a,b,c,d)-cfg['traceW'])
        for d in s.GetDrawings():
            if d.GetLayer()==k.Edge_Cuts:edge=min(edge,distance(a,b,*seg(d))-cfg['traceW']/2)
assert abs(length-report['slice_length_mm'])<.001 and sep>=.30 and edge>=.50 and turns==[2.,2.],(length,sep,edge,turns)
# Nominal reluctance only, air on all poles for the E+E interleaf. No fringing term.
M=4e-7*math.pi
def gap(AL,area,side,t):
    return 1/(1/(AL*1e-9)+t*1e-3/M*(1/(area*1e-6)+1/(side*1e-6)))*1e9
for ref,n,al,area,ret,th,target in [('T1',4,8200,538,600,0,None),('T2',4,8200,538,600,1.75,3.2),('T321',16,7300,225,217.62,.10,300),('T341',16,7300,225,217.62,.10,300),('T361',18,7300,225,217.62,.13,300)]:
    nominal=gap(al,area,ret,th)
    span=[round(gap(al*scale,area,ret,th*f)*n*n/1e3,3) for scale,f in ((.75,1.10),(1.25,.9))]
    fits[ref].update(turns=n,interleaf_mm=th,AL_nH_T2=round(nominal,3),target_uH=target,primary_estimate_uH=round(nominal*n*n/1e3,3),sensitivity_uH=span)
R=report['slice_Rdc_20_ohm']*24
L=96**2*250e-9
fits['L1'].update(turns=96,fit_width_margin_per_side_mm=.45,center_post_margin_per_side_mm=.7,stack_mm=28.6,window_mm=37,
  slice_turns=turns,series_interfaces=23,length_mm=round(length*24,2),spacing_screen_mm=round(sep,4),profile_clearance_mm=round(edge,4),
  L_mH=round(L*1000,4),L_range_mH=[round(L*f*1000,4) for f in [.9,1.1]],Rdc_20_ohm=round(R,6),dc_watts_at_4A_RMS=round(16*R,4),linear_flux_T_4A_min_area=round(L*4/(96*351e-6),4),linear_flux_T_4A_high_AL=round(1.1*L*4/(96*351e-6),4))
result=dict(revision='R3',status='HOLD. Nominal CAD and simple magnetic estimates only. No thermal, insulation, assembly or functional qualification.',
            compared_R2=['routed segments and vias','footprint pad names, nets, holes, sizes and positions','winding graphics','outline and saved zones'],track_items=len(geom[0]),pads=len(geom[1]),footprint_copper_items=len(geom[2]),magnetics=fits)
(root/'review/checks.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(json.dumps(fits['L1']))
print({r:x.get('primary_estimate_uH') for r,x in fits.items()})
