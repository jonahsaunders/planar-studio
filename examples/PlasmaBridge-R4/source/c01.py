"""Derive and audit a passive R4Q process coupon. Only C01 can be exported."""
from collections import Counter
from hashlib import sha256
import argparse
from base64 import b64encode
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import pcbnew as k
from cam_review import CU, artwork, export, mask_review, normalized, seg, verify_drills
from fit_review import command, flashes
from guard_board import uid, fresh
from inspect_r4 import check_report
from kistack.convert_position import convert_positions
from parts import ROOT, rows, require, save
from witness import check_isolation, pad_signature

BASE = 'C01-DFM-ONLY'
MFG = ROOT/'manufacturing'
DEST = MFG/'C01'
Q = ROOT/'R4Q'
PCB = Q/'PlasmaBridge_R4Q.kicad_pcb'
FIT = Q/'fit'/'R4Q-Fit-Only-HOLD.kicad_pcb'
MARKS = {'FID1':(6,6),'FID2':(74,6),'FID3':(6,74),'FID4':(14.5,37.25),'FID5':(33.5,51.75)}
PARTS = {'U4':'RP2350A','J3':'USB4110-GF-A'}
BAR = (48,68,37,20)
CORNERS = [(0,0),(80,0),(80,80),(0,80),(0,0)]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def derive(folder):
    require(digest(FIT)==json.loads((Q/'fit'/'summary.json').read_text())['sha256'],'Fit revision changed')
    text=FIT.read_text()
    prefix=text[:text.index('\n\t(footprint "')]
    prefix=prefix.replace('(aux_axis_origin 0 370)','(aux_axis_origin 0 80)').replace('(paper "A2")','(paper "A4")')
    prefix=prefix.replace('R4Q isolated footprint witness only - HOLD','C01  /  PROCESS COUPON ONLY  /  HOLD')
    prefix=prefix.replace('(rev "R4Q")','(rev "C01")')
    chunks=[prefix]
    for block in re.findall(r'\n\t\(footprint ".*?\n\t\)',text,re.S):
        ref=re.search(r'\(property "Reference" "([^"]+)"',block)[1]
        if ref not in PARTS and ref not in MARKS:
            continue
        if ref in MARKS:
            x,y=MARKS[ref]
            block=re.sub(r'\n\t\t\(at [^\n]*',f'\n\t\t(at {x} {y})',block,count=1)
        chunks.append(fresh(block,'C01.'+ref))
    def line(layer,start,end,width):
        x,y=start
        a,b=end
        key=uid(('c01',layer,start,end))
        chunks.append(f'(gr_line(start {x} {y})(end {a} {b})(stroke(width {width})(type default))(layer "{layer}")(uuid "{key}"))')
    for start,end in zip(CORNERS,CORNERS[1:]):
        line('Edge.Cuts',start,end,.1)
    # Isolated etch specimens only. None is a circuit, test port or connection.
    x0,x1,top,count=BAR
    for layer in CU:
        for i in range(count):
            y=round(top+.32*i,2)
            line(layer,(x0,y),(x1,y),.16)
    for title,x,y,size in [
        ('PLASMABRIDGE     /     C01',40,12,2.3),('PROCESS COUPON     +     DFM ONLY',40,18,1.45),
        ('J3',5,29,1.3),('U4',24,34,1.3),('0.16 / 0.16 mm',58,32,1.3),
        ('4 LAYERS',58,48,1.2),('2 oz    /    ENIG',58,51,1.2),
        ('HOLD    /    NO POWER    /    NO USB',40,63,1.65),('LOT',38,72,1.2)]:
        chunks.append(f'(gr_text "{title}"(at {x} {y})(layer "F.SilkS")(uuid "{uid("C01"+title)}")'
                      f'(effects(font(size {size} {size})(thickness {size*.16}))))')
    for label,x,y in [('A1',9.4,36.95),('pin1',21.2,49.1)]:
        chunks.append(f'(gr_circle(center {x} {y})(end {x+.32} {y})(stroke(width .15)(type default))(fill yes)(layer "F.SilkS")(uuid "{uid("C01"+label)}"))')
    chunks.append(f'(gr_rect(start 43 69)(end 70 75)(stroke(width .18)(type default))(fill no)(layer "F.SilkS")(uuid "{uid("lotbox01")}"))')
    path=folder/(BASE+'.kicad_pcb')
    path.write_text('\n'.join(chunks)+'\n(embedded_fonts no))\n')
    config=json.loads(FIT.with_suffix('.kicad_pro').read_text())
    config['meta']['filename']=BASE+'.kicad_pro'
    path.with_suffix('.kicad_pro').write_text(json.dumps(config,indent=2)+'\n')
    table=(FIT.parent/'fp-lib-table').read_text().replace('/../Bank.pretty','/../../R4Q/Bank.pretty')
    (folder/'fp-lib-table').write_text(table)
    return path


