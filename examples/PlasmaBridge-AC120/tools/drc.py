#!/usr/bin/env python3
"""Run KiCad's design rule check with schematic parity and print a short report."""
import json,subprocess,os,sys
from collections import Counter
R=os.path.dirname(os.path.abspath(__file__))+'/..';N='PlasmaBridge_AC120'
subprocess.run(['kicad-cli','pcb','drc','--format','json','--severity-all','--schematic-parity','-o',R+'/review/drc.json',f'{R}/{N}.kicad_pcb'],check=True,stdout=subprocess.DEVNULL)
d=json.load(open(R+'/review/drc.json'));print('violations',dict(Counter(v['type'] for v in d['violations'])),'| unconnected',len(d['unconnected_items']),'| parity',len(d['schematic_parity']))
q=lambda i:f"{i['description'][:62]} @{i['pos']['x']:.1f},{i['pos']['y']:.1f}"
n=0
for v in d['violations']:
    if v['type'].startswith('silk') and '-s' not in sys.argv: continue
    n+=1
    if n<=45: print(' ',v['type'],v['description'][v['description'].find('('):][:75],'|',' || '.join(map(q,v['items'])))
for v in d['unconnected_items'][:40 if '-u' in sys.argv else 0]: print('  open',' || '.join(map(q,v['items'])))
