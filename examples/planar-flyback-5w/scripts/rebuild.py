"""A11 standalone build, using KiCad 10 Python and kicad-cli on PATH.
Default validates the existing native files and refreshes exports.
Use --generate in a copy to reconstruct the native design from the sources.
"""
import argparse, hashlib, json, os, re, subprocess, sys, zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
os.chdir(R)
if not __debug__: raise RuntimeError('Verification requires Python assertions enabled')
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--generate',action='store_true')
p.add_argument('--render',action='store_true')
args=p.parse_args()
os.environ.update(PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',KICAD_CONFIG_HOME=str(R/'.kicad-config'))
for d in ['.kicad-config','evidence/audit','evidence/layers','manufacturing/gerbers']:Path(d).mkdir(parents=True,exist_ok=True)
board='kicad/PS-FLYBACK-5W.kicad_pcb'
sch=board[:-3]+'sch'
layers='F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts'
def run(*args):
    print('>',*args[1:],flush=True)
    subprocess.run(args,check=True)
def kc(*a):run('kicad-cli',*a)
def py(name,*a):run(sys.executable,'scripts/'+name+'.py',*a)
kc('version')
if args.generate:
    py('generate-schematic')
    py('generate-board')
kc('sch','erc','--exit-code-violations','-o','evidence/erc.rpt',sch)
kc('pcb','drc','--exit-code-violations','--schematic-parity','--refill-zones','--format','json','-o','evidence/board-drc.json',board)
py('verify-all-drc')
kc('sch','export','netlist','--format','kicadxml','-o','evidence/schematic-netlist.xml',sch)
f=Path('evidence/schematic-netlist.xml')
f.write_text(re.sub(r'<source>.*?</source>',f'<source>{sch}</source>',f.read_text(encoding='utf8')),encoding='utf8',newline='\n')
kc('sch','export','pdf','-o','evidence/schematic.pdf',sch)
kc('sch','export','svg','-o','evidence/',sch)
for name in ('verify-project','verify-silkscreen','verify-clearance-rules','test-clearance-rules','verify-winding-clearance','test-winding-clearance','verify-winding-integrity','test-winding-integrity','verify-default-stack','verify-clip-copper','verify-3d-models','calculate','cycle-model','audit-snubber'):
    py(name)
kc('pcb','export','svg','--mode-multi','--page-size-mode','2','--layers',layers,'--common-layers','Edge.Cuts','--check-zones','-o','evidence/layers/',board)
kc('pcb','export','svg','--mode-single','--page-size-mode','2','--layers','F.Silkscreen,F.Fab,Edge.Cuts','-o','manufacturing/assembly-top.svg',board)
g='manufacturing/gerbers/'
kc('pcb','export','gerbers','--layers',layers,'--use-drill-file-origin','--subtract-soldermask','--check-zones','-o',g,board)
kc('pcb','export','drill','--format','excellon','--drill-origin','plot','--excellon-separate-th','--generate-map','--map-format','svg','--generate-report','-o',g,board)
kc('pcb','export','pos','--format','csv','--units','mm','--side','front','--use-drill-file-origin','-o','manufacturing/KiCad-positions.csv',board)
py('manufacturing-data')
py('verify-winding-integrity','--gerbers',g)
py('verify-placement')
py('verify-feedback')
py('verify-a11')
py('check-led-gerbers')
if args.render:py('render-3d')
manifest=Path('evidence/audit/3d-render-provenance.json')
if manifest.exists():
    data=json.loads(manifest.read_text())
    for items in (data['source_SHA256'],data['output_SHA256']):
        for file,digest in items.items():
            if not Path(file).is_file() or hashlib.sha256(Path(file).read_bytes()).hexdigest()!=digest:
                raise ValueError('Assembly or image evidence is stale. Rebuild with --render.')
assert Path(json.loads(Path('.backplane.json').read_text())['mech']).is_file()
with zipfile.ZipFile('manufacturing/GERBERS-REVIEW-ONLY.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(Path(g).iterdir()):
        if f.is_file() and f.suffix not in ['.svg','.rpt','.txt']:z.write(f,f.name)
Path('evidence/audit/regression-summary.json').write_text(json.dumps(dict(
    status='PASS',suites={'test-clearance-rules':4,'test-winding-clearance':5,'test-winding-integrity':5},
    board_sha256=hashlib.sha256(Path(board).read_bytes()).hexdigest()),indent=2)+'\n')
print('A11 standalone checks complete. Review only.')