def audit(folder,work):
    path=folder/(BASE+'.kicad_pcb')
    source=k.LoadBoard(str(PCB))
    board=k.LoadBoard(str(path))
    before=json.loads((Q/'review/summary.json').read_text())
    require(digest(PCB)==before['sha256'][PCB.name],'Converter revision drift')
    require(board.GetCopperLayerCount()==4 and board.GetDesignSettings().GetBoardThickness()==2000000,
            'Expected four layers and 2 mm thickness')
    require(path.read_text().count('(thickness 0.07)')==4 and '(copper_finish "ENIG")' in path.read_text(),'Stack')
    fps={f.GetReference():f for f in board.GetFootprints()}
    require(len(board.GetFootprints())==7 and set(fps)==set(PARTS)|set(MARKS),'Unapproved footprint set')
    for ref,fp in fps.items():
        orig=source.FindFootprintByReference(ref)
        require(pad_signature(fp)==pad_signature(orig) and fp.GetOrientationDegrees()==orig.GetOrientationDegrees(),
                'Footprint drift '+ref)
        if ref in MARKS:
            require(tuple(k.ToMM(fp.GetPosition()))==MARKS[ref],'Target drift')
        else:
            require(fp.GetPosition()==orig.GetPosition(),'Placement drift')
    bars=[d for d in board.GetDrawings() if k.IsCopperLayer(d.GetLayer())]
    wanted=Counter((layer,48000000,37000000+320000*j,68000000,37000000+320000*j,160000)
                   for layer in CU for j in range(20))
    actual=Counter((d.GetLayerName(),d.GetStart().x,d.GetStart().y,d.GetEnd().x,d.GetEnd().y,d.GetWidth())
                   for d in bars if d.GetShape()==k.SHAPE_T_SEGMENT)
    require(len(bars)==80 and wanted==actual,'Only the isolated line array is allowed')
    # Exclude only the verified, disjoint copper strokes from the existing fit-only check.
    for item in bars:
        board.Delete(item)
    check_isolation(board)
    command('pcb','drc','--severity-all','--format','json','--exit-code-violations','-o',folder/'drc.json',path)
    report=json.loads((folder/'drc.json').read_text())
    check_report(report,path.name)
    report.pop('date',None)
    (folder/'drc.json').write_text(json.dumps(report,indent=2)+'\n')
    result=mask_review(board,folder)
    require(result==before['cam']['front_mask'],'Mask or USB land change')
    cam=work/'CAM'
    plots=export(path,cam,False)
    hits=verify_drills(board,cam,folder)
    require(rows(folder/'selective-fill.csv')==rows(Q/'review/selective-fill.csv'),'Fill pattern changed')
    expected=Counter(seg(tuple(v*1000000 for v in a),tuple(v*1000000 for v in b))
                     for a,b in zip(CORNERS,CORNERS[1:]))
    require(artwork(plots['Edge.Cuts'])[2]==expected,'Perimeter drift')
    # Read back all 80 X2 copper strokes, including the inner layers.
    for layer in CU:
        lines=plots[layer]
        require(lines.count('D01*')==20 and re.search(r'%ADD\d+C,0\.160+[*]%',lines),'Etch pattern '+layer)
        for index in range(20):
            y=37000000+index*320000
            require(f'X48000000Y-{y}D02*\nX68000000Y-{y}D01*' in lines,'Bar location '+layer)
    paste=flashes(plots['F.Paste'])
    reference=work/'baseline'
    reference.mkdir()
    command('pcb','export','gerbers','--no-protel-ext','--layers','F.Paste','-o',str(reference)+'/',PCB)
    original=flashes(next(reference.glob('*-F_Paste.gbr')).read_text())
    require(original.total()==919 and paste==Counter({p:n for p,n in original.items() if p[0] in PARTS}) and
            Counter(p[0] for p in paste.elements())==Counter(U4=64,J3=16) and not flashes(plots['B.Paste']),
            'Aperture mismatch')
    command('pcb','export','pos','--format','csv','--units','mm','--use-drill-file-origin','--exclude-dnp',
            '-o',work/'raw.csv',path)
    convert_positions(work/'raw.csv',work/'converted.csv')
    save(folder/'CPL.csv',rows(work/'converted.csv'))
    cpl=rows(folder/'CPL.csv')
    require(len(cpl)==2 and {r['Designator'] for r in cpl}==set(PARTS),'Population drift')
    bom=[]
    full=rows(Q/'review/R4Q-partfinder-HOLD.csv')
    for row in cpl:
        ref=row['Designator']
        fp=fps[ref]
        x,y=k.ToMM(fp.GetPosition())
        require(row['Layer']=='T' and float(row['Mid X'])==x and abs(float(row['Mid Y'])+y-80)<1e-6 and
                float(row['Rotation'])%360==fp.GetOrientationDegrees()%360,'Orientation '+ref)
        part,=[r for r in full if r['Reference']==ref]
        require(part['MPN']==PARTS[ref],'Part change')
        bom.append(dict(Designator=ref,Manufacturer=part['Maker'],MPN=part['MPN'],
                   Footprint=fp.GetFPID().GetLibItemName(),Qty_per_assembled=1,
                   Qty_for_three=3,Listing_to_recheck=part['LCSC Part #'],Status='RFQ ONLY'))
    save(folder/'BOM.csv',bom)
    record=dict(status='QUOTE ONLY - NOT RELEASED',source_sha256=digest(PCB),pcb_sha256=digest(path),
                size_mm=[80,80],stack='4 x 70 um nominal, 2 mm FR4, green, ENIG',
                isolated_bars_per_copper_layer=20,tracks=0,zones=0,front_paste=80,back_paste=0,
                holes=hits,mask=result,targets=MARKS,normalized_cam_sha256={
                    layer:sha256(normalized(text).encode()).hexdigest() for layer,text in plots.items()})
    (folder/'checks.json').write_text(json.dumps(record,indent=2)+'\n')
    print('C01',record['front_paste'],'front apertures,',hits,'no routing or circuits')


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true',help='Refresh C01 only')
    cli.add_argument('--rfq',type=Path,help='New path outside the project for the supplier-only request')
    args=cli.parse_args()
    with TemporaryDirectory() as temp:
        work=Path(temp)
        # Use the project depth for library resolution. No global KiCad libraries needed.
        folder=work/'manufacturing'/'C01'
        folder.mkdir(parents=True)
        for lib in ('PA.pretty','DFM4.pretty','CTRL.pretty','R4Q'):
            (work/lib).symlink_to(ROOT/lib,target_is_directory=True)
        derive(folder)
        audit(folder,work)
        for path in folder.iterdir():
            if path.suffix=='.kicad_prl':
                continue
            dest=DEST/path.name
            if args.write:
                DEST.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(path,dest)
            else:
                require(dest.read_bytes()==path.read_bytes(),'Unexpected change '+dest.name)
        if args.rfq:
            package(args.rfq.resolve(),folder,work/'CAM')


