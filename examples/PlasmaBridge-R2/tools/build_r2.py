"""Recreate the PlasmaBridge R2 native files from the unmodified R1 project in KiCad 10."""
import sys, hashlib, re, json
from pathlib import Path
import pcbnew as k
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parent/'PlasmaBridge-R1'
assert root!=src
def file(ext):return root/('PlasmaBridge_R2.kicad_'+ext)
def raw(ext):return (src/('PlasmaBridge_R1.kicad_'+ext)).read_bytes()
def save(ext,s):file(ext).write_bytes(s.encode('utf8'))
def source(ext):return raw(ext).decode('utf8').replace('PlasmaBridge_R1','PlasmaBridge_R2')
assert hashlib.sha256(raw('pcb').replace(b'\r\n',b'\n')).hexdigest()==(root/'baseline/R1-pcb.sha256').read_text().strip()
project=source('pro')
assert project.count('"min_copper_edge_clearance": 0.0')==1
save('pro',project.replace('"min_copper_edge_clearance": 0.0','"min_copper_edge_clearance": 1.0'))
old=source('dru')
new,count=re.subn(r'\(rule "Profile reserve" \(condition "[^"]*"\) ', '(rule "Profile reserve" ',old)
assert count==1
save('dru',new)
# Only change the project and sheet identification. Never replace component references.
s=source('sch').replace('(rev "R1")','(rev "R2")').replace('(title "PlasmaBridge R1 ', '(title "PlasmaBridge R2 ')
s=re.sub(r'\(text "(?:PlasmaBridge_R2[^"\n]*\bR1\b|R1\s+/)',lambda m:re.sub(r'\bR1\b','R2',m.group()),s)
save('sch',s)
(root/'.backplane.json').write_text((src/'.backplane.json').read_text().replace('PlasmaBridge_R1','PlasmaBridge_R2'),encoding='utf8')
board=source('pcb')
assert board.count('(color "Black")')==2 and board.count('(edge_plating yes)')==1
save('pcb',board.replace('(color "Black")','(color "Green")').replace('(edge_plating yes)','(edge_plating no)'))
b=k.LoadBoard(str(file('pcb')))
b.GetTitleBlock().SetRevision('R2')
b.GetTitleBlock().SetTitle('PlasmaBridge   /   Green mask, unplated edges   /   Engineering hold')
def xy(v):return tuple(round(a,6) for a in k.ToMM(v))
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
for d in b.GetDrawings():
    if isinstance(d,k.PCB_TEXT) and (d.GetText()=='R1' or 'PlasmaBridge' in d.GetText()):
        d.SetText(d.GetText().replace('R1','R2'))
# Only strip the six sidewall indicators and their twelve mask openings.
for layer in ('F.Mask','B.Mask','User.1'):
    marks=[d for d in b.GetDrawings() if d.GetLayerName()==layer]
    assert len(marks)==6
    for t in marks:
        assert isinstance(t,k.PCB_SHAPE) and min(xy(t.GetStart())[1],370-xy(t.GetStart())[1])<2
        b.Delete(t)
for net,y,yp in [('CASE_N',3.15,8),('CASE_S',366.85,362)]:
    copper=[t for t in b.GetTracks() if t.GetNetname()=='/'+net]
    wires=[t for t in copper if not isinstance(t,k.PCB_VIA)]
    assert len(wires)==26 and len(copper)==63
    for t in wires:b.Delete(t)
    def line(l,w,p,q):
        t=k.PCB_TRACK(b);t.SetNet(b.FindNet('/'+net));t.SetLayer(l)
        t.SetStart(pt(*p));t.SetEnd(pt(*q));t.SetWidth(k.FromMM(w));b.Add(t)
    for layer in (k.F_Cu,k.B_Cu):
        xs=(9,133,257,381)
        for x,x2 in zip(xs,xs[1:]):line(layer,4.0,(x,y),(x2,y))
        for x in xs:line(layer,3.3,(x,y),(x,yp))
k.SaveBoard(str(file('pcb')),b)
board=k.LoadBoard(str(file('pcb')));board.BuildConnectivity()
fill=k.ZONE_FILLER(board);fill.Fill(board.Zones());k.SaveBoard(str(file('pcb')),board)
print('R2 saved with two masked chassis rails. No sidewall plating.')
