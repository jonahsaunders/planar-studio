"""KiCad parity, offline Backplane conversion and independent topology checks for R4R."""
from itertools import product
import argparse
import json
import math
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

from parts import ROOT, require, rows, save
from guard_check import native, CHECKS
from kistack.convert_position import convert_positions
from r4r_spice import build, CASES, NODES, OUT

DIR = OUT.parent
NAME = 'PlasmaBridge_R4R'
PCB = DIR/(NAME+'.kicad_pcb')
SCH = DIR/(NAME+'.kicad_sch')


def network(work):
    xml = work/'design.xml'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,SCH],check=True)
    tree = ET.parse(xml)
    pins = {}
    for net in tree.findall('nets/net'):
        for pin in net:
            pins.setdefault(pin.get('ref'),{})[int(pin.get('pin'))] = net.get('name').removeprefix('/')
    return {c.get('ref'):(c.findtext('value'),c.findtext('footprint'),
             tuple(n for _,n in sorted(pins[c.get('ref')].items()))) for c in tree.findall('components/comp')}


def topology(netlist):
    pads = ['ENTRY','EXIT','DRA','LINK','DRB','EXIT']
    expected = {f'TP{301+k}':('OPEN','Transfer:Land',(n,)) for k,n in enumerate(pads)}
    for k,(tag,left,right) in enumerate([('A','ENTRY','LINK'),('B','LINK','EXIT')]):
        g = 'G'+tag
        expected[f'Q{301+k}'] = ('IPW65R019C7','Transfer:TO247_D8',(g,left,right))
        expected[f'R{313+k}'] = ('10R','Transfer:R1206',('DR'+tag,g))
        for row in range(2):
            n = tag+str(row+1)
            expected[f'R{309+k*2+row}'] = ('10k','Transfer:R1206',(g,right))
            for offset,pins in enumerate(((left,n),(n,right))):
                expected[f'R{301+4*k+row*2+offset}'] = ('100R  OX101KE','Transfer:OX_P25',pins)
    require(netlist==expected,'Schematic topology, value, pin order or population mismatch')
    # Match the transient subnetwork to the exported KiCad connectivity.
    for profile in CASES:
        deck,_ = build((115.,34.,6.14656,300.),*profile,3320,20)
        lines = {line.split()[0]:line.split()[1:] for line in deck.splitlines() if line}
        for i in range(301,309):
            ref = f'R{i}'
            val,_,pins = netlist[ref]
            a,b,r = lines[ref]
            require((a,b)==tuple(NODES.get(n,n) for n in pins) and
                    float(r) in (float(val.split('R')[0]),90.),'SPICE mismatch '+ref)
        for k,tag in enumerate('AB'):
            _,d,s = netlist[f'Q{301+k}'][2]
            require(lines['Sbypass'+tag][:3]==[NODES[d],NODES[s],'gate'+tag] and
                    lines['Cds'+tag][:2]==[NODES[d],NODES[s]],'Bypass mapping '+tag)


def tolerance(netlist):
    refs = [f'R{n}' for n in range(301,309)]
    faults = [('none','intact')]+list(product(refs,['open','short']))+[(q,'short') for q in ('Q301','Q302')]
    result = []
    for failed,mode in faults:
        samples = []
        for error in product((.9,1.1),repeat=8):
            r = [float(netlist[k][0].split('R')[0])*e for k,e in zip(refs,error)]
            if failed in refs:
                r[refs.index(failed)] = math.inf if mode=='open' else 0.
            parts = [1/(1/(a+b)+1/(c+d)) for a,b,c,d in (r[:4],r[4:])]
            if failed.startswith('Q'):
                parts[int(failed[1:])-301] = 0.
            samples.append(sum(parts))
        limit = 325**2/(4*min(samples))
        require(limit<300,'Static feed bound failed')
        result.append(dict(part=failed,fault=mode,combinations=len(samples),min_ohm=round(min(samples),6),
                           max_ohm=round(max(samples),6),resistive_feed_bound_W=round(limit,7)))
    return result


def check(work,out):
    cfg = json.loads((DIR/'.backplane.json').read_text())
    require(cfg==dict(project=NAME+'.kicad_pro',pcb=PCB.name,schematic=SCH.name,
            erc='review/erc.json',drc='review/drc.json'),'Wrong Backplane project')
    native(work,out,PCB,SCH)
    netlist = network(work)
    topology(netlist)
    save(out/'dc-faults.csv',tolerance(netlist))
    raw = work/'position.csv'
    subprocess.run(['kicad-cli','pcb','export','pos','--format','csv','--units','mm','--exclude-dnp',
                    '-o',raw,PCB],check=True)
    converted = work/'conversion.csv'
    convert_positions(raw,converted)
    loc = {n['Designator']:n for n in rows(converted)}
    require(len(loc)==len(rows(raw))==16 and set(loc)=={x for x in netlist if not x.startswith('TP')},
            'Unexpected placed references')
    for r in rows(raw):
        l = loc[r['Ref']]
        require(l['Layer']=='T' and r['Side']=='top' and
                (l['Mid X'],l['Mid Y'],l['Rotation'])==(r['PosX'],r['PosY'],r['Rot']),'Position changed')
    save(out/'placement-review.csv',[dict(ref=k,part=netlist[k][0],footprint=netlist[k][1],
              x_mm=v['Mid X'],native_y_mm=v['Mid Y'],side=v['Layer'],rotation=v['Rotation'],
              status='HOLD - review only') for k,v in sorted(loc.items())])
    save(out/'pinmap.csv',[dict(ref=k,value=v,footprint=fp,pins=' '.join(pins))
                           for k,(v,fp,pins) in sorted(netlist.items())])
    print('22 schematic references, 16 position records, 19 resistance scenarios, all native checks clean')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as temp:
        work=Path(temp)
        check(work,work)
        for name in [x+'.json' for x in CHECKS]+['dc-faults.csv','placement-review.csv','pinmap.csv']:
            src,dst=work/name,OUT/name
            if args.write:
                dst.write_bytes(src.read_bytes())
            elif name.endswith('.json'):
                def report(path):
                    q=json.loads(path.read_text())
                    q.pop('date')
                    return q
                require(report(src)==report(dst),'Stale '+name)
            else:
                require(src.read_bytes()==dst.read_bytes(),'Stale '+name)
