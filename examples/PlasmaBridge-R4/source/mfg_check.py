"""Audit R4M, compare all inherited nets and routes, and check two independent assembly populations."""
from collections import Counter
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import pcbnew as k
from parts import require,rows,save,index,DNP
import guard_check as g
from fit_review import KEEP,NAME as FIT,command,convert_positions,plot,PASTE,flashes,check_paste,pt
import damped_check as d
from sense_check import getnet
import protect_check as previous
import mfg_board as m
from mfg_board import PCB,SCH,DEST,OUT,parent


def layout(b):
    old=k.LoadBoard(str(parent.PCB))
    require(Counter(g.track(t) for t in b.GetTracks())==Counter(g.track(t) for t in old.GetTracks()),'Route or via drift')
    def zone(x):
        return sorted((z.GetNetname(),z.GetLayerSet().FmtHex(),z.Outline().Format()) for z in x.Zones())
    require(zone(b)==zone(old),'Zone outlines')
    def item(f):
        return (f.GetFPIDAsString(),pt(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer(),f.GetValue(),
              tuple(f.GetFieldText(t) if f.HasField(t) else '' for t in ('MPN','Manufacturer','LCSC')),
              sorted((p.GetNumber(),p.GetNetname(),pt(p.GetPosition()),pt(p.GetSize()),p.GetShape(),
                      p.GetLayerSet().FmtHex(),pt(p.GetDrillSize()),p.GetOrientationDegrees()) for p in f.Pads()))
    before,after=[{f.GetReference():f for f in x.GetFootprints()} for x in (old,b)]
    require(len(after)==len(b.GetFootprints())==406 and after.keys()==before.keys()|m.LOCAL.keys(),'Physical scope')
    for r,f in before.items():
        require(item(f)==item(after[r]),'Footprint or field drift '+r)
    for variant in ('','RFQ-HOLD'):
        require({r for r,f in after.items() if f.GetDNPForVariant(variant)}==DNP,'Inhibit changed')
    fids={'FID'+str(i) for i in range(1,6)}
    require({r for r,f in after.items() if not f.GetDNPForVariant(FIT)}==KEEP|fids,'FIT population')
    for ref,pos in m.PINS.items():
        pad=next(p for p in after[ref].Pads() if p.GetNumber()=='1')
        require(k.ToMM(pad.GetPosition())==pos,'Pin-one label '+ref)
    for ref in fids:
        f=after[ref]
        pad,=f.Pads()
        require(not pad.GetNetname() and k.ToMM(pad.GetSize())==(1.,1.) and
                k.ToMM(pad.GetSolderMaskExpansion(k.F_Mask))==1 and not pad.IsOnLayer(k.F_Paste),'Fiducial '+ref)
        if ref in m.LOCAL:
            require(k.ToMM(pad.GetPosition())==m.LOCAL[ref],'Local mark')
    # Keep the serial area on one side of the domain boundary, clear of vias and footprints.
    left,top,right,bottom=m.BOX
    require(left>=52 and right-left>=10 and bottom-top>=30,'Identity area')
    def outside(bb):
        return (k.ToMM(bb.GetRight())<left-.5 or k.ToMM(bb.GetLeft())>right+.5 or
                k.ToMM(bb.GetBottom())<top-.5 or k.ToMM(bb.GetTop())>bottom+.5)
    require(all(outside(t.GetBoundingBox()) for t in b.GetTracks() if isinstance(t,k.PCB_VIA)) and
            all(outside(f.GetBoundingBox(False,False)) for f in after.values()),'Serial area obstructed')
    require(PCB.with_suffix('.kicad_dru').read_bytes()==parent.PCB.with_suffix('.kicad_dru').read_bytes(),'Rule drift')
    return dict(footprints=len(after),inherited=len(before),local_targets=len(m.LOCAL),changed_segments=0,
                changed_nets=0,changed_zone_outlines=0)


def digest(fl):
    return sha256(json.dumps(sorted(fl.elements()),separators=(',',':')).encode()).hexdigest()


def stencil(work,out,*,PCB=PCB,SCH=SCH,total=913):
    board=k.LoadBoard(str(PCB))
    command('sch','export','bom','--fields','Reference,Value,MPN,LCSC,Footprint,DNP',
            '--exclude-dnp','--variant',FIT,'-o',work/'fitbom.csv',SCH)
    command('pcb','export','pos','--format','csv','--units','mm','--use-drill-file-origin','--exclude-dnp',
            '--variant',FIT,'-o',work/'fitpos.csv',PCB)
    convert_positions(work/'fitpos.csv',work/'positionsfit.csv')
    fit=index(rows(work/'fitbom.csv'))
    pos=index(rows(work/'positionsfit.csv'),'Designator')
    purchase={r:v for v in rows(out/(PCB.parent.name+'-partfinder-HOLD.csv')) for r in v['Reference'].split(',')}
    require(fit.keys()==pos.keys()==KEEP,'FIT BOM or position leakage')
    original=plot(PCB,work/'fit-native',PASTE)
    full=flashes(original['F.Paste'])
    require(full.total()==total and not flashes(original['B.Paste']),'Review full stencil')
    expected=Counter()
    selected=[]
    for f in board.GetFootprints():
        ref=f.GetReference()
        if ref in KEEP:
            x,y=k.ToMM(f.GetPosition())
            require(fit[ref]['MPN']==purchase[ref]['MPN'] and fit[ref]['LCSC']==purchase[ref]['LCSC Part #'] and
                fit[ref]['Footprint']==f.GetFPIDAsString() and not fit[ref]['DNP'],'Fit part '+ref)
            require(abs(x-float(pos[ref]['Mid X']))<1e-6 and abs(370-y-float(pos[ref]['Mid Y']))<1e-6 and
                    float(pos[ref]['Rotation'])%360==f.GetOrientationDegrees()%360 and pos[ref]['Layer']=='T','Fit placement')
            selected.append(dict(ref=ref,mpn=fit[ref]['MPN'],x_mm=x,y_top_mm=y,
                             angle=f.GetOrientationDegrees(),scope='Unpowered fit only',status='HOLD'))
        for pad in f.Pads():
            if not pad.IsOnLayer(k.F_Paste):
                continue
            if ref in KEEP:
                expected[ref,pt(pad.GetPosition())]+=1
            else:
                layers=pad.GetLayerSet()
                layers.RemoveLayer(k.F_Paste)
                pad.SetLayerSet(layers)
    scratch=work/PCB.name
    k.SaveBoard(str(scratch),board)
    subset=plot(scratch,work/'fit-limited',PASTE)
    limited=flashes(subset['F.Paste'])
    counts=check_paste(full,limited,expected)
    require(not flashes(subset['B.Paste']) and limited.total()==126,'Unexpected FIT apertures')
    save(out/'fit-only.csv',sorted([{**v,'front_apertures':counts[v['ref']]} for v in selected],key=lambda r:r['ref']))
    return dict(native=full.total(),native_decision='REJECT FOR FIT',retained=limited.total(),removed=(full-limited).total(),
                full_hash=digest(full),fit_hash=digest(limited),rear=0,status='HOLD')


def run(work,out):
    b=k.LoadBoard(str(PCB))
    net=getnet(work,SCH)
    require(net==getnet(work,parent.SCH) and len(net)==1066,'Netlist differs')
    previous.contract(getnet(work,d.SCH),net)
    files=[PCB,SCH,PCB.with_suffix('.kicad_dru'),PCB.with_suffix('.kicad_pro'),DEST/'.backplane.json',
           DEST/'fp-lib-table',DEST/'sym-lib-table',*(DEST/'Bank.pretty').glob('*'),*(DEST/'models').glob('*')]
    result=dict(status='HOLD',sha256={str(p.relative_to(DEST)):sha256(p.read_bytes()).hexdigest() for p in sorted(files)},
                layout=layout(b))
    pop,result['population']=d.ledger(work,out,m)
    require(rows(out/'R4M-partfinder-HOLD.csv')==rows(parent.OUT/'R4P-partfinder-HOLD.csv'),'Parts changed')
    require(rows(out/'R4M-placement-review.csv')==[{**r,'status':r['status'].replace('R4P','R4M')}
                 for r in rows(parent.OUT/'R4P-placement-review.csv')],'SMT drift')
    (out/'change-list.csv').unlink()  # The cumulative parts list in R4P still applies.
    result['fit_paste']=stencil(work,out)
    command('pcb','export','ipcd356','-o',work/'audit.ipc',PCB)
    result['ipc']=g.ipc(b,(work/'audit.ipc').read_text(),out)
    result['cam']=g.cam_review.audit(str(PCB),work,out,pop)
    g.inspection(b,out)
    parent_result=json.loads((parent.OUT/'summary.json').read_text())
    for key in ('holes','windings','front_mask','cutouts','job_extents_mm'):
        require(result['cam'][key]==parent_result['cam'][key],'CAM change '+key)
    for name in ('mask-limit','selective-fill','profile','inhibit-inspection','drills','bare-board-access'):
        require(rows(out/(name+'.csv'))==rows(parent.OUT/(name+'.csv')),'Changes in '+name)
    print(result['layout'],result['ipc'],result['fit_paste'],flush=True)
    g.native(work,out,PCB,SCH)
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    with TemporaryDirectory() as folder:
        work=Path(folder)
        out=work/'review'
        out.mkdir()
        run(work,out)
        if cli.parse_args().write:
            OUT.mkdir(exist_ok=True)
            for item in out.iterdir():
                shutil.copyfile(item,OUT/item.name)
        else:
            g.verify(out,OUT)
