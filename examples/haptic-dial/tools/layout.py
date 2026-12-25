"""Rebuild both boards with KiCad 10's pcbnew module. Run from haptic-dial."""
import json, math, uuid, re
from pathlib import Path
import pcbnew as k
from parts import *
from dimensions import WIDTH,FRONT,BACK,EX,EY,SUPPORTS,PORT,PORT_D
from link_models import link_models
mm=k.FromMM
def p(x,y):return k.VECTOR2I(round(1e6*(100+x)),round(1e6*(100+y)))
def add(thing): board.Add(thing);return thing
def graphic(pts,kind=k.SHAPE_T_SEGMENT,layer=k.Edge_Cuts,w=.05):
    item=k.PCB_SHAPE(board);item.SetShape(kind);item.SetLayer(layer);item.SetWidth(mm(w))
    if kind==k.SHAPE_T_ARC:item.SetArcGeometry(*[p(*v) for v in pts])
    else:item.SetStart(p(*pts[0]));item.SetEnd(p(*pts[1]))
    return add(item)
def silk(text,x,y,s=1):
    t=k.PCB_TEXT(board);t.SetText(text);t.SetLayer(k.F_SilkS);t.SetPosition(p(x,y))
    t.SetTextSize(k.VECTOR2I(mm(s),mm(s)));t.SetTextThickness(mm(s*.16));add(t)
def via(x,y,net='GND'):
    t=k.PCB_VIA(board);t.SetPosition(p(x,y));t.SetDrill(mm(.3));t.SetWidth(mm(.7))
    t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(nets[net]);add(t)
def track(net,points,w=.30,layer='F.Cu'):
    for a,b in zip(points,points[1:]):
        if p(*a)==p(*b):continue
        t=k.PCB_TRACK(board);t.SetStart(p(*a));t.SetEnd(p(*b))
        t.SetWidth(mm(w));t.SetLayer(board.GetLayerID(layer));t.SetNet(nets[net]);add(t)
def outline(r,corner,mnt):
    for i in range(4):
        def rotate(x,y):return ((x,y),(-y,x),(-x,-y),(y,-x))[i]
        u=r-corner;v=u+corner/math.sqrt(2)
        graphic([rotate(-u,-r),rotate(u,-r)])
        graphic([rotate(u,-r),rotate(v,-v),rotate(r,-u)],k.SHAPE_T_ARC)
        x,y=rotate(mnt,mnt)
        name='MountingHole_3.2mm_M3'
        hole=k.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty',name)
        hole.SetFPID(k.LIB_ID('MountingHole',name))
        hole.SetAttributes(k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES)
        hole.SetPosition(p(x,y));hole.SetReference(f'H{i+1}');hole.SetValue('M3')
        hole.Value().SetVisible(False);hole.Reference().SetVisible(False);add(hole)
def part(ref,x,y,offset=None):
    val,fp,pins,code=components[ref];lib,name=fp.split(':')
    obj=k.FootprintLoad('stator/Dial.pretty' if lib=='Dial' else '/usr/share/kicad/footprints/'+lib+'.pretty',name)
    obj.SetFPID(k.LIB_ID(lib,name));obj.SetReference(ref);obj.SetValue(val);obj.SetPosition(p(x,y))
    if ref in ("C2","C3"):obj.SetOrientationDegrees(180)
    obj.SetPath(k.KIID_PATH('/'+uid(project)+'/'+uid(project+ref)))
    for pad in obj.Pads():
        net=pins[int(pad.GetNumber())-1]
        if net:netspec=nets[net];pad.SetNet(netspec)
    obj.Value().SetVisible(False);obj.Reference().SetVisible(False)
    if offset:silk(ref,x+offset[0],y+offset[1],.8)
    add(obj)
