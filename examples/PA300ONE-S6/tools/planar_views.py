"""Plot copper features of the three saved KiCad footprints in component-side coordinates."""
from planecheck import *
cs={k.F_Cu:'#ffac70',k.In1_Cu:'#56e5c4',k.In2_Cu:'#a9a6ff',k.B_Cu:'#69caff'}
b=k.LoadBoard(str(ROOT/'PA300ONE_S6.kicad_pcb'))
data=json.loads((ROOT/'magnetics/planars.json').read_text())
xml=['<svg xmlns="http://www.w3.org/2000/svg" width="1680" height="1044" viewBox="0 0 1680 1044"><rect width="1680" height="1044" fill="#09131f"/>']
def text(x,y,s,sz=20,c='#ebf3fa',bold=False):
    xml.append(f'<text x="{x}" y="{y}" font-family="Helvetica" font-size="{sz}" font-weight="{"bold" if bold else "normal"}" fill="{c}">{s}</text>')
text(38,50,'PA300ONE   /   S6     Printed auxiliary transformers',32,bold=True)
text(38,89,'Top view of each bare footprint. The gray outlines show core apertures. All four layers share the same scale.',20,'#b0c4d9')
for i,ref in enumerate(data):
    f=b.FindFootprintByReference(ref)
    x,y=xy(f.GetPosition());base=185+i*266
    w=data[ref]
    text(38,base,ref,23,bold=True)
    text(145,base,['5.1 V     /     16 : 1 : 4     /     Two parallel one-turn secondary paths','15 V     /     16 : 3 : 4     /     Series secondary','12 V     /     18 : 3 : 4     /     Series secondary'][i],20,'#bed3e3')
    text(1265,base,'Secondary DC estimate     %.2f mΩ'%(1000*w['S']['copper_20C_ohm']),19,'#bed3e3')
    for j,layer in enumerate(layers):
        start=38+404*j;c=cs[layer]
        if not i:text(start,138,b.GetLayerName(layer)+'      /      '+('Primary and bias' if j<2 else 'Secondary'),22,c,True)
        xml.append(f'<g transform="translate({start+197} {base+125}) scale(4.25)"><rect x="-46.3" y="-25" width="92.6" height="50" fill="#102132"/>')
        for g in f.GraphicalItems():
            if g.GetLayer() not in [layer,k.Edge_Cuts]:continue
            (a,u),(d,v),r=seg(g);core=g.GetLayer()==k.Edge_Cuts
            xml.append(f'<path d="M{a-x} {u-y} L{d-x} {v-y}" stroke-width="{.24 if core else 2*r}" stroke="{"#7e95ac" if core else c}" stroke-linecap="round"/>')
        for p in f.Pads():
            a,u=xy(p.GetPosition())
            for r,col in [(xy(p.GetSize())[0]/2,c),(xy(p.GetDrillSize())[0]/2,'#09131f')]:
                xml.append(f'<circle cx="{a-x}" cy="{u-y}" r="{r}" fill="{col}"/>')
        xml.append('</g>')
text(38,1009,'Ratios are primary : secondary : bias. Resistance assumes 70 µm copper at 20 °C and excludes barrels. Engineering review only.',20,'#b0c4d9')
xml.append('</svg>')
(ROOT/'review/layers/planars.svg').write_text('\n'.join(xml),encoding='utf-8')
