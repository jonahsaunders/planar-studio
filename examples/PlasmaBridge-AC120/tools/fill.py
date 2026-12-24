#!/usr/bin/env python3
"""Fill the zones with kicad-cli in a scratch copy and carry the fills back, so the board file stays in KiCad 10.0 format."""
import os,shutil,subprocess,tempfile,sys
from sx import parse,dump,find,one
R=os.path.normpath(os.path.dirname(os.path.abspath(__file__))+'/..');N='PlasmaBridge_AC120'
t=tempfile.mkdtemp()
for f in os.listdir(R):
    if f.endswith(('.kicad_pro','.kicad_pcb','.kicad_sch','.kicad_dru','.kicad_sym')) or f.endswith('lib-table'): shutil.copy(f'{R}/{f}',t)
shutil.copytree(R+'/AC120.pretty',t+'/AC120.pretty')
subprocess.run(['kicad-cli','pcb','drc','--refill-zones','--save-board','-o',t+'/d.rpt',f'{t}/{N}.kicad_pcb'],check=True,stdout=subprocess.DEVNULL)
s=parse(open(f'{t}/{N}.kicad_pcb').read());d=parse(open(f'{R}/{N}.kicad_pcb').read())
fl={str(one(z,'uuid')[1]):find(z,'filled_polygon') for z in find(s,'zone')}
k=0
for z in find(d,'zone'):
    z[:]=[e for e in z if not(isinstance(e,list) and e[0]=='filled_polygon')];p=fl[str(one(z,'uuid')[1])];z+=p;k+=len(p)
open(f'{R}/{N}.kicad_pcb','w').write(dump(d)+'\n');shutil.rmtree(t);print(k,'filled areas')
