"""Rebuild the stator with KiCad 10's pcbnew module. Run from haptic-dial."""
import json, math, uuid, re
from pathlib import Path
import pcbnew as k
from parts import *
from dimensions import WIDTH,FRONT,BACK,DEPTH,SHIFT,MOUNT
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
def part(ref,x,y,offset=None):
    val,fp,pins,code=components[ref];lib,name=fp.split(':')
    obj=k.FootprintLoad('stator/Dial.pretty' if lib=='Dial' else '/usr/share/kicad/footprints/'+lib+'.pretty',name)
    obj.SetFPID(k.LIB_ID(lib,name));obj.SetReference(ref);obj.SetValue(val);obj.SetPosition(p(x,y))
    obj.SetPath(k.KIID_PATH('/'+uid(project)+'/'+uid(project+ref)))
    if ref in pos:obj.SetOrientationDegrees(pos[ref][2])
    if ref=='J1':obj.SetAttributes(k.FP_SMD)
    obj.Models().clear()
    if ref in models:
        m=k.FP_3DMODEL();m.m_Filename='${KIPRJMOD}/Packages.3dshapes/'+models[ref]+'.step'
        obj.Models().push_back(m)
    for pad in obj.Pads():
        num=pad.GetNumber()
        if not num:continue
        net=pins[list(pinmap[ref]).index(num) if ref in pinmap else int(num)-1]
        if not net:net='unconnected-('+ref+'-'+pinmap[ref][num]+'-Pad'+num+')'

        if net:netspec=nets[net];pad.SetNet(netspec)
    obj.Value().SetVisible(False);obj.Reference().SetVisible(False)
    if offset:silk(ref,x+offset[0],y+offset[1],.8)
    add(obj)
