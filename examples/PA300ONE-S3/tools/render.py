import subprocess
from pathlib import Path
base=Path(__file__).resolve().parents[1]
for side in ('top','angle','bottom'):
    opts=['--rotate','-34,0,21','--zoom','1.04'] if side=='angle' else ['--side',side,'--zoom','1.11']
    subprocess.run(['kicad-cli','pcb','render','--width','2080','--height','1900','--quality','high','--use-board-stackup-colors','--background','opaque',*opts,'-o',str(base/'review'/(side+'.jpg')),str(base/'PA300ONE_S3.kicad_pcb')],check=True)
