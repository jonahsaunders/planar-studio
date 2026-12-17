"""Compact, isolated footprint witness for the FIT-HOLD land patterns. No functional circuit."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import uuid

import pcbnew as k
from cam_review import artwork, drills, pt, mask_review
from fit_review import PCB, command, flashes
from fit_variant import KEEP
from parts import ROOT, require, save, rows

BASE = 'R4-Witness-HOLD'
DEST = ROOT/'witness'
WIDTH, HEIGHT = 80,55
LOCATION = {'J3':(3.675,26.15),'J8':(19.1,14.05),'U4':(24,30),'SW1':(5.4,46),
            'SW2':(31.475,18.2),'SW3':(31,48),'J118':(59,11),'J120':(48,39),
            'J121':(68,39),'J122':(59,24),'FID1':(4,4),'FID2':(76,4),'FID3':(76,51)}
LABELS = {'J3':(5,17.2),'J8':(19.1,8),'SW1':(5.4,41.25),'SW2':(31.475,13),'SW3':(31,43.6),
          'U4':(24,23.8),'J118':(59,5.4),'J120':(48,33.2),'J121':(68,31.3),'J122':(59,18.2)}
# Each of these four label pairs shares exactly one physical land on J3.
COMMON = {'A1':'01','B12':'01','A4':'02','B9':'02','A9':'03','B4':'03','A12':'04','B1':'04'}


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'PlasmaBridge/R4/witness/'+key))


def strip_nets(ref,block):
    pieces=block.split('\n\t\t(pad "')
    for i,p in enumerate(pieces[1:],1):
        pin=p.split('"')[0]
        # Local pad stacks only. No net crosses between components or distinct connector lands.
        group='EP' if ref=='U4' and pin=='61' else COMMON.get(pin) if ref=='J3' else None
        token=f'(net "LAND_{group}")' if group else ''
        pieces[i]=re.sub(r'\(net "[^"]*"\)',token,p)
    return '\n\t\t(pad "'.join(pieces)


def project(out):
    text=PCB.read_text()
    head=text[:text.index('\n\t(variants ')]
    head=head.replace('(aux_axis_origin 0 370)','(aux_axis_origin 0 55)').replace('"A2"','"A4"')
    head=re.sub(r'\(title "[^"]+"\)','(title "PlasmaBridge R4 isolated footprint witness - HOLD")',head)
    blocks={}
    for chunk in text.split('\n\t(footprint "')[1:]:
        ref=re.search(r'\(property "Reference" "([^"]+)"',chunk)[1]
        if ref not in LOCATION:
            continue
        x,y=LOCATION[ref]
        f='\n\t(footprint "'+chunk[:chunk.index('\n\t)')+3]
        f=re.sub(r'\(at [\d.-]+ [\d.-]+',f'(at {x} {y}',f,count=1)
        f=re.sub(r'\n\t\t\((?:path|sheetname|sheetfile|variant) [^\n]+','',f)
        f=strip_nets(ref,f).replace('C495642','C495548')
        f=f.replace('$'+'{KIPRJMOD}/','$'+'{KIPRJMOD}/../')
        f=re.sub(r'\(uuid "([^"]+)"\)',lambda m:'(uuid "'+uid(m[1])+'")',f)
        blocks[ref]=re.sub(r'[ \t]+\n','\n',f)
    require(blocks.keys()==LOCATION.keys(),'Missing witness footprint')
    data=head+''.join(blocks.values())
    def line(a,b,layer,width):
        return (f'\n\t(gr_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) '
                f'(stroke (width {width}) (type default)) (layer "{layer}") (uuid "{uid(str((a,b)))}"))')
    # Single asymmetric corner for orientation. No tabs or panel rails.
    edge=[(0,0),(WIDTH,0),(WIDTH,HEIGHT),(2,HEIGHT),(0,HEIGHT-2)]
    for a,b in zip(edge,edge[1:]+edge[:1]):
        data+=line(a,b,'Edge.Cuts',.1)
    def label(s,x,y,size=1,back=False):
        layer='B.SilkS' if back else 'F.SilkS'
        mirror='(justify mirror)' if back else ''
        return (f'\n\t(gr_text "{s}" (at {x} {y}) (layer "{layer}") (uuid "{uid(s)}") '
                f'(effects (font (size {size} {size}) (thickness {round(size*.166,3)})) {mirror}))')
    for ref,(x,y) in LABELS.items():
        data+=label(ref,x,y)
    data+=label('R4   /   FIT ONLY',22,3.8,1.45)
    data+=label('HOLD    -    NO POWER',55,50.6,1.35)
    data+=label('PLASMABRIDGE    /    R4',40,12,2,True)
    data+=label('ISOLATED FOOTPRINT STUDY',40,18,1.3,True)
    data+=label('NO USB    /    NO POWER    /    HOLD',40,44,1.45,True)
    data+=line((38,3),(38,51),'F.SilkS',.18)
    # Pin 1 or A1 reference dots on the same side as the corresponding land.
    for x,y in [(9.3,22.95),(17.1,18.45),(21.2,34.9),(64,6.65),(52,28.3),(51,34.65),(71.96,32.4)]:
        data+=(f'\n\t(gr_circle (center {x} {y})(end {round(x+.32,3)} {y})'
               f'(stroke (width 0.16)(type default))(fill yes)(layer "F.SilkS")(uuid "{uid(str((x,y)))}"))')
    (out/(BASE+'.kicad_pcb')).write_text(data+'\n\t(embedded_fonts no)\n)\n')
    config=json.loads(PCB.with_suffix('.kicad_pro').read_text())
    config['meta']['filename']=BASE+'.kicad_pro'
    config['sheets']=[]
    config['schematic']['top_level_sheets']=[]
    config['net_settings']['netclass_patterns']=[]
    # All lands use the R4 logic clearance, including pads with no net assignment.
    classes=config['net_settings']['classes']
    logic,=[c for c in classes if c['name']=='Logic']
    config['net_settings']['classes']=[dict(logic,name='Default',priority=-1)]
    (out/(BASE+'.kicad_pro')).write_text(json.dumps(config,indent=2)+'\n')
    libs=(ROOT/'fp-lib-table').read_text().replace('$'+'{KIPRJMOD}/','$'+'{KIPRJMOD}/../')
    (out/'fp-lib-table').write_text(libs)



def pad_signature(fp):
    x,y=pt(fp.GetPosition())
    return Counter((p.GetNumber(),p.GetPosition().x-x,p.GetPosition().y-y,p.GetShape(),
                    p.GetOrientationDegrees(),pt(p.GetSize()),pt(p.GetDrillSize()),
                    p.GetLayerSet().FmtHex(),p.GetAttribute()) for p in fp.Pads())


def check_isolation(board):
    require(not board.GetTracks() and not board.Zones(),'Unexpected routing')
    require(all(d.GetLayer() in (k.F_SilkS,k.B_SilkS,k.Edge_Cuts) for d in board.GetDrawings()),
            'Unexpected board drawing layer')
    groups=Counter()
    for f in board.GetFootprints():
        r=f.GetReference()
        require(not f.Zones() and all(not k.IsCopperLayer(d.GetLayer()) for d in f.GraphicalItems()),
                'Copper graphic or zone '+r)
        for pad in f.Pads():
            pin=pad.GetNumber()
            net=pad.GetNetname()
            expected='LAND_EP' if (r,pin)==('U4','61') else (
                'LAND_'+COMMON[pin] if r=='J3' and pin in COMMON else '')
            require(net==expected,'Land net mismatch '+r+' '+pin)
            if net:
                groups[net]+=1
    require(groups==Counter(LAND_EP=10,LAND_01=2,LAND_02=2,LAND_03=2,LAND_04=2),
            'Unexpected isolated stack count')


def compare_stencils(original,panel,offsets):
    translated=Counter()
    for (ref,(x,y),tool),n in original.items():
        if ref in KEEP:
            dx,dy=offsets[ref]
            translated[ref,(x+dx,y+dy),tool]+=n
    require(translated==panel and translated.total()==126,'Witness paste differs from FIT-HOLD')


def verify(src,work,out):
    from inspect_r4 import check_report
    path=src/(BASE+'.kicad_pcb')
    board=k.LoadBoard(str(path))
    root=k.LoadBoard(str(PCB))
    check_isolation(board)
    orig={f.GetReference():f for f in root.GetFootprints()}
    fps={f.GetReference():f for f in board.GetFootprints()}
    require(len(board.GetFootprints())==13 and fps.keys()==LOCATION.keys(),'Witness population')
    require(board.GetCopperLayerCount()==4 and board.GetDesignSettings().GetBoardThickness()==2000000,
            'Witness stack')
    offsets={}
    for ref,f in fps.items():
        old=orig[ref]
        require(k.ToMM(f.GetPosition())==LOCATION[ref] and f.GetOrientationDegrees()==old.GetOrientationDegrees()
                and pad_signature(f)==pad_signature(old),'Land pattern mismatch '+ref)
        offsets[ref]=pt(f.GetPosition()-old.GetPosition())
    command('pcb','drc','--severity-all','--format','json','--exit-code-violations','-o',work/'drc.json',path)
    report=json.loads((work/'drc.json').read_text())
    check_report(report,path.name)
    report.pop('date',None)
    (out/'drc.json').write_text(json.dumps(report,indent=2)+'\n')
    mask=mask_review(board,out)
    require(mask['at_020']=={'U4':56,'J3':11},'Critical mask gaps')
    command('pcb','export','pos','--format','csv','--units','mm','--use-drill-file-origin',
            '--exclude-dnp','-o',work/'positions.csv',path)
    positions=rows(work/'positions.csv')
    require(len(positions)==10 and {p['Ref'] for p in positions}==KEEP,'Witness placements')
    records=[]
    for p in positions:
        r=p['Ref']
        x,y=LOCATION[r]
        f=fps[r]
        require(p['Side']=='top' and float(p['PosX'])==x and abs(float(p['PosY'])+y-HEIGHT)<1e-6
                and float(p['Rot'])%360==f.GetOrientationDegrees()%360 and
                f.GetFieldText('LCSC')==orig[r].GetFieldValueForVariant('FIT-HOLD','LCSC'),
                'Witness placement or listing '+r)
        records.append(dict(Ref=r,Part=f.GetFieldText('MPN'),X_mm=x,Y_from_bottom_mm=round(HEIGHT-y,4),
                            Orientation_deg=float(p['Rot'])%360,Status='WITNESS ONLY - HOLD'))
    save(out/'witness-positions-HOLD.csv',records)
    def gerbers(file,name,layers):
        folder=work/name
        folder.mkdir()
        command('pcb','export','gerbers','--no-protel-ext','--layers',','.join(layers),
                '-o',str(folder)+'/',file)
        return {layer:next(folder.glob('*-'+layer.replace('.','_')+'.gbr')).read_text() for layer in layers}
    layers=gerbers(path,'layout',('F.Paste','B.Paste','F.Mask','B.Mask'))
    orig_paste=flashes(gerbers(PCB,'reference',['F.Paste'])['F.Paste'])
    compare_stencils(orig_paste,flashes(layers['F.Paste']),offsets)
    for layer,text in layers.items():
        expected=Counter((r,pt(p.GetPosition())) for r,f in fps.items()
                         for p in f.Pads() if p.IsOnLayer(board.GetLayerID(layer)))
        require(artwork(text)[0]==expected,'Mask or paste mismatch '+layer)
    command('pcb','export','drill','--excellon-separate-th','--drill-origin','absolute','-o',str(work)+'/',path)
    for tag,ref,size in [('PTH','U4',300),('NPTH','J3',650)]:
        holes=drills(next(work.glob('*-'+tag+'.drl')).read_text())
        target=Counter(('ComponentDrill',size,p.GetPosition().x//1000,p.GetPosition().y//1000)
                       for p in fps[ref].Pads() if p.GetDrillSize().x==size*1000)
        require(holes==target and holes.total()==(9 if tag=='PTH' else 2),'Witness drills '+tag)
        if tag=='PTH':
            save(out/'witness-fill-HOLD.csv',[dict(Ref='U4.61',X_mm=x/1000,Y_from_top_mm=y/1000,
                 Drill_mm=d/1000,Status='WITNESS ONLY - fill and cap review') for t,d,x,y in sorted(holes)])
    summary=dict(status='WITNESS ONLY - HOLD',pcb_sha256=sha256(path.read_bytes()).hexdigest(),
                 size_mm=[WIDTH,HEIGHT],tracks=0,zones=0,placements=len(records),fiducials=3,
                 copied_pads=sum(len(f.Pads()) for f in fps.values()),matched_paste=126,
                 plated=9,unplated=2,mask=mask)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory(dir=ROOT) as d, TemporaryDirectory() as w:
        folder=Path(d)
        project(folder)
        outputs=[p.name for p in folder.iterdir()]
        evidence=Path(w)/'checks'
        evidence.mkdir()
        verify(folder,Path(w),evidence)
        if args.write:
            DEST.mkdir(exist_ok=True)
        for path in [folder/name for name in outputs]+list(evidence.iterdir()):
            saved=DEST/path.name
            if args.write:
                saved.write_bytes(path.read_bytes())
            else:
                require(saved.read_bytes()==path.read_bytes(),'Stale witness '+path.name)
