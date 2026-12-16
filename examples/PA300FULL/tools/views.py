"""Regenerate native KiCad top, perspective and underside images for the A1 gallery."""
from pathlib import Path
from subprocess import run
ROOT=Path(__file__).resolve().parents[1]
for directory,w,h,z,pw,ph,pz,rotation in [
    ('01-Main',3200,1130,2.65,2770,1360,1.56,'-38,0,-9'),
    ('02-Guard',2320,1020,2.1,2320,1300,1.39,'-36,0,-11'),
    ('03-Head',1700,1410,1.07,1740,1450,.84,'-32,0,-10')
]:
    folder=ROOT/directory
    board,=folder.glob('*.kicad_pcb')
    for view,width,height,zoom in [('top',w,h,z),('angle',pw,ph,pz),('back',int(w*.73+.5),int(h*.73+.5),z)]:
        cmd=['kicad-cli','pcb','render','--quality','high','--width',str(width),'--height',str(height),
             '--zoom',str(zoom),'--side','bottom' if view=='back' else 'top',
             '--background','opaque','--use-board-stackup-colors']
        if view=='angle':
            cmd+=['--rotate',rotation,'--floor','--perspective','--light-top','0.68',
                  '--light-side','0.52','--light-camera','0.28']
        run(cmd+['-o',str(folder/'review'/(view+'.jpg')),str(board)],check=True)
