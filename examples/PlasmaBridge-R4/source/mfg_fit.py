"""Unrouted R4M footprint witness. Native FIT paste at the full-size coordinates."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import pcbnew as k
from parts import require,rows,save
from witness import strip_nets,check_isolation,pad_signature
from guard_board import fresh,uid
from fit_review import command,KEEP,flashes
from cam_review import outlines,artwork,mask_review,drills
from mfg_board import PCB,DEST,OUT
from mfg_check import digest
from inspect_r4 import check_report

HERE=DEST/'fit'
BASE='R4M-Fit-Only-HOLD'
ITEMS=KEEP|{f'H{i}' for i in range(1,9)}|{f'FID{i}' for i in range(1,6)}


def project(folder):
    source=k.LoadBoard(str(PCB))
    text=PCB.read_text()
    prefix=text[:text.index('\n\t(variants\n')]
    prefix=re.sub(r'\(title "[^"]+"\)',f'(title "{DEST.name} isolated footprint witness only - HOLD")',prefix)
    chunks=[]
    for obj in re.findall(r'\n\t\(footprint ".*?\n\t\)',text,re.S):
        ref=re.search(r'\(property "Reference" "([^"]+)"',obj)[1]
        if ref not in ITEMS:
            continue
        obj=re.sub(r'\n\t\t\(variant\n.*?\n\t\t\)','',obj,flags=re.S)
        obj=re.sub(r'\n\t\t\((?:path|sheetname|sheetfile) [^\n]+','',obj)
        obj=strip_nets(ref,obj).replace('C495642','C495548')
        obj=obj.replace('$'+'{KIPRJMOD}/','$'+'{KIPRJMOD}/../')
        chunks.append(fresh(re.sub(r'[ \t]+\n','\n',obj),'fit.'+ref))
    require(len(chunks)==len(ITEMS),'Witness count')
    shapes=list(source.GetDrawings())+[g for f in source.GetFootprints() for g in f.GraphicalItems()]
    segments=[]
    for line in shapes:
        if line.GetLayer()!=k.Edge_Cuts:
            continue
        a,b=k.ToMM(line.GetStart()),k.ToMM(line.GetEnd())
        segments.append((*a,*b,k.ToMM(line.GetWidth())))
    for x,y,u,v,w in sorted(segments):
        chunks.append(f'(gr_line(start {x} {y})(end {u} {v})(stroke(width {w})(type default))(layer "Edge.Cuts")(uuid "{uid(("fit",x,y,u,v))}"))')
    for label,x,y,h in [
            (DEST.name+'    /    ISOLATED FIT ONLY',117,45,4),
            ('NO POWER    /    NO USB    /    HOLD',117,59,2.6),
            ('10 PLACEMENTS    +    5 TARGETS    /    NO CONVERTER',197,340,2.2),
            ('J3',4,50,1),('J8',19,21,1),('U4',24,35,1),('SW1',6,65,1),('SW2',32,25,1),
            ('SW3',31,67,1),('J118',178,227,1.2),('J120',215,150,1.2),('J121',161,182,1.2),('J122',129,153,1.2)]:
        chunks.append(f'(gr_text "{label}"(at {x} {y})(layer "F.SilkS")(uuid "{uid("fit"+label)}")(effects(font(size {h} {h})(thickness {h*.16}))))')
    path=folder/(BASE+'.kicad_pcb')
    path.write_text(prefix+'\n'.join(chunks)+'\n(embedded_fonts no))\n')
    cfg=json.loads(PCB.with_suffix('.kicad_pro').read_text())
    cfg['meta']['filename']=BASE+'.kicad_pro'
    cfg['sheets']=[]
    cfg['schematic']['top_level_sheets']=[]
    ns=cfg['net_settings']
    logic,=[n for n in ns['classes'] if n['name']=='Logic']
    ns.update(netclass_patterns=[],classes=[dict(logic,name='Default',priority=-1)])
    path.with_suffix('.kicad_pro').write_text(json.dumps(cfg,indent=2)+'\n')
    (folder/'fp-lib-table').write_text((DEST/'fp-lib-table').read_text().replace('$'+'{KIPRJMOD}/','$'+'{KIPRJMOD}/../'))
    return path,source


def audit(folder,work):
    path,source=project(folder)
    b=k.LoadBoard(str(path))
    check_isolation(b)
    require(b.GetCopperLayerCount()==4 and b.GetDesignSettings().GetBoardThickness()==2000000,'Stack')
    fps={f.GetReference():f for f in b.GetFootprints()}
    require(fps.keys()==ITEMS,'Witness parts')
    for r,f in fps.items():
        orig=source.FindFootprintByReference(r)
        require(f.GetPosition()==orig.GetPosition() and f.GetOrientationDegrees()==orig.GetOrientationDegrees()
                and pad_signature(f)==pad_signature(orig),'Footprint change '+r)
        if r in KEEP:
            require(f.GetFieldText('LCSC')==orig.GetFieldValueForVariant('FIT-HOLD','LCSC'),'Listing '+r)
    result=subprocess.run(['kicad-cli','pcb','drc','--severity-all','--format','json','--exit-code-violations',
                    '-o',folder/'drc.json',path],check=False)
    report=json.loads((folder/'drc.json').read_text())
    if result.returncode:
        print(str(report.get('violations',[]))[:1700])
        result.check_returncode()
    check_report(report,path.name)
    report.pop('date',None)
    (folder/'drc.json').write_text(json.dumps(report,indent=2)+'\n')
    mask_review(b,folder)
    command('pcb','export','pos','--format','csv','--units','mm','--use-drill-file-origin',
            '--exclude-dnp','-o',work/'positions.csv',path)
    positions=rows(work/'positions.csv')
    require(len(positions)==10 and {row['Ref'] for row in positions}==KEEP,'Unexpected positions')
    for row in positions:
        orig=source.FindFootprintByReference(row['Ref'])
        x,y=k.ToMM(orig.GetPosition())
        require(row['Side']=='top' and abs(float(row['PosX'])-x)<1e-6 and abs(float(row['PosY'])-370+y)<1e-6 and
                float(row['Rot'])%360==orig.GetOrientationDegrees()%360,'Origin mismatch')
    gb=work/'gb'
    gb.mkdir()
    command('pcb','export','gerbers','--no-protel-ext','--layers','F.Paste,B.Paste,Edge.Cuts','-o',str(gb)+'/',path)
    def read(key):
        return next(gb.glob('*-'+key+'.gbr')).read_text()
    paste=flashes(read('F_Paste'))
    expected=json.loads((OUT/'summary.json').read_text())['fit_paste']
    require(paste.total()==126 and digest(paste)==expected['fit_hash'] and not flashes(read('B_Paste')),'Stencil mismatch')
    require(outlines(artwork(read('Edge_Cuts'))[2],folder)==15 and
            rows(folder/'profile.csv')==rows(OUT/'profile.csv'),'Profile drift')
    command('pcb','export','drill','--excellon-separate-th','--drill-origin','absolute','-o',str(work)+'/',path)
    for tag,n in [('PTH',17),('NPTH',2)]:
        hit=drills(next(work.glob('*-'+tag+'.drl')).read_text())
        require(hit.total()==n,'Hole count '+tag)
        if tag=='PTH':
            fill={(float(i['x_mm']),float(i['y_mm'])) for i in rows(OUT/'selective-fill.csv')}
            require({(x/1000,y/1000) for _,d,x,y in hit if d==300}==fill,'U4 drill coordinate drift')
    info=dict(status='ISOLATED WITNESS ONLY - HOLD',sha256=sha256(path.read_bytes()).hexdigest(),
        placement_count=len(positions),matching_apertures=paste.total(),fit_hash=digest(paste),tracks=0,zones=0,
        board_mm=[390,370],cutouts=15,mounting_holes=8,local_fiducials=2,global_fiducials=3)
    (folder/'summary.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    cli.add_argument('--r4q',action='store_true')
    args=cli.parse_args()
    if args.r4q:
        from r4q_board import PCB,DEST,OUT
        HERE=DEST/'fit'
        BASE='R4Q-Fit-Only-HOLD'
    with TemporaryDirectory(dir=DEST) as temp, TemporaryDirectory() as d:
        folder=Path(temp)
        audit(folder,Path(d))
        for p in folder.iterdir():
            if p.suffix=='.kicad_prl':
                continue
            if args.write:
                HERE.mkdir(exist_ok=True)
                shutil.copyfile(p,HERE/p.name)
            else:
                require((HERE/p.name).read_bytes()==p.read_bytes(),'Stale witness '+p.name)
