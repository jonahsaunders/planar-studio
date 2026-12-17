"""S7 local connector libraries, mm. Body models for interference review only."""
from pathlib import Path
import os,re
root=Path(__file__).resolve().parents[1]
local=root/'SMD7.pretty'
lib=Path(os.environ.get('KICAD10_FOOTPRINT_DIR','C:/Program Files/KiCad/10.0/share/kicad/footprints'))
def model(name,blocks):
    def vec(*v):return ' '.join(f'{a/2.54:.7f}' for a in v)
    out=['#VRML V2.0 utf8']
    for x,y,z,w,d,h,metal in blocks:
        color='.67 .68 .69' if metal else '.90 .86 .73'
        out.append('Transform { translation '+vec(x,-y,z)+' children [ Shape { appearance Appearance { material Material { diffuseColor '+color+' } } geometry Box { size '+vec(w,d,h)+' } } ] }')
    (root/'models'/(name+'.wrl')).write_text('\n'.join(out)+'\n')
def ph(n):
    name=f'JST_PH_B{n}B-PH-SM4-TB_1x0{n}-1MP_P2.00mm_Vertical'
    data=(lib/'Connector_JST.pretty'/(name+'.kicad_mod')).read_text(encoding='utf8')
    def adjust(m):return m[0].replace('(width 0.12)','(width 0.15)') if '"F.SilkS"' in m[0] else m[0]
    data=re.sub(r'(?ms)^\s*\(fp_(?:line|poly|rect|arc|circle)\b.*?\(layer "[^"]+"\)',adjust,data)
    data=data.replace('(pad "MP" smd','(pad "" smd')
    data=re.sub(r'\(model "[^"]+"','(model "$'+'{KIPRJMOD}/models/PH'+str(n)+'-envelope.wrl"',data)
    (local/(name+'.kicad_mod')).write_text(data,encoding='utf8')
    w=2*n+3.95
    body=[(0,-1.75,.85,w,5,1.3,0),(0,-3.95,3.9,w-2.9,.6,5.4,0),(0,.45,3,w-2.9,.6,3.5,0)]
    for i in [-1,1]:
        body.extend([(i*(n+1.25),-1.75,3.9,1.45,5,5.4,0),(i*(n+1.25),-1.75,.125,1.25,2.8,.25,1)])
    for x in range(1-n,n,2):
        body.extend([(x,-1.68,2.87,.5,.5,5.5,1),(x,.5,.125,.5,4.88,.25,1)])
    model(f'PH{n}-envelope',body)
    return name
def vh():
    # DEALON L396VH-XXPS Rev A, 2014-11-26, 3P. End pin centre to inside
    # edge of hold-down 2.70. Y separation 11 - (7+3)/2 = 6 mm.
    name='DEALON_L396VH-03PS_1x03_P3.96mm_SMT'
    lines=['(footprint "'+name+'" (version 20260206) (generator "pcbnew") (layer "F.Cu")',
    '(descr "DEALON L396VH-03PS. Confirm pin 1 and mating direction before release.")',
    '(property "Reference" "REF**" (at 0 -7.5) (layer "F.SilkS") (effects(font(size 1 1)(thickness 0.16))))',
    '(property "Value" "'+name+'" (at 0 7) (layer "F.Fab") (effects(font(size 1 1)(thickness 0.16))))','(attr smd)']
    def line(a,b,c,d,l='F.SilkS',w=.16):
        lines.append(f'(fp_line(start {a} {b})(end {c} {d})(stroke(width {w})(type solid))(layer "{l}"))')
    for l,w,a,h,t in [('F.CrtYd',.05,8.5,-6.25,6.25),('F.Fab',.10,7.92,-5.8,3.5)]:
        line(-a,h,a,h,l,w);line(a,h,a,t,l,w);line(a,t,-a,t,l,w);line(-a,t,-a,h,l,w)
    line(-8.07,-5.95,8.07,-5.95)
    for i in (-1,1):
        line(i*8.07,-2.1,i*8.07,3.65);line(i*8.07,3.65,i*5.65,3.65)
    line(-5.68,4.25,-5.68,5.5);line(-5.68,5.5,-6.93,5.5)
    for p,x in enumerate([-3.96,0,3.96],1):
        lines.append(f'(pad "{p}" smd rect(at {x} 2)(size 2.5 7)(layers "F.Cu" "F.Paste" "F.Mask"))')
    for x in [-7.41,7.41]:
        lines.append(f'(pad "" smd rect(at {x} -4)(size 1.5 3)(layers "F.Cu" "F.Paste" "F.Mask"))')
    lines+=['(model "$'+'{KIPRJMOD}/models/L396VH-03PS-envelope.wrl" (offset (xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))',')']
    (local/(name+'.kicad_mod')).write_text('\n'.join(lines)+'\n')
    blocks=[(0,-1.15,2.3,15.84,9.3,4.3,0),(0,-5.1,8.0,14,1.4,7.5,0),(0,2.9,6.3,14,1.2,3.7,0)]
    for i in (-1,1):
        blocks.extend([(i*7.42,-1.15,8,1,9.3,7.5,0),(i*7.41,-4,.15,1,2.8,.3,1)])
    for x in (-3.96,0,3.96):
        blocks.extend([(x,1.4,.57,1.14,5.1,1.14,1),(x,-1.15,5.7,1.14,1.14,11.4,1)])
    model('L396VH-03PS-envelope',blocks)
    return name
