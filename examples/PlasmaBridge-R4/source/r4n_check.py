"""Check KiStack exports, native KiCad reports, ECO scope and inhibited assembly."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import pcbnew as k
import r4n_board as n
from r4n_board import PCB,SCH,DEST,OUT,parent
import guard_check as g
import damped_check as d
from fit_review import KEEP,NAME as FIT,command
from parts import require,rows,save,DNP,ROOT
from sense_check import getnet


def layout(board):
    old=k.LoadBoard(str(parent.PCB))
    before,after=[{f.GetReference():f for f in b.GetFootprints()} for b in (old,board)]
    require(len(after)==len(board.GetFootprints())==407 and after.keys()==before.keys()|{'D209'},'Footprints')
    def signature(f):
        center=f.GetPosition()
        return (f.GetFPIDAsString(),f.GetOrientationDegrees(),f.GetLayer(),f.GetValue(),
                tuple(f.GetFieldText(key) if f.HasField(key) else '' for key in ('MPN','Manufacturer','LCSC')),
                sorted((p.GetNumber(),p.GetNetname(),k.ToMM(p.GetPosition()-center),k.ToMM(p.GetSize()),
                        p.GetLayerSet().FmtHex(),p.GetShape(),k.ToMM(p.GetDrillSize()),p.GetOrientationDegrees())
                       for p in f.Pads()))
    for ref,f in after.items():
        base=before['D206' if ref=='D209' else ref]
        require(signature(f)==signature(base),'Footprint drift '+ref)
        target=n.AT[ref][:2] if ref=='D209' else n.MOVED.get(ref,k.ToMM(base.GetPosition()))
        require(k.ToMM(f.GetPosition())==target,'Position drift '+ref)
    for variant in ('','RFQ-HOLD'):
        require({r for r,f in after.items() if f.GetDNPForVariant(variant)}==DNP,'Inhibit changed')
    fids={'FID'+str(i) for i in range(1,6)}
    require({r for r,f in after.items() if not f.GetDNPForVariant(FIT)}==KEEP|fids,'Fit-only leakage')
    old_routes,new_routes=[Counter(g.track(t) for t in b.GetTracks()) for b in (old,board)]
    removed=old_routes-new_routes
    added=new_routes-old_routes
    for net,layer,coords,width,drill in set(removed)|set(added):
        require(net in {'/OUT_P','/BANK_D','/BL_A1','/BL_A2','/BL_B1','/BL_B2'} and layer=='F'
                and all(300<=x<=346 and 189<=y<=227 for x,y in zip(coords[::2],coords[1::2])),
                'Unexpected copper '+str((net,layer,coords)))
    def zones(b):
        return sorted((z.GetNetname(),z.GetLayerSet().FmtHex(),z.Outline().Format()) for z in b.Zones())
    require(zones(old)==zones(board),'Zone outlines')
    require(PCB.with_suffix('.kicad_dru').read_bytes()==parent.PCB.with_suffix('.kicad_dru').read_bytes(),'Rule drift')
    return dict(footprints=len(after),added='D209',relocated=sorted(n.MOVED),tracks_removed=removed.total(),
                tracks_added=added.total(),changed_previous_nets=0)


def run(work,out):
    board=k.LoadBoard(str(PCB))
    old,new=[getnet(work,s) for s in (parent.SCH,SCH)]
    require(len(old)==1066 and new=={**old,('D209','1'):'/BANK_D',('D209','2'):'/OUT_P'},'Pin delta')
    require(new['J123','1']=='/OUT_P' and new['J124','1']=='/LOAD_P','Interrupted output')
    cfg=json.loads((DEST/'.backplane.json').read_text())
    require(cfg==dict(pcb=PCB.name,schematic=SCH.name,project=n.NAME+'.kicad_pro',
                      drc='review/drc.json',erc='review/erc.json'),'Backplane selection')
    files=[PCB,SCH,PCB.with_suffix('.kicad_pro'),PCB.with_suffix('.kicad_dru'),DEST/'.backplane.json',
           DEST/'fp-lib-table',DEST/'sym-lib-table',*(DEST/'Bank.pretty').glob('*'),*(DEST/'models').glob('*')]
    converter=ROOT/'source/kistack/convert_position.py'
    result=dict(status='ENGINEERING HOLD',layout=layout(board),
                converter_sha256=sha256(converter.read_bytes()).hexdigest(),
                sha256={str(f.relative_to(DEST)):sha256(f.read_bytes()).hexdigest() for f in sorted(files)})
    pop,result['population']=d.ledger(work,out,n,relocated=n.MOVED)
    require(result['population']['nodes']==len(new)==1068,'Export completeness')
    print(result['layout'],result['population'],flush=True)
    command('pcb','export','ipcd356','-o',work/'audit.ipc',PCB)
    result['ipc']=g.ipc(board,(work/'audit.ipc').read_text(),out)
    result['cam']=g.cam_review.audit(str(PCB),work,out,pop)
    result['fit_paste']=g.fit_stencil(work,PCB,913)
    g.inspection(board,out)
    baseline=json.loads((parent.OUT/'summary.json').read_text())
    for key in ('cutouts','windings','front_mask','job_extents_mm'):
        require(result['cam'][key]==baseline['cam'][key],'Unexpected CAM change '+key)
    for filename in ('inhibit-inspection.csv','selective-fill.csv','profile.csv'):
        require(rows(out/filename)==rows(parent.OUT/filename),'Change to '+filename)
    g.native(work,out,PCB,SCH)
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')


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
            for item in out.iterdir():
                shutil.copyfile(item,OUT/item.name)
        else:
            g.verify(out,OUT)
