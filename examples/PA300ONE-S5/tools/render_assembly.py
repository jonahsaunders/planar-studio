"""Reproduce the S5 review JPEGs with the KiCad 10 native ray tracer."""
import subprocess
from pathlib import Path
base=Path(__file__).resolve().parents[1]
out=base/'review/assembly'
out.mkdir(exist_ok=True,parents=True)
for name,w,h,z,opts in [
    ('assembled',3900,3440,.85,['--rotate','-41,0,20','--floor','--light-camera','0.32','--light-top','0.82','--light-side','0.62','--light-side-elevation','34']),
    ('top',4070,3860,1.025,['--side','top']),
    ('reverse',3240,2950,.82,['--rotate','-38,0,-157','--floor']),
    ('bottom',3320,3160,1.025,['--side','bottom'])]:
    subprocess.run(['kicad-cli','pcb','render','--width',str(w),'--height',str(h),'--zoom',str(z),
                    '--quality','high','--use-board-stackup-colors','--background','opaque',*opts,
                    '-o',str(out/('S5-'+name+'.jpg')),str(base/'PA300ONE_S5.kicad_pcb')],check=True)
