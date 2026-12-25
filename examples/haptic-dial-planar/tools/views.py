"""Plot actual tracks, a projected-area chart and the two 1:1 cutting paths."""
from pathlib import Path
import json,subprocess,math
from encoder import routes,feeds
from dimensions import WIDTH,BACK,FRONT,DEPTH,MOUNT
def data(file):return json.loads(Path('build/'+file+'.json').read_text())
rx=['#6be4d1','#ffa39a'];gold='#ffd27b';muted='#9fbacc';text='#edfbff';bg='#0b1824'
def line(pts,w,color):
    coord=' '.join('%.4f,%.4f'%tuple(p) for p in pts)
    return f'<polyline fill="none" stroke="{color}" stroke-width="{w}" points="{coord}"/>'
def circle(x,y,r,c):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
def label(x,y,t,h=2.25,c=text,b='normal'):
    return f'<text x="{x}" y="{y}" fill="{c}" font-weight="{b}" font-size="{h}">{t}</text>'
art=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1256" viewBox="0 0 240 157" font-family="DejaVu Sans,sans-serif" stroke-linecap="round" stroke-linejoin="round"><rect width="240" height="157" fill="{bg}"/>',
     '<g transform="translate(65 65)">',f'<rect x="{-WIDTH/2}" y="{-BACK}" rx="5" width="{WIDTH}" height="{DEPTH}" fill="#152c3c" stroke="#34526a" stroke-width=".25"/>',circle(0,0,12,bg)]
for x in [-MOUNT,MOUNT]:
    for y in [-MOUNT,MOUNT]:art.append(circle(x,y,1.6,bg))
for t in data('checked')['tracks']:
    if t['layer']=='F.Cu':art.append(line([(x,-y) for x,y in t['pts']],.30,'#a78458'))
for l,pts in feeds():
    if l!='via':art.append(line(pts,.32,'#9c835d'))
for i in range(3):art.extend([circle(0,36.033+2.6*i,1,gold),circle(0,36.033+2.6*i,.5,bg)])
for n,w,l,pts in json.loads(Path('tools/routing.json').read_text()):
    if l=='F.Cu':art.append(line(pts,w,'#407585'))
for ref,num,x,y,w,h in data('lands'):
    art.append(f'<rect x="{x-w/2}" y="{-y-h/2}" width="{w}" height="{h}" fill="#91a9b2" rx=".1"/>')
for n,w,l,pts in routes():
    color={'RX0':rx[0],'RX1':rx[1],'EXC':gold}.get(n,'#528599')
    if l=='via':art.append(circle(*pts,.275,color))
    else:art.append(line(pts,w,color))
art.extend(['</g>',label(135,15,'HAPTIC DIAL     /     REV C',2.6,gold,'bold'),
    label(135,25,'Inductive angle sensing',5.8,text,'bold'),
    label(135,32,'One 116 × 143 mm stator   ·   Six copper layers',2.68,muted)])
for i,(color,title,caption) in enumerate([
    (gold,'Exciter','Six spiral turns on the component side'),
    (rx[0],'Receiver 0','In1 with two short crossovers on In3'),
    (rx[1],'Receiver 1','In2 with two short crossovers on In4')]):
    y=44+i*13
    art.extend([line([(135,y-1),(141,y-1)],.95,color),label(144,y,title,3.15,text,'bold'),label(144,y+4.75,caption,2.6,muted)])
art.extend([label(135,89,'Projected overlap with the target',3.45,text,'bold'),
    label(135,94,'Normalized signed area over one turn',2.6,muted)])
for i in range(5):
    x=137+i*22.5
    art.extend([line([(x,99),(x,130)],.15,'#356078'),label(x-1.9,135,str(i*90)+'°',2.35,muted)])
art.append(line([(137,114.5),(227,114.5)],.2,'#617e95'))
for channel,values in enumerate(data('area')):
    art.append(line([(137+j*.25,114.5-13*v) for j,v in enumerate(values+[values[0]])],.58,rx[channel]))
art+= [label(135,144,'The drawing combines selected layers.',2.45,muted),
       label(135,148,'The curves show geometry only. Voltage is untested.',2.45,muted),'</svg>']
Path('build/encoder.svg').write_text('\n'.join(art))
subprocess.run(['inkscape','build/encoder.svg','-o','review/Encoder.png'],check=True)
# Exactly one profile per file. Both use the same chord clearance as the STEP.
for name,sign in [('aluminium',1),('pet',-1)]:
    a,b=[math.sqrt(r*r-.1**2) for r in [52.3,44.8]]
    shape=f'M {-a} .1 A52.3 52.3 0 0 0 {a} .1 L {b} .1 A44.8 44.8 0 0 1 {-b} .1 Z'
    Path('mechanical/'+name+'.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="110mm" height="110mm" viewBox="-55 -55 110 110"><path transform="scale(1 {sign})" fill="none" stroke="black" stroke-width=".05" d="{shape}"/></svg>\n')
