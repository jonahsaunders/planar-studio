"""Repeat the engineering checks from the saved CAD on a disposable copy."""
import sys,subprocess,os,shutil,json,hashlib
from pathlib import Path
base=Path(__file__).resolve().parents[1]
def run(*args,output=None):
    subprocess.run(list(map(str,args)),cwd=base,check=True,stdout=output)
if not __debug__:raise RuntimeError("Run with Python assertions enabled")
if not shutil.which("kicad-cli"):raise RuntimeError("Put the matching KiCad bin folder on PATH")
run('kicad-cli','version')
for script in ['review','cam_check','dfm_screen','planecheck','coilcheck','winding_cam','routing_audit','regression','release_check','cost','edge_check','quote_check']:
    run(sys.executable,base/'tools'/(script+'.py'))
with (base/'review/pins-by-side.txt').open('w',encoding='utf8') as f:
    run(sys.executable,'tools/pin_sides.py',*'J8 J118 J120 J121 J122 U4 U321 U341 U361'.split(),output=f)
if '--views' in sys.argv:
    pcb=json.loads((base/'.backplane.json').read_text())['pcb']
    run('kicad-cli','pcb','export','svg','--mode-multi','--page-size-mode','2','--exclude-drawing-sheet','--layers','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,Edge.Cuts','--check-zones','-o','review/layers/',pcb)
    for tag,w,h,z,q,a in [('top',2300,2200,.97,'high',['--side','top']),('bottom',1250,1200,.96,'basic',['--side','bottom']),('perspective',1850,1550,.75,'high',['--rotate','-32,0,-21'])]:
        run('kicad-cli','pcb','render',*a,'--quality',q,'--use-board-stackup-colors','--width',w,'--height',h,'--zoom',z,'-o','review/assembly/'+tag+'.png',pcb)
print('HOLD. CAD checks finished. Supplier and hardware qualification are still open.')
