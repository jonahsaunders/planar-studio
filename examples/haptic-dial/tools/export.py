"""KiStack export sequence. Recheck both boards before generating order files."""
from pathlib import Path
import csv,json,os,subprocess,sys,shutil,zipfile
from convert_position import convert_positions
from parts import boards
tmp=Path('build')
tmp.mkdir(exist_ok=True)
review=Path('review')
review.mkdir(exist_ok=True)
order=Path('order')
order.mkdir(exist_ok=True)
if Path('/usr/share/kicad/template/fp-lib-table').exists():
    # Don't alter the user's global library configuration.
    config=tmp/'config'/'10.0'
    config.mkdir(exist_ok=True,parents=True)
    for lib in ('fp-lib-table','sym-lib-table'):
        shutil.copyfile('/usr/share/kicad/template/'+lib,config/lib)
    os.environ.update(KICAD_CONFIG_HOME=str(config.parent.resolve()),
        KICAD10_FOOTPRINT_DIR='/usr/share/kicad/footprints',KICAD10_SYMBOL_DIR='/usr/share/kicad/symbols')
def run(command,*args):
    subprocess.run(['kicad-cli',*command.split(),*args],check=True)
def validate(proj):
    for name,cmd in [('erc','sch erc'),('drc','pcb drc --schematic-parity --refill-zones')]:
        ext='sch' if name=='erc' else 'pcb'
        run(cmd,'--format','json','--exit-code-violations','-o',review/f'{proj}-{name}.json',f'{proj.lower()}/{proj}.kicad_{ext}')
def make(proj):
    pcb=f'{proj.lower()}/{proj}.kicad_pcb'
    sch=f'{proj.lower()}/{proj}.kicad_sch'
    files=tmp/(proj+'-plots')
    files.mkdir(exist_ok=True)
    for f in files.iterdir():f.unlink()
    layers='F.Cu,'+('In1.Cu,In2.Cu,In3.Cu,In4.Cu,' if proj=='Stator' else '')+'B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts'
    # The assembled board uses one lower-left datum for layers, drills and CPL.
    g_origin=['--use-drill-file-origin']
    d_origin=['--drill-origin','plot']
    run('pcb export gerbers --subtract-soldermask --precision 6',*g_origin,'--layers',layers,'-o',str(files)+'/',pcb)
    run('pcb export drill --excellon-separate-th --format excellon --excellon-units mm --excellon-zeros-format decimal',*d_origin,'-o',str(files)+'/',pcb)
    plots=[f for f in sorted(files.iterdir()) if f.suffix!='.gbrjob']
    assert len(plots)==len(layers.split(','))+2 and sum(f.suffix=='.drl' for f in plots)==2
    with zipfile.ZipFile(order/(proj+'-Gerbers.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for f in plots:
            t=f.read_text().strip()
            assert t.endswith('M30') if f.suffix=='.drl' else t.endswith('M02*')
            z.write(f,f.name)
    run('sch export pdf','-o',review/(proj+'.pdf'),sch)
    render_pcb=pcb
    if proj=='Stator':
        # Only remove MECH1 from the temporary preview. Plot the original file.
        src=Path(pcb).read_text()
        start=src.index('	(footprint "Dial:Assembly"')
        end=src.index('	(footprint ',start+1)
        render_pcb=tmp/'BareStator.kicad_pcb'
        render_pcb.write_text((src[:start]+src[end:]).replace('/Packages.3dshapes/', '/../stator/Packages.3dshapes/'))
    size='--width 2400 --height 2750' if proj=='Stator' else '--width 1100 --height 1000'
    run(f'pcb render --quality basic {size} --side top','-o',review/(proj+'.png'),render_pcb)
    if proj in boards:
        run('pcb export pos --format csv --units mm --side front --smd-only --use-drill-file-origin','-o',tmp/'raw.csv',pcb)
        convert_positions(tmp/'raw.csv',order/(proj+'-CPL.csv'))
        run('sch export bom --fields Reference,Value,Footprint,LCSC --labels Ref,Value,Footprint,LCSC','-o',tmp/'parts.csv',sch)
        placed=list(csv.DictReader((order/(proj+'-CPL.csv')).open()))
        refs={r['Designator'] for r in placed}
        assert refs=={r for r,p in boards[proj].items() if p[3]} and len(placed)==len(refs),(refs,proj)
        for r in placed:
            x,y=float(r['Mid X']),float(r['Mid Y'])
            assert 0<x<(40 if proj=="Encoder" else 96) and 0<y<(40 if proj=="Encoder" else 115) and r['Layer']=='T'
            if proj=='Encoder' and r['Designator']=='U1':assert (x,y)==(20,20)
        with (order/(proj+'-BOM.csv')).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
            for row in csv.DictReader((tmp/'parts.csv').open()):
                if not boards[proj][row['Ref']][3]:continue
                refs.remove(row['Ref'])
                assert row['LCSC']==boards[proj][row['Ref']][3]
                w.writerow([row['Value'],row['Ref'],row['Footprint'].split(':')[1],row['LCSC']])
        assert not refs
if __name__=='__main__':
    run('version')
    for p in boards:validate(p)
    for p in boards:make(p)
