"""Rebuild both boards with KiCad 10's pcbnew module. Run from haptic-dial."""
import json, math, uuid, re
from pathlib import Path
import pcbnew as k
from parts import *
from dimensions import WIDTH,FRONT,BACK,DEPTH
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
def via(x,y,net="GND",drill=.3,width=.7):
    t=k.PCB_VIA(board);t.SetPosition(p(x,y));t.SetDrill(mm(drill));t.SetWidth(mm(width))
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
    if isc and ref in ("C2","C3"):obj.SetOrientationDegrees(180)
    obj.SetPath(k.KIID_PATH('/'+uid(project)+'/'+uid(project+ref)))
    if not isc:
        if ref in pos:obj.SetOrientationDegrees(pos[ref][2])
        if ref=='J1':obj.SetAttributes(k.FP_SMD)
        obj.Models().clear()
        if ref in models:
            m=k.FP_3DMODEL();m.m_Filename='${KIPRJMOD}/Packages.3dshapes/'+models[ref]+'.step'
            obj.Models().push_back(m)
    for pad in obj.Pads():
        num=pad.GetNumber()
        if not num:continue
        net=pins[list(pinmap[ref]).index(num) if not isc and ref in pinmap else int(num)-1]
        if not net and not isc:net='unconnected-('+ref+'-'+pinmap[ref][num]+'-Pad'+num+')'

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
    holes=[(40,-40),(-40,-40),(-40,40),(40,40)]
    for i,(x,y) in enumerate(holes):
        lib,name='MountingHole','MountingHole_3.2mm_M3'
        hole=k.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty',name)
        hole.SetFPID(k.LIB_ID(lib,name))
        hole.SetAttributes(k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES)
        hole.SetPosition(p(x,-y));hole.SetReference(f'H{i+1}')
        hole.SetValue('M3')
        hole.Value().SetVisible(False);hole.Reference().SetVisible(False);add(hole)
    # Keep the legend aligned with the centres of the functional blocks.
    def stroke(x1,y1,x2,y2,w=.16):
        graphic([(x1,y1),(x2,y2)],k.SHAPE_T_SEGMENT,k.F_SilkS,w)
    for x,txt in [(-42,'SWD'),(-30,'3V3'),(-14,'STM32G431'),(0,'STSPIN233'),(31,'5V IN'),(42,'ENC')]:
        silk(txt,x,64.65,.92)
    for a,b in [(-44.5,12.8),(27.2,44.5)]:stroke(a,63.2,b,63.2,.20)
    for x in [-36,-24,-6.25,9,38]:
        stroke(x,63.2,x,61.7,.23)
    for i,name in enumerate(['REF','DIO','CLK','RST','GND']):silk(name,-39.5,50+2.54*i,.8)
    for i,name in enumerate(['5V','GND','SCL','SDA']):silk(name,39.9,51+2.54*i,.8)
    for x,name in [(-30,'REG'),(32,'PWR')]:
        silk(name,x,47.75,1.)
        for side in [-1,1]:stroke(x+side*2.5,47.75,x+side*4.4,47.75)
    silk('USB',11.5,64.65,.92)
    silk('3PWM',0,60.2,.85)
    silk('CH340N',14,49,.82)
    silk('F1',33,60,.8)
    silk('0.5A',36,60,.8)
    for i,x in enumerate([-3.5,0,3.5]):silk(['W','V','U'][i],x,47.03,.8)
