"""Nominal envelopes in millimetres. Renco commercial L1 only."""
from pathlib import Path
import math
base=Path(__file__).resolve().parent.parent
dark='.11 .13 .16'; pin='.72 .75 .78'
def v(*args):return ' '.join(f'{a/2.54:.5f}' for a in args)
def render(color,geom):
    return 'Shape { appearance Appearance { material Material { diffuseColor '+color+' specularColor .23 .21 .18 shininess .34 } } geometry '+geom+' }\n'
def ring(rows,color):
    m=len(rows);n=len(rows[0])
    ids=[]
    for i in range(m):
        for j in range(n):
            a,b=i*n,((i+1)%m)*n
            k=(j+1)%n
            ids.append(f'{a+j} {a+k} {b+k} {b+j} -1')
    data=', '.join(v(*p) for row in rows for p in row)
    parts.append(render(color,'IndexedFaceSet { solid FALSE creaseAngle 0.74 coord Coordinate { point [ '+data+' ] } coordIndex [ '+', '.join(ids)+' ] }'))
def cyl(x,y,z,r,ri,h,c):
    ring([[(x+a*math.cos(i*math.pi/36),y+a*math.sin(i*math.pi/36),z+b) for a,b in [(ri,0),(ri,h),(r,h),(r,0)]] for i in range(72)],c)
def finish(name):
    (base/'models'/('L1_'+name+'.wrl')).write_bytes(('#VRML V2.0 utf8\n# Review only. Nominal envelope, mounting and insulation unresolved.\n'+''.join(parts)).encode())
parts=[]
# Simplified black sleeved 50.80 mm cylinder with center mounting clearance.
cyl(0,0,0,25.4,2.4,2.1,dark)
cyl(0,0,2.1,24.9,2.4,33.9,'.112 .14 .17')
cyl(0,0,36,25.4,2.4,2.1,dark)
for side in [-1,1]:cyl(side*17.78,0,-3,0.61,.01,3.2,pin)
finish('Renco')
