"""Draw the axial dimension stack as vector geometry in the assembly guide."""
from pathlib import Path
out=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 610" role="img" aria-label="Dial section through the rotation axis">
<rect width="1180" height="610" rx="16" fill="#f6f7f4"/>
<g font-family="Arial, sans-serif" fill="#17313a">
<text x="38" y="48" font-size="26" font-weight="bold">Haptic Dial   /   Axial section</text>
<text x="1140" y="46" font-size="16" text-anchor="end">REV A2    ·    DIMENSIONS IN MM</text>''']
def xy(x,y):return 394+7*x,224-7*y
def rect(l,r,z,t,col):
    x,y=xy(l,t)
    out.append(f'<rect x="{x}" y="{y}" width="{(r-l)*7}" height="{(t-z)*7}" stroke="#17313a" stroke-width="0.8" fill="{col}"/>')
def both(l,r,z,t,c):
    rect(l,r,z,t,c);rect(-r,-l,z,t,c)
def call(i,x,z,y,name,detail):
    px,py=xy(x,z)
    out.append(f'''<path d="M{px},{py} H{738+i*3} L789,{y} H808" fill="none" stroke="#758591"/>
    <circle cx="{px}" cy="{py}" r="3" fill="#17313a"/>
    <text x="822" y="{y+4}" font-size="17" font-weight="bold">{name}</text>
    <text x="822" y="{y+27}" font-size="15" fill="#45616a">{detail}</text>''')
green='#2b8868';light='#cedce2';gray='#748c9a'
rect(-30,30,6.6,12.6,'#365363')
for s in (1,-1):
    def pair(l,r,z,t,col):both(l,r,*sorted((s*z,s*t)),col)
    pair(3.07,10,0,1.6,light)
    pair(3.07,29,1.6,5.2,light)
    pair(3.07,29,5.2,6.6,gray)
    pair(19,27,2.1,5.1,'#d8664a' if s==1 else '#448db6')
both(12,48,-.8,.8,green)
both(4.25,5.3,-28.7,-23.7,light);both(3.07,4.25,-28.7,-22.8,light)
both(3.07,4.3,-8.6,-6.6,light)
both(9.55,24.5,-22.6,-8.6,gray);both(39.5,48,-22.6,-8.6,gray)
both(8,9.55,-16.6,-14.6,gray)
for z in [-14.6,-22.6]:
    both(3,9.5,z,z+6,'#b4c6cd')
    for x in (-6.25,6.25):
        px,py=xy(x,z+3)
        out.append(f'<circle cx="{px}" cy="{py}" r="15" fill="#e0ebed" stroke="#81939a"/>')
rect(-3,3,-26,9,'#e5b44a')
rect(-3,3,-28.5,-26,'#d8664a')
rect(-20,20,-33.2,-31.6,green);rect(-1.95,1.95,-31.6,-29.85,'#182e39')
out.append('<path d="M394 90V490" stroke="#66757f" stroke-dasharray="6 4"/>')
call(0,26,10,104,'Knob and shaft','Ø60 grip on a Ø6 × 35 brass shaft')
call(1,22.5,3.6,160,'Upper magnet carrier','16 axial magnets, Ø8 × 3')
call(2,45,0,219,'Stator at Z = 0','0.8 clearance to each moving carrier')
call(3,24,-3.6,277,'Lower magnet carrier','Opposite poles face across the PCB')
call(4,7,-11.6,335,'Bearing frame','Two 626ZZ bearings, 0.2 axial play')
call(5,2,-27.3,404,'Encoder magnet','Ø6 × 2.5, diametric magnetization')
call(6,1,-30.8,467,'AS5600 angle sensor','1.35 nominal gap to the package')
out.append('''<text x="38" y="546" font-size="16">The section omits the offset fasteners, wire harness and front-mounted controller.</text>
<text x="38" y="573" font-size="16">Set clearances with the finished parts. The STEP model shows nominal dimensions.</text></g></svg>''')
Path('review/section.svg').write_text('\n'.join(out))
