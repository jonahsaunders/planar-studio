"""R4Q board, native exports and Backplane/KiStack review. All runs remain held."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import pcbnew as k
import guard_check as g
import damped_check as d
import r4q_board as q
from r4q_board import OUT,PCB,SCH,DEST,BLEEDS,DIODES,prior
from fit_review import KEEP,NAME as FIT,command
from parts import require,rows,DNP,ROOT
from sense_check import getnet
from mfg_check import stencil


def check_layout(b):
    a=k.LoadBoard(str(prior.PCB))
    src,dst=[{f.GetReference():f for f in x.GetFootprints()} for x in (a,b)]
    require(len(dst)==len(b.GetFootprints())==410 and dst.keys()==src.keys()|BLEEDS.keys(),'Footprint set')
    def geometry(f):
        return (f.GetFPIDAsString(),f.GetOrientationDegrees(),f.GetLayer(),f.GetValue(),
                tuple(f.GetFieldText(x) if f.HasField(x) else '' for x in ('MPN','Manufacturer','LCSC')),
                sorted((p.GetNumber(),k.ToMM(p.GetPosition()-f.GetPosition()),k.ToMM(p.GetSize()),
                        p.GetLayerSet().FmtHex(),p.GetShape(),k.ToMM(p.GetDrillSize()),p.GetOrientationDegrees())
                       for p in f.Pads()))
    def pads(f):
        return sorted((p.GetNumber(),p.GetNetname()) for p in f.Pads())
    for ref,f in dst.items():
        old=src['R41' if ref in BLEEDS else ref]
        require(geometry(old)==geometry(f),'Component drift '+ref)
        expected=[('1','/LOAD_P'),('2','/SEC_GND')] if ref in BLEEDS else pads(old)
        require(pads(f)==expected,'Pads '+ref)
        require(k.ToMM(f.GetPosition())=={**BLEEDS,**DIODES}.get(ref,k.ToMM(old.GetPosition())),'Move '+ref)
    for variant in ('','RFQ-HOLD'):
        require({r for r,f in dst.items() if f.GetDNPForVariant(variant)}==DNP,'Inhibits')
    require({r for r,f in dst.items() if not f.GetDNPForVariant(FIT)}==
            KEEP|{'FID'+str(n) for n in range(1,6)},'Fit population')
    before,after=[Counter(g.track(t) for t in x.GetTracks()) for x in (a,b)]
    for net,layer,coords,w,h in set(before-after)|set(after-before):
        require(net in ('/LOAD_P','/SEC_GND') and layer=='F' and w in (.8,2.6) and not h and
                all(341<=x<=369 and 102<=y<=132 for x,y in zip(coords[::2],coords[1::2])),
                'Unexpected copper '+str((net,layer,coords)))
    def zones(x):
        return sorted((z.GetNetname(),z.GetLayerSet().FmtHex(),z.Outline().Format()) for z in x.Zones())
    require(zones(a)==zones(b) and PCB.with_suffix('.kicad_dru').read_bytes()==prior.PCB.with_suffix('.kicad_dru').read_bytes(),
            'Zone or clearance change')
    return dict(footprints=len(dst),added=sorted(BLEEDS),relocated=sorted(DIODES),
                removed_tracks=(before-after).total(),added_tracks=(after-before).total(),
                unchanged_existing_pins=1068)


def check(work,out):
    b=k.LoadBoard(str(PCB))
    cfg=json.loads((DEST/'.backplane.json').read_text())
    require(cfg==dict(pcb=PCB.name,schematic=SCH.name,project=q.NAME+'.kicad_pro',
                      drc='review/drc.json',erc='review/erc.json'),'Backplane project')
    old,nets=[getnet(work,s) for s in (prior.SCH,SCH)]
    expected=dict(old)
    for ref in BLEEDS:
        expected[ref,'1']='/LOAD_P'
        expected[ref,'2']='/SEC_GND'
    require(nets==expected and len(nets)==1074 and nets['J123','1']=='/OUT_P' and
            nets['J124','1']==nets['J5','1']=='/LOAD_P','Schematic mismatch')
    files=[PCB,SCH,PCB.with_suffix('.kicad_pro'),PCB.with_suffix('.kicad_dru'),DEST/'.backplane.json',
           DEST/'fp-lib-table',DEST/'sym-lib-table',*(DEST/'Bank.pretty').glob('*'),*(DEST/'models').glob('*')]
    result=dict(status='ENGINEERING HOLD',layout=check_layout(b),
            converter_sha256=sha256((ROOT/'source/kistack/convert_position.py').read_bytes()).hexdigest(),
            sha256={str(p.relative_to(DEST)):sha256(p.read_bytes()).hexdigest() for p in sorted(files)})
    pop,result['population']=d.ledger(work,out,q,relocated=prior.MOVED,bleeds=BLEEDS)
    require(result['population']['nodes']==len(nets),'Coverage')
    print(result['population'],flush=True)
    command('pcb','export','ipcd356','-o',work/'audit.ipc',PCB)
    result['ipc']=g.ipc(b,(work/'audit.ipc').read_text(),out)
    result['cam']=g.cam_review.audit(str(PCB),work,out,pop)
    result['fit_paste']=stencil(work,out,PCB=PCB,SCH=SCH,total=919)
    g.inspection(b,out)
    baseline=json.loads((prior.OUT/'summary.json').read_text())
    for key in ('cutouts','windings','front_mask','job_extents_mm'):
        require(result['cam'][key]==baseline['cam'][key],'Unexpected CAM change '+key)
    for filename in ('inhibit-inspection.csv','selective-fill.csv','profile.csv'):
        require(rows(out/filename)==rows(prior.OUT/filename),'Change to '+filename)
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
        check(work,out)
        if args.write:
            OUT.mkdir(exist_ok=True)
            for item in out.iterdir():
                shutil.copyfile(item,OUT/item.name)
        else:
            g.verify(out,OUT)