def main_outline():
    label=silk
    def mark(t,x,y,s=1):label(t,x,y+SHIFT,s)
    # Preserve the spindle at (100,100) in KiCad. Extend only the front edge.
    x=WIDTH/2;top=-BACK;bottom=-FRONT;r=5.;d=r/math.sqrt(2)
    for side in [-1,1]:
        graphic([(side*x,top+r),(side*x,bottom-r)])
        for y,sign in [(top,-1),(bottom,1)]:
            cx=side*(x-r);cy=y-sign*r
            graphic([(cx,y),(cx+side*d,cy+sign*d),(side*x,cy)],k.SHAPE_T_ARC)
    for y in (top,bottom):graphic([(-x+r,y),(x-r,y)])
    holes=[(x,y) for x in (-MOUNT,MOUNT) for y in (-MOUNT,MOUNT)]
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
        graphic([(x1,y1+SHIFT),(x2,y2+SHIFT)],k.SHAPE_T_SEGMENT,k.F_SilkS,w)
    for x,txt in [(-42,'SWD'),(-30,'3V3'),(-14,'STM32G431'),(0,'STSPIN233'),(31,'5V IN'),(42,'REV C')]:
        mark(txt,x,64.65,.92)
    for a,b in [(-44.5,12.8),(27.2,44.5)]:stroke(a,63.2,b,63.2,.20)
    for x in [-36,-24,-6.25,9,38]:
        stroke(x,63.2,x,61.7,.23)
    for i,name in enumerate(['REF','DIO','CLK','RST','GND']):mark(name,-39.5,50+2.54*i,.8)
    for x,name in [(32,'PWR')]:
        mark(name,x,47.75,1.)
        for side in [-1,1]:stroke(x+side*2.5,47.75,x+side*4.4,47.75)
    mark('USB',11.5,64.65,.92)
    mark('3PWM',0,60.2,.85)
    mark('CH340N',14,49,.82)
    mark('F1',33,60,.8)
    mark('0.5A',36,60,.8)
    for i,x in enumerate([-3.5,0,3.5]):mark(['W','V','U'][i],x,47.03,.8)
    label('LDC5072',-34.0,56,.95)
    label('3V3',-34.0,66,.8)
    label('INDUCTIVE',-35,54,.8)
    label('TX',-17.2,53,.8)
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
    from encoder import routes,feeds
    for layer,points in feeds():
        if layer=='via':via(*points,'/WINDING',.25,.55)
        else:track('/WINDING',points,.32,layer)
    extra=routes()
    Path('build/encoder.json').write_text(json.dumps(extra))
    for n,w,layer,seq in extra:
        if layer=='via':via(*seq,'/'+n,.25,.55)
        else:track('/'+n,seq,w,layer)
    # D+ and D- stay over In1, with the reversible port crossover at the pads.
    for name,points in [
        ('DP',[(20.75,59.955),(20.75,60.9),(20.5,61.15),(20,61.15),(19.75,60.9),(19.75,59.955)]),
        ('DM',[(19.25,59.955),(19.25,58.8),(19.15,58.7)]),
        ('DP',[(19.75,59.955),(19.75,58.25),(19.05,57.55),(19.05,56.3875),(19.05,54.1125),
               (19.05,52.9),(19.365,52.585),(19.365,51.475)]),
        ('DM',[(20.25,59.955),(20.25,58.8),(20.35,58.7),(20.35,58.15),(20.95,57.55),(20.95,56.3875),(20.95,54.1125),
               (20.95,52.9),(20.635,52.585),(20.635,51.475)])]:track('/'+name,[(x,y+SHIFT) for x,y in points],.18)
    for x in [19.15,20.35]:via(x,58.7+SHIFT,'/DM',.25,.55)
    track('/DM',[(19.15,58.7+SHIFT),(20.35,58.7+SHIFT)],.18,'B.Cu')
    for layer,net in [(k.In1_Cu,'GND'),(k.In2_Cu,'V33'),(k.In3_Cu,'VM'),(k.In4_Cu,'GND')]:
        z=k.ZONE(board);z.SetLayer(layer);z.SetNet(nets['/'+net]);z.SetLocalClearance(mm(.2))
        z.SetMinThickness(mm(.17));z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.Outline().NewOutline()
        for x,y in [(-48,60),(-38,50),(-25,50),(-19,52),(-14,56),(48,56),(48,84),(-48,84)]:z.Outline().Append(p(x,y))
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
    silk('HAPTIC    /    PLANAR    C',0,-56,1.18)
    controls()
    for i in range(12):
        a=math.radians(75-30*i)
        silk('%s%d'%('ABC'[i%3],1+i//3),33.55*math.cos(a),33.55*math.sin(a),.82)
    for i in range(60):
        a=math.radians(6*i)
        def dial(r):return (r*math.cos(a),r*math.sin(a))
        if abs(math.cos(a))>.20 and math.sin(a)<.9:
            graphic([dial(40),dial(41.6 if i%5==0 else 40.7)],k.SHAPE_T_SEGMENT,k.F_SilkS,.23)
for project,components in boards.items():
    board=k.BOARD();board.SetCopperLayerCount(6)
    board.GetDesignSettings().SetAuxOrigin(p(-WIDTH/2,-FRONT))
    nets={n:add(k.NETINFO_ITEM(board,n)) for n in sorted({n for v in components.values() for n in v[2] if n})}
    for ref,names in pinmap.items():
        for (num,name),net in zip(names.items(),components[ref][2]):
            if not net:
                n='unconnected-('+ref+'-'+name+'-Pad'+num+')'
                nets[n]=add(k.NETINFO_ITEM(board,n))
    motor()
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
            fields=[('LCSC',code)]
            if ref=='U6':
                fields.extend(zip(('Alternate MPN','Alternate LCSC'),U6_ALTERNATE))
            for name,value in fields:
                src=src.replace(tag,f'(property "{name}" "{value}" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))\n\t\t'+tag)
    Path(filename).write_text(link_models(project,src))
    settings=json.load(open('/usr/share/kicad/template/kicad.kicad_pro'))
    settings['meta']['filename']=project+'.kicad_pro'
    settings['board']['design_settings']['rules'].update(min_copper_edge_clearance=.4,min_clearance=.15,min_track_width=.16,
        min_via_diameter=.55,min_through_hole_diameter=.25,min_hole_clearance=.22,
        min_hole_to_hole=.28,min_via_annular_width=.14)
    settings['net_settings']['classes']=[dict(name='Default',clearance=.15,track_width=.18,via_diameter=.55,via_drill=.25)]
    settings['sheets']=[[uid(project),'Root']]
    base.with_suffix('.kicad_pro').write_text(json.dumps(settings,indent=2)+'\n')
    manifest={'project':project+'.kicad_pro','pcb':project+'.kicad_pcb','schematic':project+'.kicad_sch'}
    (base.parent/'.backplane.json').write_text(json.dumps(manifest,indent=2)+'\n')
    root={key:'stator/'+val for key,val in manifest.items()}
    root['mech']='mechanical/HapticDial.step'
    Path('.backplane.json').write_text(json.dumps(root,indent=2)+'\n')
