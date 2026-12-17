"""Produce issue-specific evidence forms and mark all unconfirmed purchases HOLD."""
from datetime import date
from pathlib import Path
from hashlib import sha256
import json
import pcbnew as k
from parts import require,rows,save,index,DNP
from protect_board import OUT,PCB,PRECISION,SENSE
from protect_records import EMPTY,HEADER
from quote_check import evaluate
from fit_variant import KEEP
from damped_study import verify


GATES=[
 (39,'Power','Stored and delivered energy','Signed time windows, direction, bank, load, current and energy limits'),
 (39,'Power','Independent interruption','End-to-end timing, safe operating area, source removal, dissipation, forward and reverse energy'),
 (39,'Power','Failure coverage','Independent action after a weld or open dump, control loss and auxiliary failure. Include ringing and harness inductance'),
 (40,'Reactor owner','Chamber identification','Drawing revision, electrodes, gap limits, pressure boundary, feedthrough and protective bonding'),
 (40,'Process','Operating envelope','Medium, flow, pressure, cooling, exhaust, optical containment, by-products, duty and temperature limits'),
 (40,'Instrumentation','Existing reactor data','Synchronized calibrated terminal V/I, optical response and start, transition, loss and recovery records'),
 (40,'Safety','Equipment and enclosure','Complete source and branch limits, isolated returns, interlocks, enclosure, ventilation and hazard review'),
 (41,'Protection','Both upstream comparators','Input absolute limits, clamp recovery, parasitics, common cause, total latency, false crossing disposition'),
 (41,'Protection','Independent sensing','Separate OUT_P, BANK_D and downstream readings, effective interruption feedback, restart prevention'),
 (41,'Electrical','Harness and interlocks','As-designed pin map, fault detection and shorts across the loops at J118, J120, J121 and J122'),
 (42,'Supplier','L1 support','Lead and bore measurement, support for 220 g, shock, near-field coupling, impedance, loss, saturation, temperature'),
 (42,'Supplier','T1 and T2','Qualified external winding, barrier, construction, retention, dielectric, partial discharge, polarity, leakage and temperature'),
 (42,'Supplier','Auxiliary planars','Clamped spacer tolerances, dynamic rails, bias startup, brownout, cross-regulation and loss'),
 (43,'Controls','Controller revision','Independent target review, boot defaults, clocks, sensor integrity, watchdog, lost feedback, frozen stream and measured timing'),
 (44,'Fabricator','Stack and profile','Written stack, copper and registration, U4 nine filled and capped features, 15 cutouts, mask and J3 shared openings'),
 (44,'Assembler','Stencil and placement','Written acceptance of selective paste and orientations. Native 913-aperture stencil rejected for FIT-HOLD'),
 (44,'Procurement','Lot trace','All part and service quotes for five, quantities, lead time, suffixes, stepping, tooling and external scope'),
 (45,'Independent reviewer','Sample decision','Separate inhibited prototype approval, serial and build hashes, inspection and instrument traceability'),
 (45,'Laboratory','Fixture evidence','Separate protocol and fixture approval, discharge, fault response, trip latency and calibration reports'),
 (45,'Laboratory','Demonstration evidence','Signed persistence, optical, electrical, thermal and duty criteria, aligned traces and deviations')]
EQUIPMENT=[
 ('MAIN','Protected DC source and independent interruption of every feed'),
 ('AUX','Auxiliary and J201/J202 branch protection and stored energy removal'),
 ('PORT','External DC output interrupter with separate fail-safe channel and monitored state'),
 ('SINK','Independently supervised energy absorption and thermal containment'),
 ('OBS','Independent measurement of both stored nodes, load voltage, current and switch state'),
 ('CASE','Insulated enclosure, retention, harness, interlocks, bonding and mechanical safeguards'),
 ('LAB','Qualified non-reactor fixture, synchronized instrumentation and independent review'),
 ('HEAD','Identified reactor, head controls, cooling and process safety review')]