def package(output,folder,cam):
    require(output.suffix=='.zip' and not output.is_relative_to(ROOT) and not output.exists(),'New ZIP outside R4 required')
    files={'LICENSE.txt':(ROOT/'LICENSE').read_bytes()}
    for name in ('REQUEST.txt','response.csv','pricing.csv','inspection.csv'):
        files[name]=(MFG/'supplier'/name).read_bytes()
    command('pcb','export','svg','--layers','F.Cu,F.Silkscreen,Edge.Cuts','--page-size-mode','2',
            '--mode-single','--exclude-drawing-sheet','-o',folder/'front.svg',folder/(BASE+'.kicad_pcb'))
    art=b64encode((folder/'front.svg').read_bytes())
    files['drawing.html']=(MFG/'supplier/drawing.html.in').read_bytes().replace(b'%%ART%%',art)
    for name in ('BOM.csv','CPL.csv','drills.csv','mask-limit.csv','selective-fill.csv','checks.json','drc.json'):
        files['C01/'+name]=(folder/name).read_bytes()
    for p in cam.iterdir():
        require(p.name.startswith(BASE) and p.suffix in ('.gbr','.gbrjob','.drl'),'Unexpected CAM object')
        files['C01/CAM/'+p.name]=p.read_bytes()
    job=json.loads(next(cam.glob('*.gbrjob')).read_text())['GeneralSpecs']
    require(job['Size']=={'X':80.1,'Y':80.1} and job['BoardThickness']==2 and job['LayerNumber']==4
            and job['Finish']=='ENIG' and job['ProjectId']['Name']==BASE,'Unexpected construction')
    require(len([n for n in files if n.endswith('.gbr')])==11 and
            len([n for n in files if n.endswith('.drl')])==2,'Incomplete layer set')
    archive_request(files,output)
    print('C01 quote request only',len(files),'files',output.name)


def archive_request(files,output):
    require(output.suffix=='.zip' and not output.is_relative_to(ROOT) and not output.exists(),'New ZIP outside R4 required')
    files['SHA256SUMS.txt']=''.join(f'{sha256(v).hexdigest()}  {n}\n' for n,v in sorted(files.items())).encode()
    with ZipFile(output,'x') as archive:
        for name,value in sorted(files.items()):
            info=ZipInfo(name,(2026,12,17,0,0,0))
            info.external_attr=0o100644<<16
            archive.writestr(info,value,compress_type=ZIP_DEFLATED)


if __name__=='__main__':
    main()
