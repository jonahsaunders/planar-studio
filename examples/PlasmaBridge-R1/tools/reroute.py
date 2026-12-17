"""Build the PlasmaBridge R1 copper from an unmodified S7J file. KiCad 10.0.6 Python."""
import pcbnew as k, sys, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parent/'PA300ONE-S7J'
original=src/'PA300ONE_S7J.kicad_pcb'
assert hashlib.sha256(original.read_bytes().replace(b'\r\n',b'\n')).hexdigest()=='b79164b705d0d9159da5aeee50327cb93f50e4a2e73e40a8fdffb16c97debdbb'
out=root/'PlasmaBridge_R1.kicad_pcb'
out.write_bytes(original.read_bytes())
b=k.LoadBoard(str(out))
F,B=k.F_Cu,k.B_Cu
def xy(v):return tuple(round(a,6) for a in k.ToMM(v))
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
def name(t):return t.GetNetname().lstrip('/')
def via(t):return isinstance(t,k.PCB_VIA)
def route(n,w,*points,layer=F):
    net=b.FindNet('/'+n)
    assert net is not None
    for a,c in zip(points,points[1:]):
        dx,dy=(abs(round((p-q)*1e6)) for p,q in zip(a,c))
        assert (dx or dy) and (dx==dy or not min(dx,dy)),(n,a,c)
        t=k.PCB_TRACK(b)
        t.SetLayer(layer)
        t.SetStart(pt(*a));t.SetEnd(pt(*c));t.SetWidth(k.FromMM(w));t.SetNet(net)
        b.Add(t)
def remove(n,condition=lambda t,a,c:True):
    items=[t for t in b.GetTracks() if name(t)==n and condition(t,xy(t.GetStart()),xy(t.GetEnd()))]
    assert items,n
    for t in items:b.Delete(t)
# ADC inputs. Retain the analog filter chain. Bring C27's supply via closer to
# the capacitor and use the corridor between C27 and C21 for both inputs.
v=next(t for t in b.GetTracks() if via(t) and name(t)=='VLOGIC' and xy(t.GetPosition())==(22.32,36.675))
v.SetPosition(pt(21.77,37.61))
remove('VLOGIC',lambda t,a,c:c==(22.32,36.675))
route('VLOGIC',.2,(21,38),(21.38,38),(21.77,37.61))
for n in ('ADC_I','ADC_V'):
    remove(n,lambda t,a,c:via(t) or max(a[1],c[1])>34.28 or max(a[0],c[0])>24.01)
route('ADC_I',.16,(22,40.5625),(22,39.33),(22.35,38.98))
route('ADC_I',.20,(22.35,38.98),(22.35,37.29),(20.26,35.2),(19.475,35.2),(18.55,34.275))
route('ADC_V',.16,(23.2,40.5625),(23.2,39.53),(22.79,39.12))
route('ADC_V',.20,(22.79,39.12),(22.79,35.465),(22.2,34.875),(22.2,34.275))
# Form one front-side test link under U7. Keep the U7.3 fanout straight.
remove('TEST_N',lambda t,a,c: (a in [(12.19,70.9),(13.09,71.8),(15.1,71.8),(15.3,71.6),(15.3,71.175)]) or (a==(16,70.475) and c==(15.3,71.175)))
remove('TEST_N',lambda t,a,c:via(t) or t.GetLayer()==B or c==(13.46,67.1))
remove('P_AH',lambda t,a,c:a==(14.1,69.835) or c==(14.1,69.835))
route('P_AH',.2,(14.1,64.5),(14.1,68.25),(13.46,68.89),(13.46,70.475))
route('TEST_N',.2,(12.19,70.475),(12.19,67.65),(13.46,66.38),(13.46,65.525))
route('TEST_N',.2,(12.19,70.475),(12.19,71.1),(13.19,72.1),(13.72,72.1),(14.095,71.725),(14.095,69.37),(14.565,68.9),(15.6,68.9),(16,69.3),(16,70.475))
remove('B_AH',lambda t,a,c:not (a[1]==c[1]==74))
route('B_AH',.2,(14.73,70.475),(14.73,74))
# Three identical Kelvin sense branches. Preserve all 0.90 mm source and
# shunt segments. Enter the filter along the front, between gate resistor lands.
for i,ox,oy in [(1,0,0),(2,-240,-116),(3,67,0)]:
    n='FX%d_SH'%i
    remove(n,lambda t,a,c:via(t) or k.ToMM(t.GetWidth())<.8)
    route(n,.35,*[(x+ox,y+oy) for x,y in [(265.3,332),(266.05,332),(271,336.95),(271,338.9),(273.1,341),(277,341)]])
# U116's threshold tap enters from the inside of the package. This frees
# the vertical H_SENSE run to U117. Keep the crossover at H_K on the rear.
remove('H_HIGH')
route('H_HIGH',.28,(120.8625,206.95),(121.575,206.95),(122.6125,205.9125),(129,205.9125),(129,209.0875))
remove('H_SENSE',lambda t,a,c: max(a[1],c[1])>207 or (t.GetLayer()==B and a==(125,206.95)))
route('H_SENSE',.28,(123.1375,206.95),(123.1375,213.8625),(122,215),(122,220.45),(121.5,220.95),(120.8625,220.95))
# Shorten the controller request and land closer to the existing return via.
v=next(t for t in b.GetTracks() if via(t) and name(t)=='SHOT_REQ' and xy(t.GetPosition())==(28,121.095))
v.SetPosition(pt(31.45,121.095))
remove('SHOT_REQ',lambda t,a,c:not via(t) and (t.GetLayer()==B or a==(28,121.095)))
route('SHOT_REQ',.18,(28.55,41.8),(29.8,41.8),(30.5,42.5),(30.5,55),(30.75,55.25),(30.75,92.5),(31.45,93.2),(31.45,121.095),layer=B)
route('SHOT_REQ',.24,(31.45,121.095),(33,121.095))
# Keep both silkscreen warnings legible and fit the name into the existing panel.
for t in b.GetDrawings():
    if not isinstance(t,k.PCB_TEXT):continue
    s=t.GetText()
    if s=='PA300ONE':
        t.SetText('PlasmaBridge');t.SetTextSize(pt(2.52,3.55))
    elif 'PA300ONE' in s or s=='S7J':
        t.SetText(s.replace('PA300ONE','PlasmaBridge').replace('S7J','R1'))
b.GetTitleBlock().SetTitle('PlasmaBridge   /   Planar plasma power supply   /   Engineering hold')
b.GetTitleBlock().SetRevision('R1')
k.SaveBoard(str(out),b)
b=k.LoadBoard(str(out));b.BuildConnectivity()
filler=k.ZONE_FILLER(b)
filler.Fill(b.Zones())
k.SaveBoard(str(out),b)
print('PlasmaBridge R1',len(b.GetTracks()),sum(via(t) for t in b.GetTracks()),'vias')