def trial(out,work):
    q=rows(OUT/'vendor-response.csv')
    count,_,missing=evaluate(q,date(2026,12,17),OUT/'vendor-response.csv')
    require(count==0 and len(missing)==113,'A response must be kept outside the blank inquiry')
    sources=json.loads(Path(__file__).with_name('protect_sources.json').read_text())
    priority=index(rows(OUT/'priority-queries.csv'),'MPN')
    require(priority.keys()==sources.keys(),'Sourcing review differs from the priority list')
    investigation=[]
    for part,r in priority.items():
        src=sources[part]
        stock=src['count']
        investigation.append(dict(positions=r['Refs'],part=part,need=r['Need'],archive=r['Archived_count'],
             observations_date='2026-12-17',indexed_quantity=stock,crawl_age_as_reported=src['age'],
             apparent_shortfall=max(0,int(r['Need'])-stock) if stock!='' else '',
             link=src['url'],review=src['note'],status='Unconfirmed. HOLD'))
    save(out/'supplier-leads.csv',investigation)
    shortages=[]
    for part,pn,confirm in [('IPW65R019C7','IPW65R019C7FKSA1','https://www.infineon.com/part/IPW65R019C7'),
                           ('TPS3809I50DBVR','TPS3809I50DBVR','https://www.ti.com/product/TPS3809/part-details/TPS3809I50DBVR'),
                           ('ES1J','ES1J','https://jlcpcb.com/partdetail/MDD_Microdiode_Electronics-ES1J/C19184')]:
        basis=priority[part]
        alt=sources[part]
        if part=='ES1J':
            alt=dict(url='https://www.digikey.com/en/products/detail/mdd/ES1J/14288058',
                     count=20000,age='2 months',note='Marketplace. Check seller, SMA packaging, MOQ, tape and manufacturer identity.')
        shortages.append(dict(part=part,ordering_code=pn,reference=basis['Refs'],need=basis['Need'],
                   archive=basis['Archived_count'],short=int(basis['Need'])-int(basis['Archived_count']),
                   confirm=confirm,additional_source=alt['url'],indexed_count=alt['count'],
                   crawl_age=alt['age'],review=alt['note'],status='HOLD. No allocation or price.'))
    save(out/'shortages.csv',shortages)
    master=index(rows(OUT/'R4P-partfinder-HOLD.csv'),'MPN')
    require(master[PRECISION]['Reference']=='R326,R366' and master[PRECISION]['Need_five']=='10','Precision group')
    require(master[SENSE[1]]['Need_five']=='10' and master['UF5408-E3/54']['Need_five']=='15','New parts')
    external=[]
    for tag,info in EQUIPMENT:
        row=dict.fromkeys(q[0],'')
        row.update(ID='EXT-'+tag,Description=info,Need='1',Unit='scope',Review='Separate proposal only. Define boundaries, exclusions, quantity and duplicates.',Status='HOLD')
        external.append(row)
    save(out/'equipment-inquiry.csv',external)
    save(out/'evidence.csv',[dict(ID=f'{issue}-{i:02}',owner=owner,subject=topic,required=desc,
              revision='',evidence_id='',reviewer='',decision='',status='OPEN',release='HOLD')
              for i,(issue,owner,topic,desc) in enumerate(GATES,1)])
    board=k.LoadBoard(str(PCB))
    assembly=[]
    paste=[]
    expected={r:pn for pn,row in master.items() for r in row['Reference'].split(',')}
    actions={'C35':'1 uF, 11 mm width','C36':'220 nF, 6 mm width','D206':'K to BANK_D, pitch 15.24',
          'D207':'K to LOAD_P, pitch 20.32','D208':'K to LOAD_P, pitch 20.32',
          'C211':'1.5 nF, keep separate from 1 nF','C212':'1.5 nF, keep separate from 1 nF',
          'R366':'0.1% 68k, keep separate from R346','R326':'0.1% 68k','R367':'0.1% 22k',
          'R156':'220 ohm, pulse review','R157':'220 ohm, pulse review','R158':'220 ohm, pulse review',
          'J123':'Unterminated upstream land','J124':'Unterminated downstream land','J5':'Load positive only',
          'J6':'Shared return','L1':'Support and board clearance unverified','U4':'Stepping and filled vias'}
    for ref in DNP:
        actions[ref]='Empty and unbridged in every variant'
    for f in sorted(board.GetFootprints(),key=lambda f:f.GetReference()):
        ref=f.GetReference()
        n=sum(p.IsOnLayer(k.F_Paste) for p in f.Pads())
        if n:
            paste.append(dict(reference=ref,front=n,fit_selected=n if ref in KEEP else 0,
                    excluded=0 if ref in KEEP else n,status='Check only. No stencil release'))
        if ref not in actions:
            continue
        x,y=k.ToMM(f.GetPosition())
        for unit in range(1,6):
            assembly.append(dict(slot=unit,ref=ref,x_mm=x,y_top_mm=y,rotation=f.GetOrientationDegrees(),
                RFQ_comparison_only=expected.get(ref,'EMPTY'),FIT_HOLD='inspect only' if ref in KEEP else 'EMPTY',
                check=actions[ref],serial='',lot='',finding='',image='',reviewer='',status='OPEN',release='HOLD'))
    require(len(assembly)==5*len(actions),'Missing inspection position')
    require([sum(row[k] for row in paste) for k in ('front','fit_selected','excluded')]==[913,126,787],
            'Stencil count mismatch')
    save(out/'inspection.csv',sorted(assembly,key=lambda r:(r['slot'],r['ref'])))
    save(out/'paste-selection.csv',paste)
    meta=dict(EMPTY,pcb_sha256=sha256(PCB.read_bytes()).hexdigest(),
              bom_sha256=sha256((OUT/'R4P-partfinder-HOLD.csv').read_bytes()).hexdigest())
    (out/'record-template.json').write_text(json.dumps(meta,indent=2)+'\n')
    (out/'signal-template.csv').write_text(HEADER+'\n')
    print(len(assembly),'inspection rows,',len(GATES),'open evidence items,',len(missing),'blank cost lines')


if __name__=='__main__':
    verify(trial,OUT)
