"""Reject incomplete archived lab evidence. A full record still requires independent review."""
import argparse
import csv
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import numpy as np
from parts import require
from protect_board import OUT


IDENTITY='reactor drawing process_envelope equipment fixture pcb_sha256 bom_sha256 serial firmware protocol reviewer calibration uncertainty bandwidth synchronization optical_reference raw_sha256'.split()
LIMITS='period_samples max_dt_ns post_flash_ns sustain_ns optical_min current_min_A peak_max_W window_max_W energy_max_J reverse_max_J temp_max_C'.split()
HEADER='time_ns,voltage_V,current_A,optical,temp_C,valid,interlocks_ok,flash'
EMPTY={**dict.fromkeys(IDENTITY,''),**dict.fromkeys(LIMITS,None)}


def assess(meta,trace,*,revision='R4P'):
    require(set(meta)==set(EMPTY),'Unexpected or missing header field')
    for key in IDENTITY:
        v=meta[key]
        require(type(v) is str and v.strip().lower() not in ('','none','unknown','tbd','na','pending','n/a'),key)
    for key in LIMITS:
        v=meta[key]
        require(type(v) in (int,float) and 0<v<1e18 and isfinite(v),'No approved bound for '+key)
    for key in ('period_samples','max_dt_ns','post_flash_ns','sustain_ns'):
        require(type(meta[key]) is int,'Integer required for '+key)
    require(revision in ('R4P','R4M','R4N','R4Q'),'Unknown record revision')
    board=OUT.parents[1]/revision
    require(meta['pcb_sha256']==sha256((board/('PlasmaBridge_'+revision+'.kicad_pcb')).read_bytes()).hexdigest(),'PCB identity')
    require(meta['bom_sha256']==sha256((board/'review'/(revision+'-partfinder-HOLD.csv')).read_bytes()).hexdigest(),'BOM identity')
    require(meta['raw_sha256']==sha256(trace).hexdigest(),'Trace identity')
    lines=list(csv.reader(trace.decode('utf-8-sig').splitlines(),strict=True))
    require(len(lines)>=5 and lines[0]==HEADER.split(',') and all(len(row)==8 for row in lines[1:]),'CSV schema')
    records=lines[1:]
    require(all(row[0].isascii() and row[0].isdigit() and int(row[0])<2**63 and
                row[5:7]==['1','1'] and row[7] in ('0','1') for row in records),'Invalid timestamp or flags')
    t=np.array([int(row[0]) for row in records],dtype=np.int64)
    v,i,light,temp=np.array([row[1:5] for row in records],dtype=float).T
    require(all(np.isfinite(x).all() for x in [v,i,light,temp]),'Nonfinite measurement')
    flash=[n for n,r in enumerate(records) if r[7]=='1']
    require(len(flash)==1 and flash[0]>0,'Need a unique flash marker and prehistory')
    dt=int(t[1]-t[0])
    require(0<dt<=meta['max_dt_ns'] and (np.diff(t)==dt).all(),'Timebase')
    period=meta['period_samples']
    require(2<=period<len(t),'Missing full power window')
    start=flash[0]+(meta['post_flash_ns']+dt-1)//dt
    steps=(meta['sustain_ns']+dt-1)//dt
    require(steps>=period and start+steps<len(t),'Truncated post-flash record')
    section=slice(start,start+steps+1)
    require(max(light[:flash[0]])<meta['optical_min'] and max(abs(i[:flash[0]]))<meta['current_min_A'],
            'Prehistory not quiet')
    require(min(light[section])>=meta['optical_min'] and min(i[section])>=meta['current_min_A']
            and min(v[section])>0,'No coincident post-flash persistence')
    # All supplied samples count for excursions. Uniform-mesh rectangular quadrature.
    # These sampled bounds cannot detect unresolved peaks or validate sensor calibration.
    with np.errstate(all='raise'):
        w=v*i
        avg=np.convolve(w,np.ones(period)/period,mode='valid')
        energy=float(sum(np.maximum(w,0))*dt*1e-9)
        reverse=float(sum(np.maximum(-w,0))*dt*1e-9)
    checks={'peak_max_W':float(max(w)),'window_max_W':float(max(avg)),
            'energy_max_J':energy,'reverse_max_J':reverse,'temp_max_C':float(max(temp))}
    for k,val in checks.items():
        require(isfinite(val) and val<=meta[k],'Excursion '+k)
    return dict(status='HOLD',result='Sampled checks only. Independent evidence review required.',
                samples=len(t),record=meta['raw_sha256'],metrics=checks)


def unique(items):
    result=dict(items)
    require(len(result)==len(items),'Duplicate key')
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('metadata',type=Path)
    cli.add_argument('trace',type=Path)
    args=cli.parse_args()
    print(json.dumps(assess(json.loads(args.metadata.read_text(),object_pairs_hook=unique),
                           args.trace.read_bytes()),indent=2))
