"""Supplier quote, full-size fit and serial trace review. Cannot authorize assembly."""
import argparse
from datetime import date
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from parts import require,rows,save,index,DNP
from mfg_board import PCB,OUT,DEST
from quote_check import evaluate
from fit_variant import KEEP
from inspect_r4 import BARRIERS


def quote_tiers(submitted,as_of):
    expected=rows(OUT/'tier-inquiry.csv')
    require(len(expected)==452 and index(submitted,'ID').keys()==index(expected,'ID').keys(),'Tier ID mismatch')
    result=[]
    with TemporaryDirectory() as d:
        form=Path(d)/'base.csv'
        for n in (5,25,100,1000):
            group=lambda data:[r for r in data if r['ID'].startswith(str(n)+'-')]
            base=group(expected)
            save(form,base)
            priced,total,missing=evaluate(group(submitted),as_of,form)
            require(len(base)==113 and priced+len(missing)==113,'Incomplete tier')
            result.append(dict(boards=n,priced=priced,open=len(missing),priced_subtotal_USD=str(total),
                   per_board_USD='' if missing else str((total/Decimal(n)).quantize(Decimal('0.01'))),status='HOLD'))
    return result


def lot_template():
    fit=json.loads((DEST/'fit/summary.json').read_text())
    summary=json.loads((OUT/'summary.json').read_text())
    require(fit['fit_hash']==summary['fit_paste']['fit_hash'],'Witness definition differs')
    records=[]
    for slot in range(1,6):
        for row in rows(OUT/'fit-only.csv'):
            records.append(dict(slot=slot,design=DEST.name+' isolated fit only',reference=row['ref'],mpn=row['mpn'],
               pcb_sha256=fit['sha256'],paste_sha256=fit['fit_hash'],serial='',assembly_lot='',reel_lot='',
               observed_mpn='',inspection_report='',disposition='',reviewer='',status='HOLD'))
    require(len(records)==50,'Fit record count')
    return records


def trace(records):
    expected=lot_template()
    require(len(records)==len(expected),'Missing inspection rows')
    immutable=['slot','design','reference','mpn','pcb_sha256','paste_sha256','status']
    lot={}
    key=lambda r:(str(r['slot']),r['reference'])
    lookup={key(r):r for r in expected}
    serials={}
    for r in records:
        basis=lookup.pop(key(r),None)
        require(basis and r.keys()==basis.keys() and all(str(basis[k])==str(r[k]) for k in immutable),'Wrong scope')
        require(all(type(v) is str and v.strip()==v and v.lower() not in ('','tbd','n/a','unknown') for k,v in r.items()
                    if k not in immutable),'Missing evidence')
        require(r['observed_mpn']==r['mpn'] and r['disposition']=='REVIEWED','Discrepancy')
        value=(r['serial'],r['assembly_lot'])
        require(lot.setdefault(str(r['slot']),value)==value,'Inconsistent unit identity')
        require(serials.setdefault(r['serial'].upper(),str(r['slot']))==str(r['slot']),'Duplicate serial')
    require(not lookup and len(lot)==5,'Unit count')
    return dict(units=len(lot),records=len(records),result='Trace fields complete',status='HOLD')


def audit_paste(front,rear,scope):
    # Accept only this project's simple X2 flash dialect. Never forward uploaded CAM.
    from fit_review import flashes
    from mfg_check import digest
    require(scope in ('fit','comparison'),'Unknown paste scope')
    basis=json.loads((OUT/'summary.json').read_text())
    info=basis['fit_paste']
    require(sha256(PCB.read_bytes()).hexdigest()==basis['sha256'][PCB.name],'Changed PCB')
    require(front.strip().endswith('M02*') and rear.strip().endswith('M02*'),'Incomplete input')
    require('FileFunction,Paste,Top' in front and 'FileFunction,Paste,Bot' in rear,'Layer identity')
    top=flashes(front)
    require(not flashes(rear) and top and not {ref for ref,xy,shape in top}&DNP,'Inhibited or rear openings')
    expected=info['fit_hash' if scope=='fit' else 'full_hash']
    require(digest(top)==expected,'Aperture location, tool or selection mismatch')
    return dict(status='HOLD',scope=scope,count=top.total(),result='Reference flash list matches only')


