"""Check the completeness of offline #40 evidence. No release state or instrumentation."""
import argparse
import csv
from hashlib import sha256
import json
import r4q_shutdown
from math import isfinite
from pathlib import Path
from parts import ROOT,require
from protect_records import HEADER,EMPTY,IDENTITY,LIMITS,assess,unique

BOARD=ROOT/'R4M'
OUT=BOARD/'protection'
FILES={'pcb_sha256':'PlasmaBridge_R4M.kicad_pcb','bom_sha256':'review/R4M-partfinder-HOLD.csv',
       'schematic_sha256':'PlasmaBridge_R4M.kicad_sch'}
SECTIONS={
 'reactor':('chamber_geometry','electrodes_gap','feedthrough_insulation','medium_composition',
            'absolute_pressure_range','flow_range','cooling_limits','stray_capacitance',
            'cable_return','breakdown_uncertainty','sustaining_vi_history','open_short_extinction'),
 'facility':('source_limits','branch_isolation','shield_bonding','measurement_barriers',
             'external_protection','trip_latency_evidence','residual_energy_evidence','emergency_isolation',
             'exclusion_zone','interlock_record','fire_optical_thermal','gas_exhaust_pressure','site_rules'),
 'reviews':('reactor_owner','electrical_safety','facility_owner','instrumentation','independent_review'),
 'method':('abort_conditions','temperature_locations','negative_control_method','synchronization_check',
           'uncertainty_budget','observation_window_rationale','shutdown_record','failed_attempt_log',
           'duration_claim','controller_hash','protection_revision')}
PARAMS=('trials','negative_controls','min_persistent','power_uncertainty_W','voltage_uncertainty_V',
        'quiet_tail_ns',
        'bank_max_V','shutdown_report_count')


def template(*,revision='R4M'):
    require(revision in ('R4M','R4N','R4Q'),'Unknown fixture revision')
    data={k:dict.fromkeys(v,'') for k,v in SECTIONS.items()}
    meta=dict(EMPTY)
    for name,path in FILES.items():
        meta[name]=sha256((ROOT/revision/path.replace('R4M',revision)).read_bytes()).hexdigest()
    meta.pop('raw_sha256')  # supplied separately for each attempt
    keys=PARAMS+(r4q_shutdown.TERMS if revision=='R4Q' else ())
    return dict(status='HOLD',**data,criteria=dict.fromkeys(keys,None),record=meta,attempts=[])


def words(value):
    return type(value) is str and value.strip().lower() not in (
        '','tbd','pending','na','n/a','unknown','none','open','hold','untested')


