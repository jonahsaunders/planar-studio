"""Independent R4D netlist, placement, assembly variant and CAM checks."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import pcbnew as k

from parts import require,rows,save,DNP
import damped_board as d
from damped_board import DEST,PCB,SCH,OUT
import guard_check as g
import sense_check as parent
from sense_board import ADD,MOVE,FILTER
from inspect_r4 import BARRIERS

SOURCES={
 'C35':('https://www.digikey.com/en/products/detail/epcos-tdk-electronics/B32672P6105J000/6160339',
        '1 uF 630 V, 15 mm pitch, larger body. Confirm temperature, ripple spectrum and lot.'),
 'C36':('https://www.lcsc.com/product-image/C3793636.html',
        '220 nF 630 V, 15 mm pitch. Confirm rating and footprint. Do not exchange with C35.'),
 'R156':('https://www.vishay.com/docs/28729/pr010203.pdf',
         'Three 220 ohm 1% PR01 per unit. Confirm straight tape form, pulse and mounted thermal ratings.'),
 'D206':('https://www.lcsc.com/product-image/C467001.html',
         'UF5408-E3/54, DO-201AD. Confirm cathode mark, lead formation, dynamic losses and tape.')}
EXTRA=parent.EXTRA|{d.DATA[r][1]:(d.DATA[r][2],d.CODES.get(r,''),*info) for r,info in SOURCES.items()}


def contract(old,nets):
    expected=dict(old)
    expected['C35','1']=expected['R44','1']='/BANK_D'
    for ref in ('R156','R157','R158'):
        expected[ref,'1'],expected[ref,'2']='/OUT_P','/BANK_D'
    expected['D206','1'],expected['D206','2']='/BANK_D','/OUT_P'
    require(nets==expected,'Unexpected net changes '+str(list(expected.items()-nets.items())[:4]))
    for ref,pins in BARRIERS.items():
        require(all(nets[ref,str(i)]=='/'+n for i,n in enumerate(pins.split(),1)),'Inhibit '+ref)
    pins={'C35':'BANK_D SEC_GND','C36':'OUT_P SEC_GND','D8':'OUT_P SEC_GND',
          'L1':'RECT_P OUT_P','R41':'OUT_P BL_A1','R42':'BL_A1 BL_A2','R43':'BL_A2 SEC_GND',
          'R44':'BANK_D BL_B1','R45':'BL_B1 BL_B2','R46':'BL_B2 SEC_GND',
          'D206':'BANK_D OUT_P','J5':'OUT_P','J6':'SEC_GND','R101':'OUT_P A1','R108':'OUT_P B1'}
    for ref,ns in pins.items():
        require(all(nets[ref,str(i)]=='/'+n for i,n in enumerate(ns.split(),1)),'Boundary '+ref)
    require({r for (r,p),n in nets.items() if n=='/BANK_D'}=={'C35','R44','D206','R156','R157','R158'},
            'Damping node membership')


def layout(board,nets,out,d=d,parent=parent,pcb=PCB,port=False):
    before=k.LoadBoard(str(parent.PCB))
    x,y=[Counter(g.track(t) for t in b.GetTracks()) for b in (before,board)]
    minus,plus=x-y,y-x
    expected=Counter(('/'+net,'F',pt,width,0.) for net,pt,width in d.routing())
    require(plus==expected and max(y.values())==1,'Unexpected copper addition')
    require(Counter((n[1:],xy) for n,l,xy,w,h in minus.elements())==Counter([] if port else d.OLD) and
            all(l=='F' for n,l,xy,w,h in minus),'Unexpected copper removal')
    save(out/'route-delta.csv',[dict(change=op,net=net,layer=l,x_mm=a,y_mm=b,end_x_mm=u,end_y_mm=v,width_mm=w)
          for op,items in [('remove',minus),('add',plus)] for net,l,(a,b,u,v),w,h in sorted(items.elements())])
    old,fps=[{f.GetReference():f for f in b.GetFootprints()} for b in (before,board)]
    require(len(fps)==len(board.GetFootprints())==(404 if port else 400) and fps.keys()==old.keys()|(d.AT.keys() if port else d.DATA.keys()),'Population drift')
    for ref,fp in fps.items():
        if ref in d.AT:
            x,y,rot=d.AT[ref]
            require(k.ToMM(fp.GetPosition())==(x,y) and fp.GetOrientationDegrees()==rot,'Mounted position '+ref)
        else:
            base=old[ref]
            require(fp.GetPosition()==base.GetPosition() and fp.GetFPIDAsString()==base.GetFPIDAsString() and
                    fp.GetOrientationDegrees()==base.GetOrientationDegrees(),'Untouched placement '+ref)
        if ref in d.DATA:
            val,pn,maker,shape=d.DATA[ref]
            require((fp.GetValue(),fp.GetFieldText('MPN'),fp.GetFieldText('Manufacturer'),fp.GetFieldText('LCSC') if fp.HasField('LCSC') else '',
                     fp.GetFPIDAsString())==(val,pn,maker,d.CODES.get(ref,''),'Bank:'+shape[0]),'Bank fields '+ref)
            pads=sorted(fp.Pads(),key=lambda p:p.GetNumber())
            require(len(pads)==2 and all(k.ToMM(p.GetDrillSize().x)==shape[5] for p in pads),'Bank drill '+ref)
            require(abs(k.ToMM(pads[0].GetPosition().y-pads[1].GetPosition().y))==shape[4],'Pitch '+ref)
        for p in fp.Pads():
            if p.GetNumber():
                require(p.GetNetname()==nets.get((ref,p.GetNumber()),''),'Pad net '+ref)
    for variant in ('','RFQ-HOLD'):
        require({r for r,f in fps.items() if f.GetDNPForVariant(variant)}==DNP,'Inhibit set')
    require({r for r,f in fps.items() if not f.GetDNPForVariant('FIT-HOLD')}==g.KEEP|{'FID1','FID2','FID3'},
            'FIT-HOLD drift')
    def zones(b):
        return sorted((z.GetNetname(),z.GetLayerSet().FmtHex(),z.Outline().Format()) for z in b.Zones())
    require(zones(before)==zones(board),'Zone boundary change')
    require(pcb.with_suffix('.kicad_dru').read_text()==d.rules(
        parent.PCB.with_suffix('.kicad_dru').read_text().replace('R4D','R4P') if port else parent.PCB.with_suffix('.kicad_dru').read_text().replace('R4S','R4D')),'Bank clearance inheritance')
    return dict(removed_segments=minus.total(),added_segments=plus.total(),footprints=len(fps),
                unchanged_locations=len(fps)-len(d.AT),new_positions=4,relocated=1 if port else 3)


def ledger(work,out,port=None,*,relocated=None,bleeds=None):
    added={**ADD,**{ref:('C35',d.AT[ref][:2],None,None) for ref in d.DATA if ref not in ['C35','C36']}}
    moved={**MOVE,**{ref:d.AT[ref][:2] for ref in ('C35','C36','D8')}}
    values={r:t[2] for r,t in ADD.items()}|{r:FILTER for r in MOVE}
    fields={r:dict(zip(('Value','MPN','LCSC'),data)) for r,data in values.items()}
    for ref,(v,pn,maker,spec) in d.DATA.items():
        fields[ref]=dict(Value=v,MPN=pn,Manufacturer=maker,LCSC=d.CODES.get(ref,''),Footprint='Bank:'+spec[0])
    pcb,sch,extra,rev=PCB,SCH,EXTRA,'R4D'
    if port:
        pcb,sch,rev=port.PCB,port.SCH,port.DEST.name
        for ref,(v,pn,maker,spec) in port.DATA.items():
            added[ref]=('C35',port.AT[ref][:2],None,None)
            fields[ref]=dict(Value=v,MPN=pn,Manufacturer=maker,LCSC=port.CODES[ref],Footprint='Bank:'+spec[0])
        fields['R366']=dict(Value='68k',MPN=port.PRECISION,Manufacturer='YAGEO',LCSC='')
        for ref in port.FILTERS:
            fields[ref]=dict(zip(('Value','MPN','LCSC'),port.SENSE))
        extra=EXTRA|{port.SENSE[1]:('Murata Electronics',port.SENSE[2],
           'https://www.lcsc.com/product-detail/Others_Murata-Electronics-GRM1885C1H152JA01D_C162204.html',
           '1.5 nF 5% C0G 50 V 0603. Check exact reel, effective value and bias. C38/C39 remain 1 nF.')}
    for ref,point in (bleeds or {}).items():
        added[ref]=('R41',point,None,None)
    moved.update(relocated or {})
    pop,stats=g.ledger(work,out,pcb,sch,added,moved,fields,extra,rev,retired=('B32774P6225J000',))
    for filename,key in [('priority-queries.csv','MPN'),('vendor-response.csv','Description')]:
        previous={r[key]:r['Review'] for r in rows(parent.OUT/filename)}
        new=rows(out/filename)
        for r in new:
            if r[key] in previous:
                r['Review']=previous[r[key]].replace('R4S',rev)
            if port and 'GRM1885C1H102JA01D' in r[key]:
                r['Review']='C38 and C39 only. 1 nF 5% 50 V 0603. Keep separate from C211/C212.'
            if port and 'UF5408-E3/54' in r[key]:
                group='D206 and D209' if 'D209' in port.DATA else 'D206'
                r['Review']=group+' pitch 15.24 mm. D207 and D208 pitch 20.32 mm. Verify separate lead forming, cathode mark and transient duty.'
        save(out/filename,new)
    change=rows(out/'change-list.csv')
    for r in change:
        if r['Reference'] in d.DATA:
            r['Source']='New bank part' if r['Reference'] in added else 'New bank footprint'
        if port and r['Reference'] in port.DATA:
            r['Source']='Second bank charge diode' if r['Reference']=='D209' else 'New return diode'
        if port and r['Reference'] in port.FILTERS:
            r['Source']='Changed input filter'
        if r['Reference'] in (bleeds or {}):
            r['Source']='Load-side passive bleed'
    save(out/'change-list.csv',change)
    if port:
        expected=[{**r,'status':rev+' RFQ ONLY - HOLD',
             'MPN':port.SENSE[1] if r['Ref'] in port.FILTERS else port.PRECISION if r['Ref']=='R366' else r['MPN']}
             for r in rows(OUT/'R4D-placement-review.csv')]
        for r in expected:
            if r['Ref'] in (relocated or {}):
                x,y=relocated[r['Ref']]
                r.update(X_mm=f'{x:.6f}',Y_from_bottom_mm=f'{370-y:.6f}')
        for ref,(x,y) in (bleeds or {}).items():
            base=next(r for r in expected if r['Ref']=='R41')
            expected.append(dict(base,Ref=ref,X_mm=f'{x:.6f}',Y_from_bottom_mm=f'{370-y:.6f}'))
        actual=rows(out/(rev+'-placement-review.csv'))
        require(sorted(actual,key=lambda r:r['Ref'])==sorted(expected,key=lambda r:r['Ref']),rev+' placement drift')
        return pop,stats
    require(rows(out/'R4D-placement-review.csv')==[{**r,'status':'R4D RFQ ONLY - HOLD'}
            for r in rows(parent.OUT/'R4S-placement-review.csv')],'Existing SMT drift')
    return pop,stats


def run(work,out):
    board=k.LoadBoard(str(PCB))
    old=parent.getnet(work,parent.SCH)
    parent.contract(parent.getnet(work,g.SCH),old)
    nets=parent.getnet(work,SCH)
    contract(old,nets)
    files=[p for p in DEST.glob('*') if p.suffix in ('.kicad_pcb','.kicad_sch','.kicad_dru','.kicad_pro')]
    files+=[DEST/'.backplane.json',DEST/'fp-lib-table',DEST/'sym-lib-table',*(DEST/'Bank.pretty').glob('*.kicad_mod')]
    summary=dict(status='ENGINEERING HOLD',sha256={str(p.relative_to(DEST)):sha256(p.read_bytes()).hexdigest()
           for p in sorted(files)},layout=layout(board,nets,out))
    pop,summary['population']=ledger(work,out)
    require(summary['population']['nodes']==len(nets)==1060,'Pin coverage')
    subprocess.run(['kicad-cli','pcb','export','ipcd356','-o',work/'audit.ipc',PCB],check=True)
    summary['ipc']=g.ipc(board,(work/'audit.ipc').read_text(),out)
    summary['cam']=g.cam_review.audit(str(PCB),work,out,pop)
    summary['fit_paste']=g.fit_stencil(work,PCB,913)
    g.inspection(board,out)
    previous=json.loads((parent.OUT/'summary.json').read_text())['cam']
    for key in ('cutouts','windings','front_mask','job_extents_mm'):
        require(summary['cam'][key]==previous[key],'CAM changed '+key)
    for name in ('mask-limit','selective-fill','profile','inhibit-inspection'):
        require(rows(out/(name+'.csv'))==rows(parent.OUT/(name+'.csv')),'Changed '+name)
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
            for p in out.iterdir():
                shutil.copyfile(p,OUT/p.name)
        else:
            g.verify(out,OUT)
