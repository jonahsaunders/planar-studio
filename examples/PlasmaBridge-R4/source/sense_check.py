"""Verify R4S against its parent, the circuit model, KiCad variants and temporary plots."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
import pcbnew as k

import guard_check as g
import sense_board as design
from parts import DNP,rows,require,save
from inspect_r4 import BARRIERS

OUT=design.DEST/'review'
PCB=design.DEST/(design.NAME+'.kicad_pcb')
SCH=design.DEST/(design.NAME+'.kicad_sch')
EXTRA={p: (maker,code,'https://www.lcsc.com/product-detail/'+code+'.html',check)
       for (_,p,code),maker,check in [
           (design.ISO,'Yageo','Confirm 2.2 kΩ, 1%, 0603 and temperature coefficient'),
           (design.BIAS,'Yageo','Confirm 150 kΩ, 1%, 0603 and temperature coefficient')]}


def getnet(work,path):
    file=work/(path.stem+'.xml')
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',file,path],check=True)
    data=[((p.get('ref'),p.get('pin')),n.get('name')) for n in ET.parse(file).findall('nets/net') for p in n]
    require(len(dict(data))==len(data),'Duplicate pin')
    return dict(data)


def contract(old,nets):
    expected=dict(old)
    for ref,changes in design.PINS.items():
        for pin,net in changes.items():
            expected[ref,pin]='/'+net
    for ref,(_,_,_,pins) in design.ADD.items():
        for i,n in enumerate(pins,1):
            expected[ref,str(i)]='/'+n
    require(nets==expected,'Unexpected schematic change '+str(list(expected.items()-nets.items())[:4]))
    for r,ns in BARRIERS.items():
        require(all(nets[r,str(i)]=='/'+n for i,n in enumerate(ns.split(),1)),'Inhibit altered '+r)
    for i,ch in enumerate('AB'):
        raw='SENSE_'+ch
        pin='OV_'+ch
        def order(ref,*names):
            require([nets[ref,str(j+1)] for j in range(len(names))]==['/'+n for n in names],'Model mismatch '+ref)
        order('U'+str(101+i),'UNDER_'+ch,'SEC_GND','REF_'+ch,pin,'S_5V')
        order('D'+str(204+i),'SEC_GND','S_5V',raw)
        order('C'+str(101+i),raw,'SEC_GND')
        order('C'+str(211+i),pin,'SEC_GND')
        order('R'+str(152+i),raw,pin)
        order('R'+str(154+i),'S_5V',pin)
        chain=['OUT_P']+[ch+str(n) for n in range(1,6)]+[raw,'SEC_GND']
        for j,(start,end) in enumerate(zip(chain,chain[1:])):
            order('R'+str(101+7*i+j),start,end)
    # All guard checks still apply except for the comparator inputs explicitly checked above.
    return g.guard_logic.pin_contract(old)


def layout(board,nets,out):
    baseline=k.LoadBoard(str(g.PCB))
    before=Counter(g.track(t) for t in baseline.GetTracks())
    after=Counter(g.track(t) for t in board.GetTracks())
    removed,added=before-after,after-before
    require(removed.total()==12 and all(n in ('/SEC_GND','/SENSE_A','/SENSE_B') and
            264<=min(xy[::2])<=max(xy[::2])<=271 and 169<=min(xy[1::2])<=max(xy[1::2])<=217
            for n,l,xy,w,d in removed),'Unexpected removed copper '+str(list(removed)))
    expected=Counter()
    for n,xy in design.routing():
        via=len(xy)==2
        expected['/'+n,'via' if via else 'F',xy*2 if via else xy,.85 if via else .24,.4 if via else 0.]+=1
    require(added==expected and all(n==1 for n in after.values()),'Unexpected new copper')
    save(out/'routing.csv',[dict(change=mode,net=n,layer=l,x_mm=x,y_mm=y,end_x_mm=u,end_y_mm=v,
           width_mm=w,drill_mm=d) for mode,changes in [('remove',removed),('add',added)]
           for n,l,(x,y,u,v),w,d in sorted(changes.elements())])
    fps={f.GetReference():f for f in board.GetFootprints()}
    old={f.GetReference():f for f in baseline.GetFootprints()}
    require(len(fps)==len(board.GetFootprints())==396 and fps.keys()==old.keys()|design.ADD.keys(),'Footprint set')
    for ref,f in fps.items():
        original=old[design.ADD[ref][0] if ref in design.ADD else ref]
        xy=design.ADD[ref][1] if ref in design.ADD else design.MOVE.get(ref,k.ToMM(original.GetPosition()))
        require(k.ToMM(f.GetPosition())==xy and f.GetOrientationDegrees()==original.GetOrientationDegrees() and
                f.GetFPIDAsString()==original.GetFPIDAsString(),'Package drift '+ref)
        for p in f.Pads():
            if p.GetNumber():
                require(p.GetNetname()==nets.get((ref,p.GetNumber()),''),'Pad mismatch '+ref+p.GetNumber())
    require({r for r,f in fps.items() if f.IsDNP()}==DNP,'Inhibit set drift')
    require({r for r,f in fps.items() if not f.GetDNPForVariant('FIT-HOLD')}==g.KEEP|{'FID1','FID2','FID3'},
            'FIT-HOLD drift')
    def zones(b):
        return sorted((z.GetNetname(),z.GetLayerSet().FmtHex(),z.Outline().Format()) for z in b.Zones())
    require(zones(board)==zones(baseline),'Zone boundary changed')
    require(PCB.with_suffix('.kicad_dru').read_text()==design.rules(
        g.PCB.with_suffix('.kicad_dru').read_text().replace('R4G','R4S')),'Clearance comparisons drifted')
    return dict(footprints=len(fps),unchanged_positions=len(old)-len(design.MOVE),changed_pins=len(design.PINS),
                removed_items=removed.total(),added_segments=sum(i[1]!='via' for i in added),
                added_vias=sum(i[1]=='via' for i in added))


def checks(work,out):
    board=k.LoadBoard(str(PCB))
    nets=getnet(work,SCH)
    files=[PCB,SCH,PCB.with_suffix('.kicad_dru'),PCB.with_suffix('.kicad_pro'),design.DEST/'.backplane.json']
    summary=dict(status='ENGINEERING HOLD',input_sha256={p.name:sha256(p.read_bytes()).hexdigest() for p in files},
                 parent_guard_pins=contract(getnet(work,g.SCH),nets),layout=layout(board,nets,out))
    values={r:t[2] for r,t in design.ADD.items()}
    values.update({r:design.FILTER for r in design.MOVE})
    fields={r:dict(zip(('Value','MPN','LCSC'),data)) for r,data in values.items()}
    pop,summary['population']=g.ledger(work,out,PCB,SCH,design.ADD,design.MOVE,fields,EXTRA,'R4S')
    # Review-only mapping. Do not merge supplier suffixes or replace design identifiers.
    notes={
        'IPW65R019C7':'Quote Infineon OPN IPW65R019C7FKSA1, PG-TO247-3, tube cut quantity. Confirm marking and traceability. Keep C537484 separate.',
        'ES1J':'MDD only. C19184 archive short by 10. Reconfirm all 30 and feeder allowance on the same SMA tape.',
        'TPS3809I50DBVR':'DBVR large reel code only. Quote cut tape for 15 plus separate setup allowance. Confirm lot. Exclude DBVT.',
        'GRM1885C1H102JA01D':'Now includes C211 and C212. Confirm C0G, 1 nF, 5%, 50 V, 0603 and exact tape.'}
    for filename in ('vendor-response.csv','priority-queries.csv'):
        entries=rows(out/filename)
        for line in entries:
            pn=line.get('MPN') or line['Description'].split()[-1]
            if pn in notes:
                line['Review']=notes[pn]
        save(out/filename,entries)
    require(summary['population']['nodes']==len(nets),'Quotation net count')
    for ref,data in values.items():
        f=board.FindFootprintByReference(ref)
        require((f.GetValue(),f.GetFieldText('MPN'),f.GetFieldText('LCSC'))==data,'PCB fields '+ref)
    subprocess.run(['kicad-cli','pcb','export','ipcd356','-o',work/'audit.ipc',PCB],check=True)
    summary['ipc']=g.ipc(board,(work/'audit.ipc').read_text(),out)
    summary['cam']=g.cam_review.audit(str(PCB),work,out,pop)
    summary['fit_paste']=g.fit_stencil(work,PCB,913)
    g.inspection(board,out)
    parent=json.loads((g.OUT/'summary.json').read_text())['cam']
    for key in ('cutouts','windings','front_mask','job_extents_mm'):
        require(summary['cam'][key]==parent[key],'CAM changed '+key)
    require(rows(out/'selective-fill.csv')==rows(g.OUT/'selective-fill.csv'),'Via fill moved')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary['population'],summary['ipc'],summary['layout'],flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    with TemporaryDirectory() as folder:
        work=Path(folder)
        out=work/'review'
        out.mkdir()
        checks(work,out)
        g.native(work,out,PCB,SCH)
        if args.write:
            OUT.mkdir(exist_ok=True)
            for p in out.iterdir():
                shutil.copyfile(p,OUT/p.name)
        else:
            g.verify(out,OUT)