def review(data,blobs,*,revision='R4M',stops=None):
    blank=template(revision=revision)
    require(set(data)==set(blank) and data['status']=='HOLD','Unexpected submission or release')
    for key,items in SECTIONS.items():
        require(set(data[key])==set(items) and all(words(v) for v in data[key].values()),key)
    c=data['criteria']
    require(set(c)==set(blank['criteria']) and all(type(v) in (int,float) and isfinite(v) and v>0 for v in c.values()),
            'Unspecified criteria')
    require(all(type(c[key]) is int for key in ('trials','negative_controls','min_persistent','shutdown_report_count','quiet_tail_ns'))
            and 2<=c['min_persistent']<=c['trials'],'Repeatability')
    meta=data['record'].copy()
    require(set(meta)==set(blank['record']) and all(meta[k]==blank['record'][k] for k in FILES),'Article identity')
    meta.pop('schematic_sha256')
    require(all(words(meta[k]) for k in IDENTITY if k!='raw_sha256'),'Missing identification')
    require(all(type(meta[k]) in (int,float) and isfinite(meta[k]) and 0<meta[k]<1e18
                for k in LIMITS),'Missing or invalid limits')
    require(all(type(meta[k]) is int for k in ('period_samples','max_dt_ns','post_flash_ns','sustain_ns'))
            and meta['period_samples']>=2,'Sampling requirements')
    require(c['bank_max_V']+c['voltage_uncertainty_V']<=325,'Declared bank margin')
    require(type(meta['window_max_W']) in (int,float) and
            meta['window_max_W']+c['power_uncertainty_W']<=300,'Declared power margin')
    attempts=data['attempts']
    q=revision=='R4Q'
    if q:
        r4q_shutdown.parameters(c)
        require(stops and len(stops)==len(attempts),'One shutdown capture per attempt')
    else:
        require(not stops,'Unexpected shutdown files')
    shutdowns=set()
    require(len(attempts)==len(blobs)==c['trials']+c['negative_controls']==c['shutdown_report_count'],
            'Missing attempts or shutdown records')
    require(len({sha256(b).digest() for b in blobs})==len(blobs),'Reused raw capture')
    seen=set()
    reports=set()
    samples=set()
    totals={'persistent':0,'miss':0,'control':0}
    for ix,(row,blob) in enumerate(zip(attempts,blobs)):
        fields={'id','outcome','raw_sha256','shutdown_id','bank_peak_V','disposition'}
        if q:
            fields.add('shutdown_sha256')
        require(set(row)==fields
                and words(row['id']) and row['id'] not in seen and words(row['shutdown_id'])
                and row['shutdown_id'] not in reports and words(row['disposition']),'Incomplete attempt')
        seen.add(row['id'])
        reports.add(row['shutdown_id'])
        require(type(row['bank_peak_V']) in (int,float) and 0<=row['bank_peak_V']<=c['bank_max_V'],
                'Reported bank maximum')
        require(sha256(blob).hexdigest()==row['raw_sha256'],'Trace mismatch')
        kind=row['outcome']
        require(kind in totals,'Unrecognized outcome')
        totals[kind]+=1
        raw=list(csv.reader(blob.decode('utf-8-sig').splitlines(),strict=True))
        require(len(raw)>=5 and raw[0]==HEADER.split(',') and all(len(r)==8 for r in raw[1:]),'Signal columns')
        dt=int(raw[2][0])-int(raw[1][0])
        require(dt>0 and dt<=meta['max_dt_ns'] and abs(dt*meta['period_samples']-1e9/130000)<=dt/2,
                'Power averaging interval')
        if q:
            fingerprint=r4q_shutdown.assess(stops[ix],raw[1:],row,c,meta['period_samples'],dt)
            require(fingerprint not in shutdowns,'Repeated shutdown trace')
            shutdowns.add(fingerprint)
        # Different encodings or renamed files must not inflate the repeat count.
        canonical=sha256()
        for fields in raw[1:]:
            numeric=[int(fields[0]),*map(float,fields[1:5]),*fields[5:]]
            canonical.update(json.dumps(numeric,allow_nan=False).encode())
        require(canonical.digest() not in samples,'Repeated numeric capture')
        samples.add(canonical.digest())
        # Require a distinct, sampled quiet interval after a persistent event.
        # This is evidence of loss of emission/current only. Independent bank
        # measurements and physical shutdown review are still required.
        tail=(c['quiet_tail_ns']+dt-1)//dt+1
        require(tail<len(raw)-1 and all(abs(float(x[2]))<meta['current_min_A'] and
                float(x[3])<meta['optical_min'] and x[7]=='0' for x in raw[-tail:]),
                'Missing quiet optical and current tail')
        if kind=='persistent':
            assess(dict(meta,raw_sha256=row['raw_sha256']),blob,revision=revision)
        else:
            # Failed strikes and controls remain in the denominator. Require conservative
            # bounds for these records too. Misses require manual disposition.
            require(all(r[0].isascii() and r[0].isdigit() and int(r[0])==int(raw[1][0])+j*dt
                        and r[5:7]==['1','1'] and r[7] in ('0','1') for j,r in enumerate(raw[1:])),
                    'Control/failed-attempt time or interlock')
            power=[]
            for r in raw[1:]:
                v,i,light,temp=map(float,r[1:5])
                require(all(map(isfinite,(v,i,light,temp))) and temp<=meta['temp_max_C'],'Sample validity')
                if kind=='control':
                    require(light<meta['optical_min'] and abs(i)<meta['current_min_A'] and r[7]=='0',
                            'Active negative control')
                power.append(v*i)
            size=meta['period_samples']
            require(len(power)*dt>=meta['post_flash_ns']+meta['sustain_ns'] and len(power)>=size,
                    'Short control')
            require(max(power)<=meta['peak_max_W'] and
                    sum(max(0,p) for p in power)*dt*1e-9<=meta['energy_max_J'] and
                    sum(max(0,-p) for p in power)*dt*1e-9<=meta['reverse_max_J'],'Energy bound')
            rolling=sum(power[:size])
            peak=rolling
            for j in range(size,len(power)):
                rolling+=power[j]-power[j-size]
                peak=max(peak,rolling)
            require(peak<=size*meta['window_max_W'],'Power bound')
    require(totals['control']==c['negative_controls'] and totals['persistent']>=c['min_persistent'],
            'Control count or repeatability')
    return dict(status='HOLD',sampled_only=True,**totals)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',choices=('R4M','R4N','R4Q'),default='R4M')
    parser.add_argument('--shutdown',type=Path,action='append',help='R4Q only. Supply once per attempt in trace order')
    parser.add_argument('protocol',nargs='?',type=Path)
    parser.add_argument('traces',nargs='*',type=Path)
    args=parser.parse_args()
    if args.protocol:
        result=review(json.loads(args.protocol.read_text(),object_pairs_hook=unique),
                      [p.read_bytes() for p in args.traces],revision=args.revision,
                      stops=[p.read_bytes() for p in args.shutdown or []])
    else:
        result=template(revision=args.revision)
    print(json.dumps(result,indent=2))
