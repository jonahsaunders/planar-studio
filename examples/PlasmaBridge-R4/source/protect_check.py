"""Check copper and netlist deltas, two variants, IPC, native CAD and temporary CAM."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import pcbnew as k
from parts import require,rows
import guard_check as g
import sense_check as s
import damped_check as d
import protect_board as p
from protect_board import DEST,OUT,PCB,SCH
from inspect_r4 import BARRIERS


def contract(old,nets):
    expected=dict(old)
    expected['J123','1']=old['J5','1']
    expected['J5','1']=expected['J124','1']='/LOAD_P'
    for ref in ('D207','D208'):
        expected[ref,'1'],expected[ref,'2']='/LOAD_P','/SEC_GND'
    require(nets==expected,'Unexpected change '+str(list(expected.items()-nets.items())[:4]))
    require({key for key,n in nets.items() if n=='/LOAD_P'}=={(r,'1') for r in ('J124','J5','D207','D208')},
            'Output path bypass')
    require(all(nets[ref,'1']=='/OUT_P' for ref in ['J123','C36','R101','R108']) and
            nets['J6','1']=='/SEC_GND','Monitor placement')
    for ref,pins in BARRIERS.items():
        require(all(nets[ref,str(i)]=='/'+n for i,n in enumerate(pins.split(),1)),'Inhibit '+ref)


def run(work,out):
    board=k.LoadBoard(str(PCB))
    old=s.getnet(work,d.SCH)
    d.contract(s.getnet(work,s.SCH),old)
    nets=s.getnet(work,SCH)
    contract(old,nets)
    files=[PCB,SCH,PCB.with_suffix('.kicad_pro'),PCB.with_suffix('.kicad_dru'),
           DEST/'.backplane.json',DEST/'fp-lib-table',DEST/'sym-lib-table',*(DEST/'Bank.pretty').glob('*.kicad_mod')]
    summary=dict(status='ENGINEERING HOLD',sha256={str(f.relative_to(DEST)):sha256(f.read_bytes()).hexdigest()
           for f in sorted(files)},layout=d.layout(board,nets,out,p,d,PCB,True))
    r=board.FindFootprintByReference('R366')
    require(r.GetFieldText('MPN')==p.PRECISION and r.GetFieldText('Manufacturer')=='YAGEO'
            and not r.GetFieldText('LCSC'),'R366 mismatch')
    for ref in p.FILTERS:
        f=board.FindFootprintByReference(ref)
        require((f.GetValue(),f.GetFieldText('MPN'),f.GetFieldText('LCSC'))==p.SENSE,'Filter mismatch')
    for ref in p.DATA:
        f=board.FindFootprintByReference(ref)
        require({pad.GetNumber():pad.GetPinFunction() for pad in f.Pads()}=={'1':'K','2':'A'},'Diode polarity')
    pop,summary['population']=d.ledger(work,out,p)
    require(summary['population']['nodes']==len(nets)==1066,'Pin coverage')
    subprocess.run(['kicad-cli','pcb','export','ipcd356','-o',work/'audit.ipc',PCB],check=True)
    summary['ipc']=g.ipc(board,(work/'audit.ipc').read_text(),out)
    summary['cam']=g.cam_review.audit(str(PCB),work,out,pop)
    summary['fit_paste']=g.fit_stencil(work,PCB,913)
    g.inspection(board,out)
    previous=json.loads((d.OUT/'summary.json').read_text())['cam']
    for key in ('cutouts','windings','front_mask','job_extents_mm'):
        require(summary['cam'][key]==previous[key],'CAM changed '+key)
    for name in ('mask-limit','selective-fill','profile','inhibit-inspection'):
        require(rows(out/(name+'.csv'))==rows(d.OUT/(name+'.csv')),'Changed '+name)
    print(summary['population'],summary['ipc'],summary['layout'],flush=True)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    g.native(work,out,PCB,SCH)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory() as folder:
        work=Path(folder)
        out=work/'review'
        out.mkdir()
        run(work,out)
        if args.write:
            OUT.mkdir(exist_ok=True)
            for f in out.iterdir():
                shutil.copyfile(f,OUT/f.name)
        else:
            g.verify(out,OUT)
