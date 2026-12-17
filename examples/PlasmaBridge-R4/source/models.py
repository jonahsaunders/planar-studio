"""Nominal envelopes in millimetres. Visual wire rings indicate turn count only."""
from pathlib import Path
import math
base=Path(__file__).resolve().parent.parent
ferrite='.16 .19 .21'; resin='.93 .83 .60'; dark='.11 .13 .16'; pin='.72 .75 .78'; brown='.79 .28 .072'
def v(*args):return ' '.join(f'{a/2.54:.5f}' for a in args)
def render(color,geom):
    return 'Shape { appearance Appearance { material Material { diffuseColor '+color+' specularColor .23 .21 .18 shininess .34 } } geometry '+geom+' }\n'
def box(x,y,z,w,d,h,c):
    parts.append('Transform { translation '+v(x,y,z)+' children [ '+render(c,'Box { size '+v(w,d,h)+' }')+' ] }\n')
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
def winding(y,xr,zr,color):
    rows=[]
    for i in range(4):
        for k in range(5):
            a=(i+k/4)*math.pi/2
            cx=(xr-3)*(1 if i in (0,3) else -1)
            cz=(zr-3)*(1 if i in (0,1) else -1)
            rows.append([(cx+(3+.534*math.cos(t))*math.cos(a),y+.534*math.sin(t),31+cz+(3+.534*math.cos(t))*math.sin(a)) for t in [m*math.pi/4 for m in range(8)]])
    ring(rows,color)
def finish(name):
    (base/'models'/('L1_'+name+'.wrl')).write_bytes(('#VRML V2.0 utf8\n# Review only. Nominal envelope, mounting and insulation unresolved.\n'+''.join(parts)).encode())
parts=[]
# The yoke is offset 2 mm toward the north of the PCB to clear the bank capacitors.
for sign in [-1,1]:
    box(0,2+sign*23.15,31,55,9.3,21,ferrite)
    box(sign*23.125,2,31,8.75,37,21,ferrite)
    box(0,2+sign*17.2,30,37,1.0,41,resin)
    box(0,2+sign*20,11,37,4,6,resin)
    for i in range(7):box(5*(i-3),2+sign*20,5,1,.4,6,pin)
    # Separate insulating supports. Keep pins away from the copper on the base board.
    for k in [-1,1]:box(k*17.4,2+sign*20,4,2,5,8,dark)
    cyl(sign*23,0,-3,0.52,0.02,12,pin)
    box(sign*23,8.5,9,1.2,17.5,1.2,brown)
    box(sign*19,16.7,9,8.8,1.2,1.2,brown)
    box(sign*15,16.7,19,1.2,1.2,20,brown)
box(0,2,31,17.2,37,21,ferrite)
box(0,2,31,20.3,33.4,23.6,resin)
for j,n in enumerate([24,24,23,23]):
    for i in range(n):
        winding(2+(i-(n-1)/2)*1.12,10.75+j*1.17,12.4+j*1.17,brown if i%2 else '.84 .34 .08')
finish('hand')
parts=[]
# Simplified black sleeved 50.80 mm cylinder with center mounting clearance.
cyl(0,0,0,25.4,2.4,2.1,dark)
cyl(0,0,2.1,24.9,2.4,33.9,'.112 .14 .17')
cyl(0,0,36,25.4,2.4,2.1,dark)
for side in [-1,1]:cyl(side*17.78,0,-3,0.61,.01,3.2,pin)
finish('Renco')