def generate(out,work):
    import pcbnew as k
    b=k.LoadBoard(str(PCB))
    findings=[]
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute()!=k.PAD_ATTRIB_SMD or not p.IsOnLayer(k.F_Mask) or not p.IsOnLayer(k.F_Cu):
                continue
            short,long=sorted(k.ToMM(p.GetSize()))
            if short<.25:
                x,y=k.ToMM(p.GetPosition())
                findings.append(dict(ref=f.GetReference(),pad=p.GetNumber(),x_mm=x,y_top_mm=y,
                     short_mm=short,long_mm=long,pitch_mm=.4,nominal_gap_mm=round(.4-short,3),
                     gap_if_025_mm=.15,action='Written fine-pitch 2 oz exception or redesign required',status='HOLD'))
    require(len(findings)==60 and {r['ref'] for r in findings}=={'U4'} and
            all(r['short_mm']==.2 for r in findings),'Recheck fine-pitch assumptions')
    save(out/'fine-pitch.csv',sorted(findings,key=lambda r:int(r['pad'])))
    save(out/'fit-trace.csv',lot_template())
    save(out/'quote-status.csv',quote_tiers(rows(OUT/'tier-inquiry.csv'),date(2026,12,17)))
    # Cross-classify archived quantities without treating missing observations as zero.
    grouped={}
    for row in rows(OUT/'demand.csv'):
        n=int(row['boards'])
        item=grouped.setdefault(row['mpn'],dict(mpn=row['mpn'],maker=row['maker'],refs=row['refs'],
             available_in_archive=row['archived_count'],each=int(row['each']),first_short_at='',
             code=row['listing'],status='HOLD'))
        if row['coverage']=='short' and not item['first_short_at']:
            item['first_short_at']=n
        item['gap_'+str(n)]=row['observed_gap']
    save(out/'source-actions.csv',sorted(grouped.values(),key=lambda r:(r['first_short_at'] or 99999,
            -int(r['gap_1000'] or 0),r['mpn'])))
    width=min(k.ToMM(t.GetWidth()) for t in b.GetTracks() if t.GetClass()=='PCB_TRACK')
    spec=json.loads((OUT/'summary.json').read_text())
    require(len(spec['cam']['front_mask']['shared_J3'])==4,'J3 shared lands')
    fid=[]
    for i in range(1,6):
        f=b.FindFootprintByReference('FID'+str(i))
        x,y=k.ToMM(f.GetPosition())
        fid.append(dict(ref=f.GetReference(),type='local U4' if i>3 else 'global',
                  x_mm=x,y_top_mm=y,y_from_bottom_mm=round(370-y,4),copper_mm=1,opening_mm=3))
    save(out/'registration.csv',fid)
    holes=spec['cam']['holes']
    issues=[
        ('Route','390 x 370 x 2 mm, 4 layers, ENIG','Request Standard single-PCB review including panel support and bow limits'),
        ('Handling','390 x 380 mm conceptual including two 5 mm allowances','No routing tabs defined. Obtain supplier drawing, carrier and tooling hole plan'),
        ('Copper',str(width)+' mm minimum routed width','Confirm finished 70 um target on each layer and differential etch'),
        ('Drilling',str(holes['min_component_ring_mm'])+' mm nominal minimum component ring','Confirm tolerance, hole size, copper wall and land registration'),
        ('U4','60 perimeter pads, 0.20 mm width','Resolve general 0.25 mm land guidance. Do not blindly widen'),
        ('U4 exposed pad','9 holes requested for selective fill and copper cap','Require cap plan, coupon microsection and void criteria'),
        ('Mask','56 U4 and 11 J3 unique 0.20 mm gaps','Confirm actual mask registration and four J3 shared copper pairs'),
        ('Fixture','10 witness parts. 126 front openings. None on rear',f"Reject raw {spec['fit_paste']['native']}-opening FIT-HOLD export. Confirm X2 aperture match and orientation"),
        ('Quality','Three global fiducials plus two local to U4','Check optical recognition, lot marking, placement offsets and trace retention'),
        ('Inhibits','Seven empty positions on '+DEST.name,'AOI and independent absence-of-link report for J7, R31 through R34, R201 and R211'),
        ('Mechanics','15 cutouts and 8 mounts','Review support, board strain, 220 g L1 retention, clearances and component height'),
        ('Reliability','No qualified construction or lifetime data','Supplier process capability, inspection sampling, yield and failure review remain open')]
    save(out/'factory-review.csv',[dict(subject=subject,current=value,request=note,vendor='',report_id='',
          reviewer='',status='OPEN',release='HOLD') for subject,value,note in issues])
    print(len(findings),'fine pitch lands,',len(issues),'open factory questions')


if __name__=='__main__':
    import sys
    if '--r4q' in sys.argv:
        sys.argv.remove('--r4q')
        from r4q_board import OUT,DEST,PCB
    if len(sys.argv)>1 and sys.argv[1] in ('prices','trace','paste'):
        mode=sys.argv[1]
        if mode=='prices':
            require(len(sys.argv)==4,'prices response.csv YYYY-MM-DD')
            result=quote_tiers(rows(Path(sys.argv[2])),date.fromisoformat(sys.argv[3]))
        elif mode=='trace':
            require(len(sys.argv)==3,'trace fit-trace.csv')
            result=trace(rows(Path(sys.argv[2])))
        else:
            require(len(sys.argv)==5,'paste fit|comparison front.gbr back.gbr')
            result=audit_paste(Path(sys.argv[3]).read_text(),Path(sys.argv[4]).read_text(),sys.argv[2])
        print(json.dumps(result,indent=2))
        if mode=='prices' and any(v['open'] for v in result):
            sys.exit(1)
    else:
        from damped_study import verify
        verify(generate,OUT)