def controls():
    for ref,(x,y,a) in pos.items():part(ref,x,y)
    lands=[]
    for o in board.GetFootprints():
        if o.GetReference() not in pos:continue
        for d in o.Pads():
            if not d.IsOnLayer(k.F_Cu) or not d.GetNumber():continue
            b=d.GetBoundingBox()
            pt=d.GetPosition()
            lands.append([o.GetReference(),d.GetNumber(),pt.x/1e6-100,100-pt.y/1e6,
                          b.GetWidth()/1e6,b.GetHeight()/1e6])
    Path('build/lands.json').write_text(json.dumps(sorted(lands)))
    # All three winding ends run separately on F.Cu up to the isolation links.
    for pts in [[(0,36.033018),(-1.2,36.033018),(-3.5,38.333018),(-3.5,44.175)],
                [(0,38.633018),(1.2,38.633018),(3.5,40.933018),(3.5,44.175)],
                [(0,41.233018),(0,44.175)]]:track('/WINDING',pts,.32)
    # D+ and D- stay over In1, with the reversible port crossover at the pads.
    for name,points in [
        ('DP',[(20.75,59.955),(20.75,60.9),(20.5,61.15),(20,61.15),(19.75,60.9),(19.75,59.955)]),
        ('DM',[(19.25,59.955),(19.25,58.8),(19.15,58.7)]),
        ('DP',[(19.75,59.955),(19.75,58.25),(19.05,57.55),(19.05,56.3875),(19.05,54.1125),
               (19.05,52.9),(19.365,52.585),(19.365,51.475)]),
        ('DM',[(20.25,59.955),(20.25,58.8),(20.35,58.7),(20.35,58.15),(20.95,57.55),(20.95,56.3875),(20.95,54.1125),
               (20.95,52.9),(20.635,52.585),(20.635,51.475)])]:track('/'+name,points,.18)
    for x in [19.15,20.35]:via(x,58.7,'/DM',.25,.55)
    track('/DM',[(19.15,58.7),(20.35,58.7)],.18,'B.Cu')
    for layer,net in [(k.In1_Cu,'GND'),(k.In2_Cu,'V33'),(k.In3_Cu,'VM'),(k.In4_Cu,'GND')]:
        z=k.ZONE(board);z.SetLayer(layer);z.SetNet(nets['/'+net]);z.SetLocalClearance(mm(.2))
        z.SetMinThickness(mm(.17));z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.Outline().NewOutline()
        for x,y in [(-46,42.8),(46,42.8),(46,66),(-46,66)]:z.Outline().Append(p(x,y))
        add(z)
    for net,width,layer,pts in json.loads(Path('tools/routing.json').read_text()):
        if layer=='via':via(*pts,net,.25,.55)
        else:track(net,pts,width,layer)
    board.BuildListOfNets();k.ZONE_FILLER(board).Fill(board.Zones())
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
    silk('HAPTIC   /   B2',0,-45,1.25)
    controls()
    for i in range(12):
        a=math.radians(75-30*i)
        silk('%s%d'%('ABC'[i%3],1+i//3),33.55*math.cos(a),33.55*math.sin(a),.82)
    for i in range(60):
        a=math.radians(6*i)
        def dial(r):return (r*math.cos(a),r*math.sin(a))
        if abs(math.cos(a))>.20 and math.sin(a)<.9:
            graphic([dial(45),dial(46.6 if i%5==0 else 45.7)],k.SHAPE_T_SEGMENT,k.F_SilkS,.23)
def sensor():
    outline(20,3,16)
    part('U1',0,0,(0,4.1));part('U2',-10,-5,(-3.2,0))
    part('C1',-5.7,-5,(1.85,-1.1));part('C2',-9.4,-2.4,(-2.5,.2))
    part('C3',-5.3,-1.905,(0,1.55));part('J1',16,-3.81,(0,-2.5))
    for i,s in enumerate(['5V','G','CL','DA']):silk(s,13,-3.81+i*2.54,.9)
    silk('HAPTIC   /   B2',0,-15,1.3);silk('ANGLE SENSOR    AS5600',0,15,.9)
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
    if not isc:
        for ref,names in pinmap.items():
            for (num,name),net in zip(names.items(),components[ref][2]):
                if not net:
                    n='unconnected-('+ref+'-'+name+'-Pad'+num+')'
                    nets[n]=add(k.NETINFO_ITEM(board,n))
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
    if not isc:
        settings['board']['design_settings']['rules'].update(min_clearance=.15,min_track_width=.16,
            min_via_diameter=.55,min_through_hole_diameter=.25,min_hole_clearance=.22,
            min_hole_to_hole=.28,min_via_annular_width=.14)
        settings['net_settings']['classes']=[dict(name='Default',clearance=.15,track_width=.18,via_diameter=.55,via_drill=.25)]
    settings['sheets']=[[uid(project),'Root']]
    base.with_suffix('.kicad_pro').write_text(json.dumps(settings,indent=2)+'\n')
    manifest={'project':project+'.kicad_pro','pcb':project+'.kicad_pcb','schematic':project+'.kicad_sch'}
    (base.parent/'.backplane.json').write_text(json.dumps(manifest,indent=2)+'\n')
    if not isc:
        root={key:'stator/'+val for key,val in manifest.items()}
        root['mech']='mechanical/HapticDial.step'
        Path('.backplane.json').write_text(json.dumps(root,indent=2)+'\n')
