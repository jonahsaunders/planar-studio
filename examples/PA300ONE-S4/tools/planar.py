"""Integrated S4 magnetics. Coordinates in mm. X points toward the converter input.
Positive Y points down in the plan view. The PCB itself is the winding substrate.
The printed paths use three separate KiCad net-tie groups, not ideal wire jumpers.
"""
import math,uuid
from pathlib import Path
from collections import defaultdict
def uid(name):return str(uuid.uuid5(uuid.NAMESPACE_URL,'pa300one-s4/'+name))
# ref, center, 180 deg rotation, Np, Ns, Na and lower feedback resistor
cells={321:(254,280,0,16,1,4,'15k'),341:(46,168,180,16,3,4,'16k5'),361:(344,280,180,18,3,4,'21k9')}
def loc(key,x,y):
    a,b,rot,*_=cells[key]
    sign=-1 if rot else 1
    return (a+x*sign,b+y*sign)
def pattern(key):return 'PL43_'+ '_'.join(map(str,cells[key][3:6]))
# ELP 43/10/28 and I 43/4/28 envelopes. Nominal total height 13.6 mm.
# The magnetic circuit needs a custom effective gap specified by measured AL.
slots=[(0,30.8,10.4),(-19.65,30.8,6.2),(19.65,30.8,6.2)]
def parameters(key):
    _,_,_,p,s,a,_=cells[key]
    return {'P':(p//2,30.7,16.85,6.6,.62,.34,37.4),
            'A':(a//2,40.65,24.75,14.05,.84,.45,43.35),
            'S':(s,35.4,17.8,8.55 if s==1 else 8.35,2.55,2.3 if s==1 else 2.,40.8)}
def paths(key):
    # Each layer is built from the inner plated transition towards a terminal.
    # End segments in the mouth of the spiral allow opposite exits on the two faces.
    result=[];pads=[]
    def path(role,layer,number,inner,pitchN,flip):
        n,x0,west,h0,pitch,width,end=parameters(key)[role]
        orient= -1 if role=='S' else 1
        points=[]
        def put(x,y):
            q=(round(x*orient,5),round(y*flip*orient,5))
            if not points or points[-1]!=q:points.append(q)
        begin=x0 if role!='S' else 35.4
        step=.36 if role!='S' else .10
        if role=='S' and n==1:
            put(end,4.5)
        else:put(begin,0)
        for m in range(pitchN):
            extra=pitch*m
            x=x0+extra+(step if m else 0)
            west1=west+extra
            hh=h0+extra
            # Keep long straight sections parallel under the core. Cut the corners
            # only beyond the legs. Graduated 45-degree ends keep successive
            # diagonal segments from converging near the middle of the spiral.
            bevel=.70+.45*extra
            if role=='S':bevel=1.05+.50*extra
            if role=='A':bevel=2.0+.45*extra
            if role=='S' and n==1:x=end
            put(x,hh-bevel);put(x-bevel,hh)
            put(-west1+bevel,hh);put(-west1,hh-bevel)
            put(-west1,-hh+bevel);put(-west1+bevel,-hh)
            nx=x0+extra+pitch+step if m+1<pitchN else end
            put(nx-bevel,-hh);put(nx,-hh+bevel)
            if m+1<pitchN:put(nx,0)
        put(end,-4.5)
        result.append((role,layer,width,points))
        pads.append((number,*points[-1],1.55 if role!='S' else 2.8,.7 if role!='S' else 1.25))
        if inner:pads.append(({'P':7,'A':8,'S':9}[role],*points[0],1.0 if role!='S' else 2.3,.43 if role!='S' else 1.1))
    for role,i in [('P',1),('A',3)]:
        path(role,'F.Cu',i,True,parameters(key)[role][0],1)
        path(role,'In1.Cu',i+1,False,parameters(key)[role][0],-1)
    ns=cells[key][4]
    if ns==1:path('S','B.Cu',6,False,1,1)
    else:
        path('S','B.Cu',5,True,2,1)
        path('S','In2.Cu',6,False,1,-1)
    if ns==1:
        # The one-turn path goes from the dot (positive local Y) to pin 6.
        # Its stored list starts at negative local Y, so reverse the pad mapping.
        pads[-1]=(5,*pads[-1][1:])
        pads.append((6,*result[-1][3][0],2.8,1.25))
        # Two congruent one-turn paths with the same endpoints. Do not put them in series.
        result.append(('S','In2.Cu',result[-1][2],result[-1][3][:]))
    return result,pads
def make(root,key):
    pat=pattern(key)
    sg='5, 6, 9' if cells[key][4]>1 else '5, 6'
    q=[f'(footprint "{pat}" (version 20260206)(generator "pcbnew")(layer "F.Cu")(attr through_hole exclude_from_pos_files)(net_tie_pad_groups "1, 2, 7" "3, 4, 8" "{sg}")']
    lines,pads=paths(key)
    def line(a,c,l,w):
        q.append(f'(fp_line(start {a[0]} {a[1]})(end {c[0]} {c[1]})(stroke(width {w})(type default))(layer "{l}")(uuid "{uid(pat+str(len(q)))}"))')
    for name,layer,w,points in lines:
        for a,c in zip(points,points[1:]):line(a,c,layer,w)
    for j,x,y,sz,d in pads:
        q.append(f'(pad "{j}" thru_hole circle(at {x} {y})(size {sz} {sz})(drill {d})(layers "*.Cu")(uuid "{uid(pat+str(len(q)))}"))')
    for layer,w,h in [('F.CrtYd',15.75,23.05),('B.CrtYd',15.75,23.05),('F.Fab',14,21.6)]:
        q.append(f'(fp_rect(start {-w} {-h})(end {w} {h})(stroke(width .05)(type default))(fill no)(layer "{layer}")(uuid "{uid(pat+str(len(q)))}"))')
    for y,dx,dy in slots:
        a,c=dx/2,dy/2
        pts=[(a-.55,y-c),(a,y-c+.55),(a,y+c-.55),(a-.55,y+c),(-a+.55,y+c),(-a,y+c-.55),(-a,y-c+.55),(-a+.55,y-c)]
        for x,u in zip(pts,pts[1:]+pts[:1]):line(x,u,'Edge.Cuts',.1)
    q.append('(model "$'+'{KIPRJMOD}/models/PL43.wrl" (offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))')
    (root/'Aux.pretty'/(pat+'.kicad_mod')).write_text('\n'.join(q)+'\n)\n')
    # E above the board, I below. Gap and insulating hardware excluded.
    def box(y,z,dx,dy,dz,col):
        return f'Transform {{ translation 0 {y/2.54} {z/2.54} children [ Shape {{appearance Appearance {{material Material {{diffuseColor {col}}}}} geometry Box {{size {dx/2.54} {dy/2.54} {dz/2.54}}} }} ] }}\n'
    dark='.14 .17 .21'
    model='#VRML V2.0 utf8\n'+box(0,5.45,27.9,43.2,4.1,dark)+box(0,-4.05,27.9,43.2,4.1,dark)
    for y,w in [(0,8.1),(19.65,3.9),(-19.65,3.9)]:model+=box(y,.7,27.9,w,5.4,dark)
    model+=box(0,7.52,28,10,.1,'.21 .26 .31')
    (root/'models'/'PL43.wrl').write_text(model)