def main_outline():
    # Preserve the spindle at (100,100) in KiCad. Extend only the front edge.
    x=WIDTH/2;top=-BACK;bottom=-FRONT;r=5.;d=r/math.sqrt(2)
    for side in [-1,1]:
        graphic([(side*x,top+r),(side*x,bottom-r)])
        for y,sign in [(top,-1),(bottom,1)]:
            cx=side*(x-r);cy=y-sign*r
            graphic([(cx,y),(cx+side*d,cy+sign*d),(side*x,cy)],k.SHAPE_T_ARC)
    for y in (top,bottom):graphic([(-x+r,y),(x-r,y)])
    holes=[(40,-40),(-40,-40),(-40,40),(40,40)]+SUPPORTS+[PORT]
    for i,(x,y) in enumerate(holes):
        if (x,y)==PORT:
            lib,name='Dial','WirePort'
            hole=k.FootprintLoad('stator/Dial.pretty',name)
            assert hole.Pads()[0].GetDrillSize().x==mm(PORT_D)
        else:
            lib,name='MountingHole','MountingHole_3.2mm_M3'
            hole=k.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty',name)
        hole.SetFPID(k.LIB_ID(lib,name))
        hole.SetAttributes(k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES)
        hole.SetPosition(p(x,-y));hole.SetReference(f'H{i+1}')
        hole.SetValue('Encoder cable' if (x,y)==PORT else 'M3')
        hole.Value().SetVisible(False);hole.Reference().SetVisible(False);add(hole)
    corners=[(EX+i*20.5,-EY+j*15.) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for a,b in zip(corners,corners[1:]+corners[:1]):graphic([a,b],k.SHAPE_T_SEGMENT,k.F_Fab,.15)
    silk('B-G431B-ESC1   /   A2',0,65.45,.9)
    silk('USB',33,43.6,1.05)
    silk('J8   ENC',35,59.5,.95)
    silk('J7',-36,51,1.2)
    silk('A   B   C',-36,54,1.)
def motor():
    main_outline()
    graphic([(0,0),(12,0)],k.SHAPE_T_CIRCLE)
    d=json.load(open('build/checked.json'))
    for t in d['tracks']:track('/WINDING',[(x,-y) for x,y in t['pts']],layer=t['layer'])
    for t in d['vias']+d['pads']:
        x,y=t['x'],-t['y'];n=t.get('number','')
        if n in ('A','B','C'):
            part('TP'+str('ABC'.index(n)+1),x,y);silk(n,x+2.6,y,1.1)
        elif not n.endswith('.1'):via(x,y,'/WINDING')
    silk('HAPTIC   /   01',0,-45,1.25)
    silk('12 COILS     +     16 POLES',0,45.8,.85)
    for i in range(12):
        a=math.radians(75-30*i)
        silk('%s%d'%('ABC'[i%3],1+i//3),33.55*math.cos(a),33.55*math.sin(a),.82)
    for i in range(60):
        a=math.radians(6*i)
        def dial(r):return (r*math.cos(a),r*math.sin(a))
        if abs(math.cos(a))>.20:
            graphic([dial(45),dial(46.6 if i%5==0 else 45.7)],k.SHAPE_T_SEGMENT,k.F_SilkS,.23)
def sensor():
    outline(20,3,16)
    part('U1',0,0,(0,4.1));part('U2',-10,-5,(-3.2,0))
    part('C1',-5.7,-5,(1.85,-1.1));part('C2',-9.4,-2.4,(-2.5,.2))
    part('C3',-5.3,-1.905,(0,1.55));part('J1',16,-3.81,(0,-2.5))
    for i,s in enumerate(['5V','G','CL','DA']):silk(s,13,-3.81+i*2.54,.9)
    silk('HAPTIC   /   01',0,-15,1.3);silk('ANGLE SENSOR    AS5600',0,15,.9)
    silk('I2C    0x36',0,12.5,.9)
    track('+5V',[(16,-3.81),(11.81,-8),(-6.475,-8),(-6.475,-5),(-9.0625,-5)],.4)
    track('+3V3',[(-10.9375,-4.05),(-9.4,-4.05),(-8.625,-3.275),(-8.625,-2.4)],.4)
    track('+3V3',[(-8.625,-3.275),(-5.895,-3.275),(-4.525,-1.905),(-2.475,-1.905),(-2.475,-.635)],.4)
    track('/SCL',[(2.475,-.635),(8.095,-.635),(10,1.27),(16,1.27)])
    track('/SDA',[(2.475,.635),(7.365,.635),(10.54,3.81),(16,3.81)])
    for a,b in [((-10.9375,-5.95),(-12.2,-5.95)),((-4.925,-5),(-3.8,-5)),
                ((-10.175,-2.4),(-10.175,-1.2)),((-6.075,-1.905),(-7.28,-1.905)),
                ((2.475,-1.905),(4.25,-1.905)),((-2.475,1.905),(-4.25,1.905))]:
        track('GND',[a,b],.35);via(*b)
    zone=k.ZONE(board);zone.SetLayer(k.B_Cu);zone.SetNet(nets['GND']);zone.SetLocalClearance(mm(.3))
    zone.SetMinThickness(mm(.3));zone.SetPadConnection(k.ZONE_CONNECTION_FULL)
    zone.Outline().NewOutline()
    for x,y in [(-20,-20),(20,-20),(20,20),(-20,20)]:zone.Outline().Append(p(x,y))
    add(zone);board.BuildListOfNets();k.ZONE_FILLER(board).Fill(board.Zones())
for project,components in boards.items():
    board=k.BOARD();isc=project=='Encoder';board.SetCopperLayerCount(2 if isc else 6)
    board.GetDesignSettings().SetAuxOrigin(p(-20,20) if isc else p(-WIDTH/2,-FRONT))
    nets={n:add(k.NETINFO_ITEM(board,n)) for n in sorted({n for v in components.values() for n in v[2] if n})}
    (sensor if isc else motor)()
    base=Path(project.lower())/project
    filename=str(base)+'.kicad_pcb'
    k.SaveBoard(filename,board)
    # Stable IDs keep rebuilt board diffs readable.
    count=iter(range(100000))
    src=Path(filename).read_text()
    src=re.sub(r'\(uuid "[0-9a-f-]+"\)',lambda _:f'(uuid "{uid(project+"pcb"+str(next(count)))}")',src)
    for ref,(_,_,_,code) in components.items():
        if code:
            tag='(property "Reference" "'+ref+'"'
            src=src.replace(tag,'(property "LCSC" "'+code+'" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))\n\t\t'+tag)
    Path(filename).write_text(link_models(project,src))
    settings=json.load(open('/usr/share/kicad/template/kicad.kicad_pro'))
    settings['meta']['filename']=project+'.kicad_pro'
    settings['board']['design_settings']['rules'].update(min_clearance=.2,min_track_width=.2,
        min_via_diameter=.65,min_through_hole_diameter=.3,min_hole_clearance=.25,
        min_copper_edge_clearance=.4,min_hole_to_hole=.3,min_via_annular_width=.17)
    settings['sheets']=[[uid(project),'Root']]
    base.with_suffix('.kicad_pro').write_text(json.dumps(settings,indent=2)+'\n')
    manifest={'project':project+'.kicad_pro','pcb':project+'.kicad_pcb','schematic':project+'.kicad_sch'}
    (base.parent/'.backplane.json').write_text(json.dumps(manifest,indent=2)+'\n')
    if not isc:
        root={key:'stator/'+val for key,val in manifest.items()}
        root['mech']='mechanical/HapticDial.step'
        Path('.backplane.json').write_text(json.dumps(root,indent=2)+'\n')
