import subprocess
from pathlib import Path
base=Path(__file__).resolve().parents[1]
for side in ('top','angle','bottom'):
    opts=['--rotate','-34,0,21','--zoom','.86'] if side=='angle' else ['--side',side,'--zoom','1.02']
    subprocess.run(['kicad-cli','pcb','render','--width','2080','--height','1900','--quality','high','--use-board-stackup-colors','--background','opaque',*opts,'-o',str(base/'review'/(side+'.jpg')),str(base/'PA300ONE_S5.kicad_pcb')],check=True)
